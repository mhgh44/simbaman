\set ON_ERROR_STOP on
BEGIN;
SET LOCAL lock_timeout='4s';
SET LOCAL statement_timeout='55s';
SELECT pg_advisory_xact_lock(735126);
LOCK TABLE workspace, entities, sheet_fields, sheet_records, task_index, users, projects, reminders, doc_comment_item, wb_comment IN SHARE ROW EXCLUSIVE MODE;
SELECT to_regclass('arc.migrations') IS NULL AS fresh \gset
\if :fresh
\ir 001_expand.sql
\ir 002_backfill.sql
\ir 003_reconcile.sql
\ir 004_cutover.sql
\ir 005_modules.sql
\else
DO $$ BEGIN IF NOT EXISTS(SELECT FROM arc.migrations WHERE version=4 AND phase='live') THEN RAISE EXCEPTION 'incomplete schema'; END IF; END $$;
\endif
COMMIT;
