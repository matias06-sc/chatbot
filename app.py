
import os
from pathlib import Path
from uuid import UUID, uuid4
from datetime import timedelta

from flask import (
    Flask,
    request,
    jsonify,
    send_from_directory,
    session
)

from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import (
    AzureCliCredential,
    ManagedIdentityCredential,
    ClientSecretCredential
)

from openai import RateLimitError

from herramientas import generar_respuesta
import historial


load_dotenv()

app = Flask(__name__, static_folder='static')
app.secret_key = os.environ['FLASK_SECRET_KEY']
app.permanent_session_lifetime = timedelta(days=365)

IS_RENDER = os.getenv('RENDER') == 'true'
IS_MANAGED = os.getenv('AZURE_MANAGED_IDENTITY') == '1'

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=IS_RENDER or IS_MANAGED,
    SESSION_COOKIE_NAME='dlustore_session',
    MAX_CONTENT_LENGTH=32768
)


# ==========================================
# CONFIGURACIÓN DE AGENTES
# ==========================================

AGENTS = {
    'ventas': os.environ['AGENT_1_NAME'],
    'almacen': os.environ['AGENT_2_NAME']
}


# ==========================================
# AUTENTICACIÓN CON MICROSOFT FOUNDRY
# ==========================================

azure_variables = (
    'AZURE_CLIENT_ID',
    'AZURE_TENANT_ID',
    'AZURE_CLIENT_SECRET'
)

if IS_MANAGED:

    credential = ManagedIdentityCredential()
    app.logger.info('Autenticación: identidad administrada.')

elif all(os.getenv(key) for key in azure_variables):

    credential = ClientSecretCredential(
        tenant_id=os.environ['AZURE_TENANT_ID'],
        client_id=os.environ['AZURE_CLIENT_ID'],
        client_secret=os.environ['AZURE_CLIENT_SECRET']
    )

    app.logger.info('Autenticación: Microsoft Entra ID.')

elif IS_RENDER:

    raise RuntimeError(
        'Faltan las credenciales de Microsoft Entra ID en Render.'
    )

else:

    credential = AzureCliCredential()
    app.logger.info('Autenticación: Azure CLI local.')


project_client = AIProjectClient(
    endpoint=os.environ['FOUNDRY_PROJECT_ENDPOINT'],
    credential=credential
)

openai_client = project_client.get_openai_client()


# ==========================================
# VALIDACIÓN DE IDENTIFICADORES
# ==========================================

def valid_thread(value):

    try:
        return isinstance(value, str) and str(UUID(value)) == value

    except (ValueError, TypeError):
        return False


# ==========================================
# IDENTIDAD INDEPENDIENTE POR VISITANTE
# ==========================================

def owner():
    """
    Genera una identidad independiente para cada visitante.

    La identidad se conserva mediante una cookie firmada.
    Las conversaciones y mensajes permanecen en Supabase.
    """

    owner_id = session.get('owner_id')

    if not valid_thread(owner_id):

        owner_id = str(uuid4())
        session['owner_id'] = owner_id

        app.logger.info('Nueva sesión de visitante creada.')

    session.permanent = True

    return owner_id


# ==========================================
# PROTECCIÓN Y VALIDACIÓN DE SOLICITUDES
# ==========================================

@app.before_request
def proteger():

    if request.path == '/health':
        return None

    # Mantener bloqueado el acceso remoto mientras
    # se realizan las correcciones del proyecto.
    if IS_RENDER or IS_MANAGED:

        if os.getenv('PRIVATE_DEPLOYMENT') != '1':

            return jsonify(
                error='La aplicación se encuentra temporalmente en mantenimiento.'
            ), 403

    if request.method == 'POST' and not request.is_json:

        return jsonify(
            error='Formato no válido.'
        ), 415


@app.after_request
def no_cache(response):

    if (
        request.path.startswith('/api/')
        or request.path in ('/', '/cliente.js')
    ):
        response.headers['Cache-Control'] = 'no-store'

    return response


# ==========================================
# ESTADO DEL SERVIDOR
# ==========================================

@app.get('/health')
def health():

    return jsonify(
        status='ok',
        service='DLuStore Assist'
    ), 200


# ==========================================
# INTERFAZ WEB
# ==========================================

@app.get('/')
def index():

    # Inicializar la identidad antes de cargar el frontend.
    owner()

    html = (
        Path(app.root_path) / 'static' / 'index.html'
    ).read_text(encoding='utf-8')

    return html.replace(
        '/static/script.js',
        '/cliente.js'
    ).replace(
        'Historial guardado en este navegador.',
        'Cargando historial de Supabase.'
    )


@app.get('/cliente.js')
def cliente_js():

    return send_from_directory(
        app.root_path,
        'cliente.js',
        mimetype='application/javascript',
        max_age=0
    )


# ==========================================
# RECUPERAR HISTORIAL INDIVIDUAL
# ==========================================

