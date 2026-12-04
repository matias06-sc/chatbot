
import os
import re
import time
import logging

import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

STOCK_MINIMO = 5
MAX_REINTENTOS = 3


# ==========================================
# CONEXIÓN CON SUPABASE
# ==========================================

def obtener_conexion():

    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        sslmode=os.getenv("DB_SSLMODE", "require"),
        connect_timeout=10,
        options="-c default_transaction_read_only=on",
        row_factory=dict_row,
        keepalives=1,
        keepalives_idle=30,
        keepalives_interval=10,
        keepalives_count=3
    )


def ejecutar_consulta(sql, parametros=()):

    for intento in range(MAX_REINTENTOS):

        try:

            with obtener_conexion() as conn:

                with conn.cursor() as cursor:

                    cursor.execute(sql, parametros)

                    return cursor.fetchall()

        except psycopg.OperationalError:

            logger.warning(
                "Error de conexión con Supabase. Intento %s/%s",
                intento + 1,
                MAX_REINTENTOS
            )

            if intento == MAX_REINTENTOS - 1:
                raise

            time.sleep(2 ** intento)


# ==========================================
# AGENTE DE VENTAS
# BÚSQUEDA COMERCIAL DE PRODUCTOS
# ==========================================

def buscar_producto_comercial(consulta):

    consulta = consulta.strip()[:300]

    if not consulta:
        return []

    if consulta.upper().startswith("LAB-"):
        return []

    palabras = re.findall(
        r"[a-zA-ZáéíóúñÁÉÍÓÚÑ0-9]+",
        consulta.lower()
    )

    ignoradas = {
        "tienen", "tiene", "esto", "este",
        "esta", "hay", "quiero", "busco",
        "precio", "cuanto", "cuesta",
        "producto", "productos", "venden",
        "disponible", "disponibilidad",
        "de", "la", "el", "los", "las",
        "un", "una", "para", "con", "en",
        "me", "puedes", "por", "favor"
    }

    palabras = list(dict.fromkeys(
        palabra for palabra in palabras
        if palabra not in ignoradas
        and len(palabra) >= 2
    ))[:12]

    if not palabras:
        return []

    patrones = [
        f"%{palabra}%"
        for palabra in palabras
    ]

    return ejecutar_consulta("""
        WITH catalogo AS (
            SELECT
                p.sku,
                p.name AS producto,
                b.name AS marca,
                c.name AS categoria,
                p.description AS descripcion,
                p.technical_specs AS especificaciones,
                p.sale_price AS precio_venta,
                'PEN' AS moneda,
                p.tax_included AS impuesto_incluido,
                p.image_url AS imagen,
                CASE
                    WHEN p.stock > 0 THEN 'Disponible'
                    WHEN p.stock = 0 THEN 'Agotado'
                    ELSE 'Disponibilidad no confirmada'
                END AS disponibilidad,
                CONCAT_WS(
                    ' ',
                    p.name,
                    p.sku,
                    b.name,
                    c.name
                ) AS texto_busqueda
            FROM public.products p
            LEFT JOIN public.brands b
                ON p.brand_id = b.id
            LEFT JOIN public.categories c
                ON p.category_id = c.id
            WHERE p.status = 'published'
        ),
        coincidencias AS (
            SELECT
                catalogo.*,
                (
                    SELECT COUNT(*)
                    FROM unnest(%s::text[]) AS t(patron)
                    WHERE texto_busqueda ILIKE t.patron
                ) AS relevancia
            FROM catalogo
        )
        SELECT
            sku,
            producto,
            marca,
            categoria,
            LEFT(descripcion, 1500) AS descripcion,
            especificaciones,
            precio_venta,
            moneda,
            impuesto_incluido,
            imagen,
            disponibilidad
        FROM coincidencias
        WHERE relevancia >= %s
        ORDER BY
            CASE
                WHEN LOWER(sku) = LOWER(%s) THEN 0
                WHEN LOWER(producto) = LOWER(%s) THEN 1
                ELSE 2
            END,
            relevancia DESC,
            producto
        LIMIT 8;
    """, (
        patrones,
        max(1, (len(palabras) + 1) // 2),
        consulta,
        consulta
    ))


# ==========================================
# AGENTE DE INVENTARIO
# BÚSQUEDA DE PRODUCTOS
# ==========================================

def buscar_producto(consulta):

    consulta = consulta.strip()

    if not consulta:
        return []

    if consulta.upper().startswith("LAB-"):

        return ejecutar_consulta("""
            SELECT
                sku,
                nombre AS producto,
                stock,
                'REGISTRO FICTICIO DE LABORATORIO' AS fuente,
                CASE
                    WHEN stock = 0 THEN 'Agotado'
                    WHEN stock BETWEEN 1 AND 5 THEN 'Stock bajo'
                    WHEN stock > 5 THEN 'Disponible'
                    ELSE 'Stock no confirmado'
                END AS estado_inventario
            FROM dlustore.productos_prueba
            WHERE sku = %s
        """, (consulta.upper(),))

    patron = f"%{consulta}%"

    return ejecutar_consulta("""
        SELECT
            p.sku,
            p.name AS producto,
            b.name AS marca,
            c.name AS categoria,
            p.stock,
            CASE
                WHEN p.stock = 0 THEN 'Agotado'
                WHEN p.stock BETWEEN 1 AND %s THEN 'Stock bajo'
                WHEN p.stock > %s THEN 'Disponible'
                ELSE 'Stock no confirmado'
            END AS estado_inventario
        FROM public.products p
        LEFT JOIN public.brands b
            ON p.brand_id = b.id
        LEFT JOIN public.categories c
            ON p.category_id = c.id
        WHERE p.status = 'published'
        AND (
            p.name ILIKE %s
            OR p.sku ILIKE %s
            OR b.name ILIKE %s
            OR c.name ILIKE %s
        )
        ORDER BY p.name
        LIMIT 20;
    """, (
        STOCK_MINIMO,
        STOCK_MINIMO,
        patron,
        patron,
        patron,
        patron
    ))


# ==========================================
# PRODUCTOS AGOTADOS
# ==========================================

def obtener_productos_agotados():

    return ejecutar_consulta("""
        SELECT
            sku,
            name AS producto,
            stock
        FROM public.products
        WHERE status = 'published'
        AND stock = 0
        ORDER BY name
        LIMIT 30;
    """)


# ==========================================
# PRODUCTOS CON STOCK BAJO
# ==========================================

def obtener_stock_bajo():

    return ejecutar_consulta("""
        SELECT
            sku,
            name AS producto,
            stock
        FROM public.products
        WHERE status = 'published'
        AND stock BETWEEN 1 AND %s
        ORDER BY stock ASC, name
        LIMIT 30;
    """, (STOCK_MINIMO,))


# ==========================================
# RESUMEN GENERAL DE INVENTARIO
# ==========================================

def obtener_resumen_inventario():

    resultado = ejecutar_consulta("""
        SELECT
            COUNT(id) AS total_productos,
            COUNT(id) FILTER (
                WHERE stock = 0
            ) AS agotados,
            COUNT(id) FILTER (
                WHERE stock BETWEEN 1 AND %s
            ) AS stock_bajo,
            COUNT(id) FILTER (
                WHERE stock > %s
            ) AS disponibles,
            COUNT(id) FILTER (
                WHERE stock IS NULL OR stock < 0
            ) AS stock_no_confirmado,
            COALESCE(SUM(stock), 0) AS unidades_totales
        FROM public.products
        WHERE status = 'published';
    """, (STOCK_MINIMO, STOCK_MINIMO))

    return resultado[0]


# ==========================================
# INVENTARIO POR CATEGORÍA
# ==========================================

def obtener_inventario_por_categoria():

    return ejecutar_consulta("""
        SELECT
            COALESCE(c.name, 'Sin categoria') AS categoria,
            COUNT(p.id) AS total_productos,
            COALESCE(SUM(p.stock), 0) AS unidades,
            COUNT(p.id) FILTER (
                WHERE p.stock = 0
            ) AS agotados
        FROM public.products p
        LEFT JOIN public.categories c
            ON p.category_id = c.id
        WHERE p.status = 'published'
        GROUP BY c.name
        ORDER BY total_productos DESC;
    """)
