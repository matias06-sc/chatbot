
import os

from dotenv import load_dotenv
from azure.identity import AzureCliCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FunctionTool

load_dotenv()


# ==========================================
# CONEXIÓN CON MICROSOFT FOUNDRY
# ==========================================

project = AIProjectClient(
    endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
    credential=AzureCliCredential()
)


# ==========================================
# HERRAMIENTAS DEL AGENTE DE VENTAS
# ==========================================

herramientas_ventas = [

    FunctionTool(
        name="buscar_producto_comercial",
        description=(
            "Consulta el catalogo comercial actualizado de "
            "D'Lu Store en Supabase. Permite buscar productos "
            "por nombre, SKU, modelo, marca o categoria. "
            "Devuelve el nombre, SKU, marca, categoria, "
            "descripcion, especificaciones tecnicas, precio "
            "de venta, impuestos, imagen publica y disponibilidad. "
            "Debe utilizarse para confirmar informacion actual "
            "sobre productos antes de responder al cliente. "
            "No devuelve cantidades internas de inventario."
        ),
        parameters={
            "type": "object",
            "properties": {
                "consulta": {
                    "type": "string",
                    "description": (
                        "Nombre, modelo, SKU, marca o palabras "
                        "clave del producto solicitado por el cliente."
                    )
                }
            },
            "required": ["consulta"],
            "additionalProperties": False
        },
        strict=False
    )
]


# ==========================================
# HERRAMIENTAS DEL AGENTE DE INVENTARIO
# ==========================================

herramientas_inventario = [

    FunctionTool(
        name="buscar_producto",
        description=(
            "Busca productos en el inventario actualizado "
            "de Supabase por nombre, SKU, marca o categoria. "
            "Devuelve las existencias y el estado del inventario."
        ),
        parameters={
            "type": "object",
            "properties": {
                "consulta": {
                    "type": "string",
                    "description": (
                        "Nombre, SKU, marca o categoria "
                        "del producto que se desea buscar."
                    )
                }
            },
            "required": ["consulta"],
            "additionalProperties": False
        },
        strict=False
    ),

    FunctionTool(
        name="obtener_productos_agotados",
        description=(
            "Consulta los productos publicados que actualmente "
            "tienen cero unidades disponibles. Devuelve hasta "
            "30 productos."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    ),

    FunctionTool(
        name="obtener_stock_bajo",
        description=(
            "Consulta los productos que tienen entre una "
            "y cinco unidades disponibles y que requieren "
            "revision para reposicion. Devuelve hasta 30 productos."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    ),

    FunctionTool(
        name="obtener_resumen_inventario",
        description=(
            "Obtiene las estadisticas actuales del inventario: "
            "total de productos publicados, agotados, stock bajo, "
            "disponibles, stock no confirmado y unidades totales."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    ),

    FunctionTool(
        name="obtener_inventario_por_categoria",
        description=(
            "Consulta el inventario agrupado por categoria, "
            "incluyendo cantidad de productos, unidades "
            "disponibles y productos agotados."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    )
]


# ==========================================
# CONFIGURACIÓN DE AGENTES
# ==========================================

def configurar_agente(nombre_agente, nuevas_herramientas):

    agente = project.agents.get(
        agent_name=nombre_agente
    )

    version_actual = agente.versions.latest
    definicion = version_actual.definition

    nombres_nuevos = {
        herramienta.name
        for herramienta in nuevas_herramientas
    }

    # Conservar las herramientas existentes,
    # incluyendo la base de conocimiento.

    herramientas_actuales = [
        herramienta
        for herramienta in (definicion.tools or [])
        if not (
            herramienta.type == "function"
            and herramienta.name in nombres_nuevos
        )
    ]

    definicion.tools = (
        herramientas_actuales + nuevas_herramientas
    )

    # Crear una nueva version del mismo agente.
    # Se conservan el modelo y las instrucciones.

    nueva_version = project.agents.create_version(
        agent_name=nombre_agente,
        definition=definicion
    )

    print("\n" + "=" * 60)
    print("AGENTE ACTUALIZADO CORRECTAMENTE")
    print("=" * 60)

    print("Nombre:", nueva_version.name)
    print("Version anterior:", version_actual.version)
    print("Nueva version:", nueva_version.version)
    print("Modelo:", nueva_version.definition.model)

    print("\nHerramientas configuradas:")

    for herramienta in nueva_version.definition.tools:

        print(
            "-",
            herramienta.type,
            getattr(herramienta, "name", "")
        )

    print("\nConfiguracion finalizada.")


# ==========================================
# VERIFICAR CONFIGURACIÓN DE UN AGENTE
# ==========================================

def verificar_agente(nombre_agente):

    agente = project.agents.get(
        agent_name=nombre_agente
    )

    version = agente.versions.latest

    print("\n" + "=" * 60)
    print("CONFIGURACION ACTUAL DEL AGENTE")
    print("=" * 60)

    print("Nombre:", nombre_agente)
    print("Version:", version.version)
    print("Modelo:", version.definition.model)

    print("\nHerramientas registradas:")

    for herramienta in (version.definition.tools or []):

        print(
            "-",
            herramienta.type,
            getattr(herramienta, "name", "")
        )


# ==========================================
# EJECUCIÓN
# ==========================================

if __name__ == "__main__":

    nombre_ventas = os.environ["AGENT_1_NAME"]
    nombre_inventario = os.environ["AGENT_2_NAME"]

    # Actualizar solamente el agente de ventas.

    configurar_agente(
        nombre_ventas,
        herramientas_ventas
    )

    # Verificar el agente de inventario
    # sin modificar su configuracion.

    verificar_agente(
        nombre_inventario
    )

    print("\n" + "=" * 60)
    print("PROCESO FINALIZADO")
    print("=" * 60)
