\set ON_ERROR_STOP on
BEGIN;
SET LOCAL lock_timeout='4s';
SELECT pg_advisory_xact_lock(735126);
LOCK TABLE workspace, entities, sheet_fields, sheet_records, task_index, users, projects, reminders, doc_comment_item, wb_comment IN SHARE ROW EXCLUSIVE MODE;
DO $$BEGIN IF NOT EXISTS(SELECT FROM arc.migrations WHERE version=4 AND phase='live') THEN RAISE EXCEPTION 'not active';END IF;END$$;
DROP TRIGGER arc_meta ON simba_task_meta;
DROP TRIGGER arc_steps ON entities;
DROP TRIGGER arc_task_comments ON tsk_disc_comment;
DROP TRIGGER arc_planning ON simba_task_planning;
DROP TRIGGER arc_tree ON simba_doc_tree;
DROP TRIGGER arc_settings ON wb_field;
DROP TRIGGER arc_frozen ON workspace;
DROP TRIGGER arc_entity ON entities;
DROP TRIGGER arc_record ON sheet_records;
DROP TRIGGER arc_field ON sheet_fields;
DROP TRIGGER arc_project ON projects;
DROP TRIGGER arc_user ON users;
DROP TRIGGER arc_reminder ON reminders;
DROP TRIGGER arc_thread ON doc_comment_item;
DROP TRIGGER arc_comment ON wb_comment;
ALTER TABLE task_index DROP CONSTRAINT arc_valid_status, DROP CONSTRAINT arc_valid_priority;
UPDATE workspace SET rev=rev+1,body=(SELECT value::text FROM arc.snapshot) WHERE id=1;
CREATE OR REPLACE VIEW normalized_workspace AS SELECT jsonb_build_object('tasks',COALESCE(jsonb_agg(payload ORDER BY position) FILTER(WHERE kind='tasks'),'[]'::jsonb),'docs',COALESCE(jsonb_agg(payload ORDER BY position) FILTER(WHERE kind='docs'),'[]'::jsonb),'sheets',COALESCE(jsonb_agg(payload ORDER BY position) FILTER(WHERE kind='sheets'),'[]'::jsonb)) value FROM entities;
\ir 003_reconcile.sql
UPDATE arc.migrations SET phase='retired' WHERE version=4;
ALTER VIEW arc_workspace SET SCHEMA arc;
DO $$BEGIN EXECUTE format('ALTER SCHEMA arc RENAME TO %I','arc_history_'||txid_current());END$$;
COMMIT;