@app.get('/api/history')
def history():

    try:

        return jsonify(
            historial.listar(owner())
        )

    except Exception:

        app.logger.exception('Error de historial')

        return jsonify(
            error='No se pudo recuperar el historial.'
        ), 503


# ==========================================
# RENOMBRAR CONVERSACIONES
# ==========================================

@app.post('/api/history/edit')
def edit():

    data = request.get_json(silent=True) or {}
    data = data if isinstance(data, dict) else {}

    agent = data.get('agent')
    thread = data.get('thread_id')
    title = data.get('title')

    if (
        not isinstance(agent, str)
        or agent not in AGENTS
        or not valid_thread(thread)
        or not isinstance(title, str)
        or not title.strip()
    ):
        return jsonify(error='Datos inválidos.'), 400

    try:

        historial.editar(
            owner(),
            agent,
            thread,
            title.strip()[:80]
        )

        return jsonify(success=True)

    except Exception:

        app.logger.exception(
            'Error al renombrar conversación'
        )

        return jsonify(
            error='No se pudo renombrar la conversación.'
        ), 503


# ==========================================
# ELIMINAR CONVERSACIONES
# ==========================================

@app.post('/api/history/delete')
def delete():

    data = request.get_json(silent=True) or {}
    data = data if isinstance(data, dict) else {}

    agent = data.get('agent')
    thread = data.get('thread_id')

    if (
        not isinstance(agent, str)
        or agent not in AGENTS
        or not valid_thread(thread)
    ):
        return jsonify(error='Datos inválidos.'), 400

    try:

        historial.eliminar(
            owner(),
            agent,
            thread
        )

        return jsonify(success=True)

    except Exception:

        app.logger.exception(
            'Error al eliminar conversación'
        )

        return jsonify(
            error='No se pudo eliminar la conversación.'
        ), 503


# ==========================================
# CHAT Y MEMORIA PERSISTENTE INDIVIDUAL
# ==========================================

@app.post('/api/chat')
def chat():

    data = request.get_json(silent=True) or {}
    data = data if isinstance(data, dict) else {}

    agent = data.get('agent')
    message = data.get('message')
    thread = data.get('thread_id')

    if (
        not isinstance(agent, str)
        or agent not in AGENTS
        or not isinstance(message, str)
        or not message.strip()
        or len(message) > 3000
        or not valid_thread(thread)
    ):
        return jsonify(
            error='Consulta no válida.'
        ), 400

    message = message.strip()

    try:

        user = owner()

        row = historial.obtener(
            user,
            agent,
            thread
        )

        # Crear una conversación independiente en Foundry.
        if row is None:

            if data.get('resume') is True:

                return jsonify(
                    error=(
                        'La conversación ya no existe. '
                        'Recarga la página.'
                    )
                ), 409

            cid = openai_client.conversations.create().id

            historial.crear(
                user,
                agent,
                thread,
                cid,
                message[:55]
            )

            row = historial.obtener(
                user,
                agent,
                thread
            )

        if row is None:

            raise RuntimeError(
                'No se pudo recuperar la conversación creada.'
            )

        # Recuperar únicamente la memoria del visitante
        # y del agente seleccionado.
        memory = historial.memoria(
            user,
            agent,
            thread,
            message
        )

        reply = generar_respuesta(
            openai_client,
            AGENTS[agent],
            row['foundry_id'],
            message,
            permitir_inventario=(agent == 'almacen'),
            memoria=memory
        )

        reply = reply or 'No se recibió una respuesta de texto.'

        # Guardar permanentemente los mensajes en Supabase.
        historial.guardar(
            user,
            agent,
            thread,
            message,
            reply
        )

        return jsonify(response=reply)

    except RateLimitError as exc:

        app.logger.warning(
            'Límite temporal de tokens de Foundry alcanzado.'
        )

        response = jsonify(
            error=(
                'El asistente alcanzó temporalmente su límite '
                'de procesamiento. Espera unos segundos '
                'y vuelve a intentarlo.'
            )
        )

        retry_after = exc.response.headers.get('Retry-After')

        if retry_after:
            response.headers['Retry-After'] = retry_after

        return response, 429

    except Exception:

        app.logger.exception('Error de chat')

        return jsonify(
            error=(
                'No se pudo completar la consulta. '
                'Inténtalo nuevamente en unos momentos.'
            )
        ), 502


# ==========================================
# NUEVA CONVERSACIÓN
# ==========================================

@app.post('/api/reset')
def reset():

    # Mantener la identidad del visitante.
    owner()

    # El frontend genera un UUID nuevo.
    # La memoria histórica permanece en Supabase.

    return jsonify(success=True)


# ==========================================
# INICIAR APLICACIÓN
# ==========================================

if __name__ == '__main__':

    app.run(
        host='0.0.0.0' if IS_RENDER else '127.0.0.1',
        port=int(os.getenv('PORT', '5000')),
        debug=False
    )
