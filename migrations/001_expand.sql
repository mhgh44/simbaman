CREATE SCHEMA IF NOT EXISTS arc;
CREATE TABLE IF NOT EXISTS arc.migrations(version int PRIMARY KEY, applied timestamptz NOT NULL DEFAULT now(), phase text NOT NULL);
CREATE TABLE IF NOT EXISTS arc.objects(
 space bigint NOT NULL DEFAULT 1 REFERENCES workspace(id) ON DELETE RESTRICT CHECK(space=1),
 kind text NOT NULL, scope text NOT NULL DEFAULT '', id text NOT NULL CHECK(id<>''),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0), created_by bigint REFERENCES users(id), updated_by bigint REFERENCES users(id),
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 imported boolean NOT NULL DEFAULT false, deleted_at timestamptz, archived jsonb, PRIMARY KEY(kind,scope,id));
CREATE INDEX IF NOT EXISTS arc_trash ON arc.objects(deleted_at) WHERE deleted_at IS NOT NULL;
CREATE TABLE IF NOT EXISTS arc.statuses(id smallint PRIMARY KEY CHECK(id BETWEEN 0 AND 2), name text UNIQUE NOT NULL);
INSERT INTO arc.statuses VALUES (0,'todo'),(1,'doing'),(2,'done') ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS arc.relations(
 source_kind text NOT NULL, source_scope text NOT NULL DEFAULT '', source_id text NOT NULL, relation text NOT NULL,
 target_kind text NOT NULL,target_scope text NOT NULL DEFAULT '',target_id text NOT NULL,
 created_by bigint REFERENCES users(id),created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(source_kind,source_scope,source_id,relation,target_kind,target_scope,target_id),
 FOREIGN KEY(source_kind,source_scope,source_id) REFERENCES arc.objects(kind,scope,id) DEFERRABLE INITIALLY DEFERRED,
 FOREIGN KEY(target_kind,target_scope,target_id) REFERENCES arc.objects(kind,scope,id) DEFERRABLE INITIALLY DEFERRED,
 CHECK((source_kind,source_scope,source_id)<>(target_kind,target_scope,target_id)));
CREATE INDEX IF NOT EXISTS arc_inbound ON arc.relations(target_kind,target_scope,target_id);
CREATE TABLE IF NOT EXISTS arc.receipts(actor bigint REFERENCES users(id), key text CHECK(length(key) BETWEEN 12 AND 96),fingerprint text NOT NULL,result jsonb,ts timestamptz NOT NULL DEFAULT now(),PRIMARY KEY(actor,key));
CREATE TABLE IF NOT EXISTS arc.journal(
 seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,kind text NOT NULL, scope text NOT NULL, id text NOT NULL,version bigint NOT NULL,
 op text NOT NULL,actor bigint REFERENCES users(id),ts timestamptz NOT NULL DEFAULT clock_timestamp(),prior jsonb, tx bigint NOT NULL DEFAULT txid_current(),
 UNIQUE(kind,scope,id,version),FOREIGN KEY(kind,scope,id) REFERENCES arc.objects(kind,scope,id));
CREATE INDEX IF NOT EXISTS arc_journal_tx ON arc.journal(tx);
CREATE TABLE IF NOT EXISTS arc.outbox(
 seq bigint PRIMARY KEY REFERENCES arc.journal(seq),topic text NOT NULL,queued_at timestamptz NOT NULL DEFAULT now(),delivered_at timestamptz,attempts integer NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS arc_ready ON arc.outbox(seq) WHERE delivered_at IS NULL;
CREATE INDEX IF NOT EXISTS arc_task_filter ON task_index(assignee,status,due);
CREATE INDEX IF NOT EXISTS arc_task_board ON task_index(project,status,priority,due);
CREATE INDEX IF NOT EXISTS arc_entity_order ON entities(kind,position);
CREATE INDEX IF NOT EXISTS arc_project_search ON entities((coalesce(payload->>'project','')),kind,position);
CREATE INDEX IF NOT EXISTS arc_title ON entities(lower(title) text_pattern_ops);
CREATE OR REPLACE VIEW arc.members AS SELECT 1::bigint AS space,id AS uid,role,active FROM users;
CREATE OR REPLACE VIEW arc.cells AS SELECT r.sheet,r.row_key,f.field_key,r.cells->(f.ordinal-1) AS value FROM sheet_records r JOIN sheet_fields f USING(sheet);
CREATE OR REPLACE VIEW arc.assignments AS SELECT id AS task,assignee FROM task_index WHERE assignee IS NOT NULL;
CREATE OR REPLACE VIEW arc.sheet_live AS
 SELECT e.id, jsonb_set(e.payload,'{rows}',coalesce((SELECT jsonb_agg(r.cells ORDER BY r.ordinal) FROM sheet_records r WHERE r.sheet=e.id),'[]'::jsonb)) payload FROM entities e WHERE kind='sheets';
CREATE OR REPLACE VIEW arc.live AS SELECT kind,id,title,position,payload FROM entities WHERE kind<>'sheets'
 UNION ALL SELECT e.kind,e.id,e.title,e.position,s.payload FROM entities e JOIN arc.sheet_live s USING(id) WHERE e.kind='sheets';
CREATE OR REPLACE VIEW arc.snapshot AS SELECT jsonb_build_object(
 'tasks', coalesce(jsonb_agg(payload ORDER BY position) FILTER(WHERE kind='tasks'),'[]'::jsonb),
 'docs', coalesce(jsonb_agg(payload ORDER BY position) FILTER(WHERE kind='docs'),'[]'::jsonb),
 'sheets',coalesce(jsonb_agg(payload ORDER BY position) FILTER(WHERE kind='sheets'),'[]'::jsonb)) AS value FROM arc.live;
CREATE OR REPLACE VIEW arc_workspace AS SELECT id, rev,(SELECT value::text FROM arc.snapshot) AS body FROM workspace;
CREATE OR REPLACE FUNCTION arc.actor() RETURNS bigint LANGUAGE sql STABLE AS $$SELECT nullif(current_setting('simba.actor',true),'')::bigint$$;
CREATE OR REPLACE FUNCTION arc.task_links() RETURNS void LANGUAGE sql AS $$
 INSERT INTO arc.relations(source_kind,source_id,relation,target_kind,target_id)
 SELECT 'tasks',id,'links',t,k FROM task_index CROSS JOIN LATERAL (VALUES ('sheets',sheet),('docs',document)) AS r(t,k) WHERE k IS NOT NULL ON CONFLICT DO NOTHING
$$;
INSERT INTO arc.migrations(version,phase) VALUES (1,'expand') ON CONFLICT DO NOTHING;
