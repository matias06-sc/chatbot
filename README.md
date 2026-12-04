# D'Lu Assist — HT08

Aplicación Flask con dos agentes de Microsoft Foundry y Supabase. Acceso directo, sin formulario de inicio de sesión. Los tres archivos de `static/` se conservan intactos; Flask sirve `cliente.js` para recuperar el historial del servidor.

## Ejecutar en Windows

Conserva `.venv`, `.git` y las credenciales de `.env`. El ZIP privado incluye la configuración anterior. No compartas el ZIP ni subas `.env` a GitHub.

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
az account show --output table
python app.py
```

Si Azure CLI no tiene sesión activa, ejecuta `az login` con tu cuenta autorizada. Abre http://127.0.0.1:5000/. No abras directamente el HTML.

## Historial y memoria

Supabase es la fuente del historial; las preguntas y respuestas se guardan con su identificador de Foundry. Cada agente tiene historial y memoria separados. La memoria histórica se consulta siempre, con recuperación limitada de mensajes recientes y coincidentes. No es ilimitada. Las existencias deben consultarse de nuevo mediante las herramientas de inventario.

La aplicación selecciona automáticamente la identidad de historial con actividad más reciente, incluso si hay varias identidades registradas. La conserva durante la ejecución del servidor y no fusiona ni borra otros historiales. No requiere iniciar sesión. Si deseas fijar una identidad concreta de forma permanente (por ejemplo, antes de desplegar en otra PC), puedes indicar su UUID en `APP_OWNER_ID` dentro de `.env`:

```sql
SELECT owner_id, COUNT(*) AS chats, MAX(actualizado) AS ultima_actividad
FROM dlustore.conversaciones GROUP BY owner_id ORDER BY ultima_actividad DESC;
```

Este paso es opcional para la demostración local. Si no existen conversaciones, se usa una identidad fija. Los chats que solo existían en el navegador no se importan automáticamente. El almacenamiento local conserva únicamente preferencias visuales en la nueva interfaz. Si falla la carga del historial, la interfaz desbloquea los controles y ofrece reintentar; no elimina datos ni simula que se guardaron.

## Seguridad y despliegue

Esta variante sin login es para una demostración privada de una sola identidad. Cualquier visitante con acceso podría consultar, modificar o eliminar el historial compartido y consumir créditos. No publicar directamente en Internet. Para Azure, configura protección de acceso externa (por ejemplo, autenticación de App Service o red privada), identidad administrada, permisos de Foundry y HTTPS antes de habilitar `AZURE_MANAGED_IDENTITY=1` y `PRIVATE_DEPLOYMENT=1`. Esta última variable solo declara que configuraste la protección; no la implementa. Usa `gunicorn --bind 0.0.0.0:8000 app:app`. Rota las contraseñas compartidas antes de publicar.

No es necesario volver a ejecutar `setup_supabase.sql` si las tablas y permisos ya funcionan. El script de reparación conserva los stocks existentes.

## Verificar

1. Abre la página y comprueba que aparecen los chats de Supabase.
2. Crea un chat, menciona un producto y pregunta por él en otro chat del mismo agente.
3. Abre una ventana incógnita y comprueba que se recupera el historial.
4. Cambia de agente y verifica la separación de contextos; consulta LAB-001 y comprueba su stock actualizado.
