# D'Lu Store - Chatbot con IA Generativa

Chatbot de atención al cliente desarrollado para D'Lu Store mediante Microsoft Foundry, utilizando el modelo gpt-5-mini y una base de conocimiento empresarial.

## Tecnologías utilizadas

- Python
- Flask
- HTML5
- CSS3
- JavaScript
- Microsoft Foundry
- Azure AI Projects SDK
- Azure CLI

## Requisitos previos

Antes de ejecutar el proyecto, debes tener instalado:

- Python 3.10 o superior.
- Git.
- Visual Studio Code.
- Azure CLI.
- Una cuenta de Azure con acceso al proyecto de Microsoft Foundry.

## 1. Clonar el repositorio

Clonar el repositorio desde GitHub:

```powershell
git clone URL_DEL_REPOSITORIO
cd dlustore-chatbot
code .
```

## 2. Crear el entorno virtual

Desde la terminal de Visual Studio Code, ejecutar:

```powershell
python -m venv .venv
```

Activar el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación, ejecutar:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Instalar las dependencias

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Configurar las variables de entorno

Crear un archivo llamado `.env` en la raíz del proyecto y agregar:

```env
FOUNDRY_PROJECT_ENDPOINT=https://dlustore-ia-efp-resource.services.ai.azure.com/api/projects/DLuStore-IA-EFP
AGENT_NAME=DLuStore-Chatbot
FLASK_SECRET_KEY=REEMPLAZAR_POR_CLAVE_SEGURA
```

Para generar una clave segura, ejecutar:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copiar el resultado en FLASK_SECRET_KEY.

## 5. Iniciar sesión en Azure

Si Azure CLI no está instalado, descargarlo desde:

https://aka.ms/installazurecliwindows

Después, ejecutar:

```powershell
az login
```

Iniciar sesión con una cuenta que tenga acceso al proyecto de Microsoft Foundry.

Seleccionar la suscripción correspondiente:

```powershell
az account set --subscription "Azure for Students"
```

Verificar la conexión:

```powershell
az account show --output table
```

## 6. Ejecutar el chatbot

Con el entorno virtual activado, ejecutar:

```powershell
python app.py
```

Abrir el navegador e ingresar a:

http://127.0.0.1:5000

## 7. Detener la aplicación

Presionar Ctrl + C en la terminal.

Para desactivar el entorno virtual:

```powershell
deactivate
```

## Estructura del proyecto

```text
dlustore-chatbot/
├── static/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── app.py
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

## Funcionalidades

- Atención al cliente mediante inteligencia artificial generativa.
- Consulta de información empresarial y comercial.
- Recomendación de productos tecnológicos.
- Conservación del contexto conversacional.
- Interfaz futurista con animaciones.
- Mascota robótica animada.
- Modo claro y oscuro.
- Consultas rápidas.
- Diseño adaptable a dispositivos móviles.

## Consideraciones

- El archivo .env no se incluye en GitHub por seguridad.
- El entorno virtual debe crearse en cada computadora.
- El agente y su base de conocimiento están alojados en Microsoft Foundry.
- No es necesario volver a crear el agente al clonar el repositorio.
- Se requiere conexión a Internet y acceso autorizado al proyecto de Azure.
- El uso del chatbot puede generar consumo de créditos en Azure.
- Este proyecto funciona independientemente de los modelos predictivos de Azure Machine Learning.