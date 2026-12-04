import os
from flask import send_from_directory
from functools import lru_cache
from pathlib import Path
from uuid import UUID, uuid4
from datetime import timedelta
from flask import Flask, request, jsonify, session
from dotenv import load_dotenv
from azure.ai.projects import AIProjectClient
from azure.identity import AzureCliCredential, ManagedIdentityCredential
from herramientas import generar_respuesta
import historial

load_dotenv()
app = Flask(__name__, static_folder='static')
app.secret_key = os.environ['FLASK_SECRET_KEY']
app.permanent_session_lifetime = timedelta(days=30)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.getenv('AZURE_MANAGED_IDENTITY')=='1', MAX_CONTENT_LENGTH=32768)
AGENTS={'ventas':os.environ['AGENT_1_NAME'],'almacen':os.environ['AGENT_2_NAME']}
credential=ManagedIdentityCredential() if os.getenv('AZURE_MANAGED_IDENTITY')=='1' else AzureCliCredential()
project_client=AIProjectClient(endpoint=os.environ['FOUNDRY_PROJECT_ENDPOINT'],credential=credential)
openai_client=project_client.get_openai_client()

@lru_cache(maxsize=1)
def owner():
    """Identidad de la demostración privada; nunca depende del navegador."""
    configured = os.getenv('APP_OWNER_ID', '').strip()
    if configured:
        return str(UUID(configured))
    with historial.conectar() as conn:
        row = conn.execute("""
            SELECT owner_id, MAX(actualizado) AS ultima
            FROM dlustore.conversaciones
            GROUP BY owner_id
            ORDER BY ultima DESC NULLS LAST, owner_id
            LIMIT 1
        """).fetchone()
    selected = str(row['owner_id']) if row else 'bfc72287-7440-4f20-9759-413479a8be6f'
    app.logger.info('Identidad de historial seleccionada para esta instancia: %s', selected)
    return selected

@app.before_request
def proteger():
    # Sin autenticación web: solo ejecución local por defecto.
    if os.getenv('AZURE_MANAGED_IDENTITY') == '1' and os.getenv('PRIVATE_DEPLOYMENT') != '1':
        return jsonify(error='Configura acceso privado externo antes del despliegue.'), 403
    if request.method == 'POST' and not request.is_json:
        return jsonify(error='Formato no válido'), 415

def valid_thread(value):
    try: return isinstance(value,str) and str(UUID(value))==value
    except (ValueError,TypeError): return False

@app.after_request
def no_cache(response):
    if request.path.startswith('/api/') or request.path in ('/', '/cliente.js'):
        response.headers['Cache-Control'] = 'no-store'
    return response

@app.get('/')
def index():
    html = (Path(app.root_path) / 'static' / 'index.html').read_text(encoding='utf-8')
    return html.replace('/static/script.js', '/cliente.js').replace(
        'Historial guardado en este navegador.', 'Cargando historial de Supabase.')

@app.get('/cliente.js')
def cliente_js():
    return send_from_directory(app.root_path, 'cliente.js', mimetype='application/javascript', max_age=0)

@app.get('/api/history')
def history():
    try: return jsonify(historial.listar(owner()))
    except Exception:
        app.logger.exception('Error de historial')
        return jsonify(error='No se pudo recuperar el historial.'),503

@app.post('/api/history/edit')
def edit():
    data=request.get_json(silent=True) or {}; data=data if isinstance(data,dict) else {}
    agent,thread,title=data.get('agent'),data.get('thread_id'),data.get('title')
    if not isinstance(agent,str) or agent not in AGENTS or not valid_thread(thread) or not isinstance(title,str) or not title.strip(): return jsonify(error='Datos inválidos'),400
    try:
        historial.editar(owner(),agent,thread,title.strip()[:80]);return jsonify(success=True)
    except Exception: return jsonify(error='No se pudo renombrar'),503

@app.post('/api/history/delete')
def delete():
    data=request.get_json(silent=True) or {}; data=data if isinstance(data,dict) else {};agent,thread=data.get('agent'),data.get('thread_id')
    if not isinstance(agent,str) or agent not in AGENTS or not valid_thread(thread): return jsonify(error='Datos inválidos'),400
    try:
        historial.eliminar(owner(),agent,thread);return jsonify(success=True)
    except Exception: return jsonify(error='No se pudo eliminar'),503

@app.post('/api/chat')
def chat():
    data=request.get_json(silent=True) or {}; data=data if isinstance(data,dict) else {};agent=data.get('agent');message=data.get('message');thread=data.get('thread_id')
    if not isinstance(agent,str) or agent not in AGENTS or not isinstance(message,str) or not message.strip() or len(message)>3000 or not valid_thread(thread): return jsonify(error='Consulta no válida.'),400
    message=message.strip()
    try:
        user=owner(); row=historial.obtener(user,agent,thread); memory=None
        if row is None:
            if data.get('resume') is True: return jsonify(error='La conversación ya no existe. Recarga la página.'),409
            cid=openai_client.conversations.create().id
            historial.crear(user,agent,thread,cid,message[:55]);row=historial.obtener(user,agent,thread)
        memory=historial.memoria(user,agent,thread,message)
        reply=generar_respuesta(openai_client,AGENTS[agent],row['foundry_id'],message,permitir_inventario=(agent=='almacen'),memoria=memory)
        reply=reply or 'No se recibió una respuesta de texto.'
        historial.guardar(user,agent,thread,message,reply)
        return jsonify(response=reply)
    except Exception:
        app.logger.exception('Error de chat');return jsonify(error='No se pudo completar la consulta. Revisa Foundry y Supabase.'),502

@app.post('/api/reset')
def reset():
    # El frontend crea un UUID nuevo. No se destruyen los otros hilos.
    return jsonify(success=True)

if __name__=='__main__':
    app.run(host='127.0.0.1',port=5000,debug=False)
