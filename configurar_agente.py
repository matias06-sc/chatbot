
import os
from dotenv import load_dotenv
from azure.identity import AzureCliCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FunctionTool

load_dotenv()

project = AIProjectClient(
    endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
    credential=AzureCliCredential()
)

nombre_agente = os.environ["AGENT_2_NAME"]

# Recuperar la configuracion existente
agente = project.agents.get(agent_name=nombre_agente)
version_actual = agente.versions.latest
definicion = version_actual.definition

# Definir las herramientas de inventario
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

# Conservar las herramientas existentes
nombres_nuevos = {
    herramienta.name
    for herramienta in herramientas_inventario
}

herramientas_actuales = [
    herramienta
    for herramienta in (definicion.tools or [])
    if not (
        herramienta.type == "function"
        and herramienta.name in nombres_nuevos
    )
]

# Agregar las nuevas herramientas
definicion.tools = (
    herramientas_actuales + herramientas_inventario
)

# Crear una nueva version del mismo agente
nueva_version = project.agents.create_version(
    agent_name=nombre_agente,
    definition=definicion
)

print("=" * 60)
print("AGENTE ACTUALIZADO CORRECTAMENTE")
print("=" * 60)

print("Nombre:", nueva_version.name)
print("Version anterior:", version_actual.version)
print("Nueva version:", nueva_version.version)
print("Modelo:", nueva_version.definition.model)

print("\nHerramientas configuradas:")

for herramienta in nueva_version.definition.tools:
    print("-", herramienta.type,
          getattr(herramienta, "name", ""))

print("\nConfiguracion finalizada.")
