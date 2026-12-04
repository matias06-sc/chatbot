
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

    # --------------------------------------
    # 1. BUSQUEDA DETALLADA DE PRODUCTOS
    # --------------------------------------

    FunctionTool(
        name="buscar_producto",
        description=(
            "Busca productos en el inventario actualizado "
            "de Supabase por nombre, SKU, marca o categoria. "
            "Devuelve nombre, SKU, marca, categoria, "
            "descripcion, especificaciones tecnicas, "
            "imagen publica, cantidad de existencias, "
            "precio de venta unitario en soles peruanos "
            "(PEN), informacion de impuestos, estado del "
            "precio, valor comercial total de las existencias "
            "y estado del inventario. "
            "El valor comercial corresponde al precio "
            "unitario multiplicado por el stock. "
            "Debe utilizarse para confirmar datos actuales "
            "de un producto antes de responder. "
            "Los SKU LAB- corresponden exclusivamente a "
            "registros ficticios de laboratorio y deben "
            "buscarse por codigo exacto."
        ),
        parameters={
            "type": "object",
            "properties": {
                "consulta": {
                    "type": "string",
                    "description": (
                        "Nombre, SKU, marca o categoria "
                        "del producto que se desea buscar. "
                        "Prioriza el SKU exacto cuando "
                        "se encuentre disponible."
                    )
                }
            },
            "required": ["consulta"],
            "additionalProperties": False
        },
        strict=False
    ),

    # --------------------------------------
    # 2. PRODUCTOS AGOTADOS
    # --------------------------------------

    FunctionTool(
        name="obtener_productos_agotados",
        description=(
            "Consulta los productos publicados que actualmente "
            "tienen cero unidades disponibles. "
            "Devuelve SKU, nombre, stock, precio de venta "
            "unitario en soles, informacion de impuestos, "
            "estado del precio y valor comercial de las "
            "existencias, que es cero al no tener stock. "
            "Devuelve hasta 30 productos ordenados por nombre. "
            "Para conocer la cantidad total de productos "
            "agotados utiliza obtener_resumen_inventario."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    ),

    # --------------------------------------
    # 3. PRODUCTOS CON STOCK BAJO
    # --------------------------------------

    FunctionTool(
        name="obtener_stock_bajo",
        description=(
            "Consulta los productos publicados que tienen "
            "entre una y cinco unidades disponibles y que "
            "requieren revision para reposicion. "
            "Devuelve SKU, nombre, stock, precio de venta "
            "unitario en soles, informacion de impuestos, "
            "estado del precio y valor comercial total "
            "de las existencias. "
            "Devuelve hasta 30 productos ordenados "
            "de menor a mayor cantidad de stock. "
            "Para conocer la cantidad total de productos "
            "con stock bajo utiliza obtener_resumen_inventario."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    ),

    # --------------------------------------
    # 4. RESUMEN GENERAL DE INVENTARIO
    # --------------------------------------

    FunctionTool(
        name="obtener_resumen_inventario",
        description=(
            "Obtiene las estadisticas actuales del inventario "
            "de productos publicados en Supabase. "
            "Devuelve el total de productos registrados, "
            "productos agotados, productos con stock bajo, "
            "productos disponibles, stock no confirmado "
            "y cantidad total de unidades fisicas. "
            "Tambien devuelve productos sin precio confirmado, "
            "productos valorizados, productos con stock "
            "sin precio, unidades sin valorizar y el "
            "valor comercial estimado del inventario "
            "expresado en soles peruanos (PEN). "
            "Debe utilizarse cuando se solicite el valor "
            "comercial total del inventario o sus "
            "estadisticas generales. "
            "La valoracion se basa en los precios de venta "
            "registrados y no representa el costo contable, "
            "las ganancias ni los ingresos de la empresa. "
            "Si existen unidades sin valorizar o stock "
            "no confirmado, debe aclararse que el resultado "
            "monetario puede ser parcial."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    ),

    # --------------------------------------
    # 5. INVENTARIO POR CATEGORIA
    # --------------------------------------

    FunctionTool(
        name="obtener_inventario_por_categoria",
        description=(
            "Consulta el inventario publicado agrupado "
            "por categoria. "
            "Devuelve cantidad de productos registrados, "
            "unidades fisicas, productos agotados, "
            "productos con stock bajo, stock no confirmado, "
            "productos sin precio, productos valorizados, "
            "unidades sin valorizar y valor comercial "
            "estimado por categoria en soles peruanos. "
            "Permite comparar la distribucion y valor "
            "comercial de las existencias por categoria. "
            "Los productos sin categoria registrada se "
            "agrupan como Sin categoria. "
            "No deben inventarse categorias que no "
            "aparezcan en los resultados."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        },
        strict=False
    ),

    # --------------------------------------
    # 6. PRODUCTOS CON MAYOR VALOR COMERCIAL
    # --------------------------------------

    FunctionTool(
        name="obtener_productos_mayor_valor",
        description=(
            "Consulta los 20 productos publicados con "
            "mayor valor comercial acumulado en el inventario. "
            "Devuelve SKU, nombre, marca, categoria, stock, "
            "precio de venta unitario en soles, informacion "
            "de impuestos y valor comercial total de "
            "las existencias. "
            "Los resultados se ordenan de mayor a menor "
            "valor comercial acumulado. "
            "El valor comercial se calcula multiplicando "
            "el stock por el precio de venta unitario. "
            "Solo incluye productos con stock positivo "
            "y precio de venta positivo registrado. "
            "Utiliza esta herramienta cuando el usuario "
            "solicite un ranking de productos con mayor "
            "valor comercial de existencias. "
            "No debe confundirse con un ranking de "
            "productos con mayor precio unitario, "
            "productos mas vendidos o mas rentables. "
            "Si el usuario solicita menos de 20 productos, "
            "presenta solamente la cantidad solicitada."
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
    # Reemplazar solamente las funciones actualizadas.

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

    # Actualizar solamente el agente de inventario.

    configurar_agente(
        nombre_inventario,
        herramientas_inventario
    )

    # Verificar el agente de ventas
    # sin modificar su configuracion.

    verificar_agente(
        nombre_ventas
    )

    print("\n" + "=" * 60)
    print("PROCESO FINALIZADO")
    print("=" * 60)
