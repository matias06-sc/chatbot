import os
import psycopg
from psycopg.rows import dict_row

def conectar():
    return psycopg.connect(host=os.environ['DB_HOST'], port=os.environ['DB_PORT'],
        dbname=os.environ['DB_NAME'], user=os.environ['HISTORY_DB_USER'],
        password=os.environ['HISTORY_DB_PASSWORD'], sslmode=os.getenv('DB_SSLMODE','require'),
        connect_timeout=10, row_factory=dict_row)

def obtener(owner, agent, thread):
    with conectar() as conn:
        return conn.execute('SELECT foundry_id FROM dlustore.conversaciones WHERE owner_id=%s AND agente=%s AND id=%s', (owner,agent,thread)).fetchone()

def crear(owner, agent, thread, foundry_id, titulo):
    with conectar() as conn:
        conn.execute('INSERT INTO dlustore.conversaciones(owner_id,agente,id,foundry_id,titulo) VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING', (owner,agent,thread,foundry_id,titulo[:80]))

def guardar(owner,agent,thread,message,reply):
    with conectar() as conn:
        for role, text in [('user',message),('assistant',reply)]:
            conn.execute('INSERT INTO dlustore.mensajes(owner_id,agente,conversacion_id,rol,contenido) VALUES (%s,%s,%s,%s,%s)',(owner,agent,thread,role,text))
        conn.execute('UPDATE dlustore.conversaciones SET actualizado=now() WHERE owner_id=%s AND agente=%s AND id=%s',(owner,agent,thread))

def listar(owner):
    with conectar() as conn:
        rows=conn.execute('SELECT agente,id,titulo,actualizado FROM dlustore.conversaciones WHERE owner_id=%s ORDER BY actualizado DESC',(owner,)).fetchall()
        result={'ventas':[],'almacen':[]}
        for row in rows:
            msgs=conn.execute('SELECT rol AS role, contenido AS text FROM dlustore.mensajes WHERE owner_id=%s AND agente=%s AND conversacion_id=%s ORDER BY id',(owner,row['agente'],row['id'])).fetchall()
            result[row['agente']].append(dict(id=str(row['id']),title=row['titulo'],updated=int(row['actualizado'].timestamp()*1000),started=True,messages=msgs))
        return result

def editar(owner,agent,thread,title):
    with conectar() as conn:
        conn.execute('UPDATE dlustore.conversaciones SET titulo=%s WHERE owner_id=%s AND agente=%s AND id=%s',(title,owner,agent,thread))

def eliminar(owner,agent,thread):
    with conectar() as conn:
        conn.execute('DELETE FROM dlustore.conversaciones WHERE owner_id=%s AND agente=%s AND id=%s',(owner,agent,thread))

def memoria(owner,agent,thread,consulta):
    # Combina mensajes recientes y coincidencias textuales en conversaciones previas.
    with conectar() as conn:
        rows=conn.execute("""
            SELECT id, rol, contenido FROM dlustore.mensajes
            WHERE owner_id=%s AND agente=%s AND conversacion_id<>%s
            ORDER BY id DESC LIMIT 40
        """,(owner,agent,thread)).fetchall()
        relevant=conn.execute("""
            SELECT id, rol, contenido FROM dlustore.mensajes
            WHERE owner_id=%s AND agente=%s AND conversacion_id<>%s
              AND to_tsvector('spanish', contenido) @@ plainto_tsquery('spanish', %s)
            ORDER BY id DESC LIMIT 16
        """,(owner,agent,thread,consulta[:500])).fetchall()
        combined={r['id']:r for r in rows+relevant}
        return [{'rol':r['rol'],'contenido':r['contenido'][:1200]} for r in sorted(combined.values(),key=lambda r:r['id'])]
