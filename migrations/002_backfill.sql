INSERT INTO arc.objects(kind,scope,id,imported)
SELECT kind,'',id,true FROM entities UNION ALL SELECT 'records',sheet,row_key,true FROM sheet_records
UNION ALL SELECT 'fields',sheet,field_key,true FROM sheet_fields
UNION ALL SELECT 'projects','',id::text,true FROM projects
UNION ALL SELECT 'users','',id::text,true FROM users
UNION ALL SELECT 'reminders','',id::text,true FROM reminders
UNION ALL SELECT 'threads','',id::text,true FROM doc_comment_item
UNION ALL SELECT 'comments',sheet,id::text,true FROM wb_comment
ON CONFLICT DO NOTHING;
UPDATE arc.objects o SET created_by=p.created_by,created_at=p.created_at FROM projects p WHERE o.kind='projects' AND o.id=p.id::text AND o.imported AND o.version=1 AND p.created_at IS NOT NULL;
UPDATE arc.objects o SET created_by=r.created_by,created_at=coalesce(r.created_at,o.created_at),updated_by=r.updated_by,updated_at=coalesce(r.updated_at,o.updated_at) FROM wb_record r WHERE o.kind='records' AND o.scope=r.sheet AND o.id=r.row_key AND o.imported AND o.version=1;
SELECT arc.task_links();
DO $$ BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='arc_valid_status' AND conrelid='task_index'::regclass) THEN
 ALTER TABLE task_index ADD CONSTRAINT arc_valid_status FOREIGN KEY(status) REFERENCES arc.statuses(id);
 ALTER TABLE task_index ADD CONSTRAINT arc_valid_priority CHECK(priority BETWEEN 0 AND 2);
 END IF;
END $$;
INSERT INTO arc.migrations(version,phase) VALUES (2,'backfill') ON CONFLICT DO NOTHING;
