
import os
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()

STOCK_MINIMO = 5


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
        row_factory=dict_row
    )


def ejecutar_consulta(sql, parametros=()):
    with obtener_conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, parametros)
            return cursor.fetchall()


def buscar_producto(consulta):
    consulta = consulta.strip()

    if not consulta:
        return []

    if consulta.upper().startswith("LAB-"):
        return ejecutar_consulta("""
            SELECT sku, nombre AS producto, stock,
                   'REGISTRO FICTICIO DE LABORATORIO' AS fuente,
                   CASE WHEN stock = 0 THEN 'Agotado'
                        WHEN stock <= 5 THEN 'Stock bajo'
                        ELSE 'Disponible' END AS estado_inventario
            FROM dlustore.productos_prueba WHERE sku = %s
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
        LEFT JOIN public.brands b ON p.brand_id = b.id
        LEFT JOIN public.categories c ON p.category_id = c.id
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
