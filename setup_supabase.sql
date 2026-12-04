-- Instalación inicial o reparación. No ejecutar si todo funciona.
-- Requiere los roles dlustore_history y dlustore_inventory ya creados.
BEGIN;
CREATE SCHEMA IF NOT EXISTS dlustore;
REVOKE ALL ON SCHEMA dlustore FROM PUBLIC;
GRANT CONNECT ON DATABASE postgres TO dlustore_history;
CREATE TABLE IF NOT EXISTS dlustore.productos_prueba (
 sku text PRIMARY KEY, nombre text NOT NULL, stock integer NOT NULL CHECK(stock>=0)
);
INSERT INTO dlustore.productos_prueba(sku,nombre,stock)
SELECT 'LAB-'||lpad(i::text,3,'0'), 'Producto ficticio de laboratorio '||i, i+7 FROM generate_series(1,20) i ON CONFLICT (sku) DO NOTHING;
CREATE TABLE IF NOT EXISTS dlustore.conversaciones (
 owner_id uuid NOT NULL, agente text NOT NULL CHECK(agente IN ('ventas','almacen')),
 id uuid NOT NULL, foundry_id text NOT NULL, titulo text NOT NULL,
 actualizado timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(owner_id,agente,id)
);
CREATE TABLE IF NOT EXISTS dlustore.mensajes (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 owner_id uuid NOT NULL, agente text NOT NULL, conversacion_id uuid NOT NULL,
 rol text NOT NULL CHECK(rol IN ('user','assistant')), contenido text NOT NULL,
 creado timestamptz NOT NULL DEFAULT now(),
 FOREIGN KEY(owner_id,agente,conversacion_id) REFERENCES dlustore.conversaciones(owner_id,agente,id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS dlu_mensajes_historial_idx ON dlustore.mensajes(owner_id,agente,conversacion_id,id);
REVOKE ALL ON ALL TABLES IN SCHEMA dlustore FROM PUBLIC, anon, authenticated;
GRANT USAGE ON SCHEMA dlustore TO dlustore_inventory,dlustore_history;
GRANT SELECT ON dlustore.productos_prueba TO dlustore_inventory;
GRANT SELECT, INSERT, UPDATE, DELETE ON dlustore.conversaciones TO dlustore_history;
GRANT SELECT, INSERT ON dlustore.mensajes TO dlustore_history;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA dlustore TO dlustore_history;
ALTER TABLE dlustore.conversaciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE dlustore.mensajes ENABLE ROW LEVEL SECURITY;
ALTER TABLE dlustore.productos_prueba ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS history_conversations_access ON dlustore.conversaciones;
CREATE POLICY history_conversations_access ON dlustore.conversaciones FOR ALL TO dlustore_history USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS history_messages_access ON dlustore.mensajes;
CREATE POLICY history_messages_access ON dlustore.mensajes FOR ALL TO dlustore_history USING (true) WITH CHECK (true);
DROP POLICY IF EXISTS inventory_read_test_products ON dlustore.productos_prueba;
CREATE POLICY inventory_read_test_products ON dlustore.productos_prueba FOR SELECT TO dlustore_inventory USING (true);
COMMIT;
