
import os
import time
import logging

import psycopg
from psycopg.rows import dict_row


logger = logging.getLogger(__name__)

MAX_REINTENTOS = 3


# ==========================================
# CONEXIÓN CON SUPABASE
# ==========================================

def conectar():

    for intento in range(MAX_REINTENTOS):

        try:

            return psycopg.connect(
                host=os.environ['DB_HOST'],
                port=os.environ['DB_PORT'],
                dbname=os.environ['DB_NAME'],
                user=os.environ['HISTORY_DB_USER'],
                password=os.environ['HISTORY_DB_PASSWORD'],
                sslmode=os.getenv('DB_SSLMODE', 'require'),
                connect_timeout=10,
                row_factory=dict_row,
                keepalives=1,
                keepalives_idle=30,
                keepalives_interval=10,
                keepalives_count=3
            )

        except psycopg.OperationalError:

            logger.warning(
                'Error de conexión con Supabase. Intento %s/%s',
                intento + 1,
                MAX_REINTENTOS
            )

            if intento == MAX_REINTENTOS - 1:
                raise

            time.sleep(2 ** intento)


# ==========================================
# OBTENER CONVERSACIÓN
# ==========================================

def obtener(owner, agent, thread):

    with conectar() as conn:

        return conn.execute("""
            SELECT foundry_id
            FROM dlustore.conversaciones
            WHERE owner_id = %s
              AND agente = %s
              AND id = %s
        """, (owner, agent, thread)).fetchone()


# ==========================================
# CREAR CONVERSACIÓN
# ==========================================

def crear(owner, agent, thread, foundry_id, titulo):

    with conectar() as conn:

        conn.execute("""
            INSERT INTO dlustore.conversaciones (
                owner_id,
                agente,
                id,
                foundry_id,
                titulo
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
        """, (
            owner,
            agent,
            thread,
            foundry_id,
            titulo[:80]
        ))


# ==========================================
# GUARDAR MENSAJES
# ==========================================

def guardar(owner, agent, thread, message, reply):

    with conectar() as conn:

        conversacion = conn.execute("""
            SELECT id
            FROM dlustore.conversaciones
            WHERE owner_id = %s
              AND agente = %s
              AND id = %s
            FOR UPDATE
        """, (owner, agent, thread)).fetchone()

        if conversacion is None:

            raise ValueError(
                'La conversación no existe o no pertenece al visitante.'
            )

        for role, text in [
            ('user', message),
            ('assistant', reply)
        ]:

            conn.execute("""
                INSERT INTO dlustore.mensajes (
                    owner_id,
                    agente,
                    conversacion_id,
                    rol,
                    contenido
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                owner,
                agent,
                thread,
                role,
                text
            ))

        conn.execute("""
            UPDATE dlustore.conversaciones
            SET actualizado = now()
            WHERE owner_id = %s
              AND agente = %s
              AND id = %s
        """, (owner, agent, thread))


# ==========================================
# RECUPERAR HISTORIAL INDIVIDUAL
# ==========================================

def listar(owner):

    result = {
        'ventas': [],
        'almacen': []
    }

    with conectar() as conn:

        rows = conn.execute("""
            SELECT agente, id, titulo, actualizado
            FROM dlustore.conversaciones
            WHERE owner_id = %s
            ORDER BY actualizado DESC
        """, (owner,)).fetchall()

        for row in rows:

            if row['agente'] not in result:
                continue

            msgs = conn.execute("""
                SELECT
                    rol AS role,
                    contenido AS text
                FROM dlustore.mensajes
                WHERE owner_id = %s
                  AND agente = %s
                  AND conversacion_id = %s
                ORDER BY id
            """, (
                owner,
                row['agente'],
                row['id']
            )).fetchall()

            result[row['agente']].append({
                'id': str(row['id']),
                'title': row['titulo'],
                'updated': int(
                    row['actualizado'].timestamp() * 1000
                ),
                'started': True,
                'messages': msgs
            })

    return result


# ==========================================
# RENOMBRAR CONVERSACIÓN
# ==========================================

def editar(owner, agent, thread, title):

    with conectar() as conn:

        conn.execute("""
            UPDATE dlustore.conversaciones
            SET titulo = %s
            WHERE owner_id = %s
              AND agente = %s
              AND id = %s
        """, (
            title[:80],
            owner,
            agent,
            thread
        ))


# ==========================================
# ELIMINAR CONVERSACIÓN
# ==========================================

def eliminar(owner, agent, thread):

    with conectar() as conn:

        conn.execute("""
            DELETE FROM dlustore.mensajes
            WHERE owner_id = %s
              AND agente = %s
              AND conversacion_id = %s
        """, (owner, agent, thread))

        conn.execute("""
            DELETE FROM dlustore.conversaciones
            WHERE owner_id = %s
              AND agente = %s
              AND id = %s
        """, (owner, agent, thread))


# ==========================================
# MEMORIA PERSISTENTE E INDIVIDUAL
# ==========================================

def memoria(owner, agent, thread, consulta):

    with conectar() as conn:

        # Recuperar mensajes recientes de otros chats
        # del mismo visitante y del mismo agente.

        rows = conn.execute("""
            SELECT id, rol, contenido
            FROM dlustore.mensajes
            WHERE owner_id = %s
              AND agente = %s
              AND conversacion_id <> %s
            ORDER BY id DESC
            LIMIT 40
        """, (
            owner,
            agent,
            thread
        )).fetchall()

        # Buscar mensajes relacionados con la consulta.

        relevant = conn.execute("""
            SELECT id, rol, contenido
            FROM dlustore.mensajes
            WHERE owner_id = %s
              AND agente = %s
              AND conversacion_id <> %s
              AND to_tsvector('spanish', contenido)
                  @@ plainto_tsquery('spanish', %s)
            ORDER BY id DESC
            LIMIT 16
        """, (
            owner,
            agent,
            thread,
            consulta[:500]
        )).fetchall()

        # Evitar mensajes duplicados.

        combined = {
            row['id']: row
            for row in rows + relevant
        }

        ordered = sorted(
            combined.values(),
            key=lambda row: row['id']
        )

        return [
            {
                'rol': row['rol'],
                'contenido': row['contenido'][:1200]
            }
            for row in ordered
        ]
