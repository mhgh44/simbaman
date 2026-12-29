CREATE TABLE IF NOT EXISTS arc.checklist(
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 task text NOT NULL,kind text GENERATED ALWAYS AS ('tasks'::text) STORED,scope text GENERATED ALWAYS AS (''::text) STORED,
 position integer NOT NULL CHECK(position>0),label text NOT NULL,checked boolean NOT NULL,
 created_by bigint REFERENCES users(id),updated_by bigint REFERENCES users(id),
 created_at timestamptz NOT NULL DEFAULT now(),updated_at timestamptz NOT NULL DEFAULT now(),
 version bigint NOT NULL DEFAULT 1 CHECK(version>0),deleted_at timestamptz,
 FOREIGN KEY(kind,scope,task) REFERENCES arc.objects(kind,scope,id) DEFERRABLE INITIALLY DEFERRED);
CREATE INDEX IF NOT EXISTS arc_checklist_by_task ON arc.checklist(task,position) WHERE deleted_at IS NULL;
CREATE OR REPLACE FUNCTION arc.check_items(t text,body text) RETURNS void LANGUAGE plpgsql AS $$
DECLARE line record; keep bigint[]='{}'; item bigint; a bigint=arc.actor();
BEGIN
 FOR line IN SELECT i::int n,regexp_replace(v,'^\[[x ]\] ?','') label,left(v,3)='[x]' checked FROM unnest(string_to_array(coalesce(body,''),E'\n')) WITH ORDINALITY AS s(v,i) WHERE v<>'' LOOP
  SELECT id INTO item FROM arc.checklist l WHERE l.task=t AND l.label=line.label AND NOT(l.id=ANY(keep))
   ORDER BY (l.deleted_at IS NULL) DESC,(l.position=line.n) DESC,l.id LIMIT 1;
  IF item IS NULL THEN
   INSERT INTO arc.checklist(task,position,label,checked,created_by,updated_by) VALUES(t,line.n,line.label,line.checked,a,a) RETURNING id INTO item;
  ELSE
   UPDATE arc.checklist SET checked=line.checked,position=line.n,deleted_at=NULL,version=version+1,updated_by=a,updated_at=now() WHERE id=item AND (checked<>line.checked OR position<>line.n OR deleted_at IS NOT NULL);
  END IF;
  keep=array_append(keep,item);
 END LOOP;
 UPDATE arc.checklist SET deleted_at=now(),updated_at=now(),updated_by=a,version=version+1 WHERE task=t AND deleted_at IS NULL AND NOT(id=ANY(keep));
END $$;
CREATE OR REPLACE FUNCTION arc.steps_changed() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF coalesce(NEW.kind,OLD.kind)='tasks' AND OLD.payload->>'steps' IS DISTINCT FROM NEW.payload->>'steps' THEN
  PERFORM arc.check_items(coalesce(NEW.id,OLD.id),NEW.payload->>'steps');
 END IF;
 RETURN NULL;
END $$;
SELECT arc.check_items(id,payload->>'steps') FROM entities WHERE kind='tasks' AND coalesce(payload->>'steps','')<>'';
CREATE OR REPLACE TRIGGER arc_steps AFTER INSERT OR UPDATE OR DELETE ON entities FOR EACH ROW EXECUTE FUNCTION arc.steps_changed();
INSERT INTO arc.objects(kind,scope,id,imported)
SELECT 'task_meta','',task,true FROM simba_task_meta
UNION ALL SELECT 'task_comments','',id::text,true FROM tsk_disc_comment
UNION ALL SELECT 'task_planning','',task,true FROM simba_task_planning
UNION ALL SELECT 'doc_tree','',id::text,true FROM simba_doc_tree
UNION ALL SELECT 'field_settings',sheet,field,true FROM wb_field ON CONFLICT DO NOTHING;
CREATE OR REPLACE TRIGGER arc_meta AFTER INSERT OR UPDATE OR DELETE ON simba_task_meta FOR EACH ROW EXECUTE FUNCTION arc.track('task_meta','task');
CREATE OR REPLACE TRIGGER arc_task_comments AFTER INSERT OR UPDATE OR DELETE ON tsk_disc_comment FOR EACH ROW EXECUTE FUNCTION arc.track('task_comments','id');
CREATE OR REPLACE TRIGGER arc_planning AFTER INSERT OR UPDATE OR DELETE ON simba_task_planning FOR EACH ROW EXECUTE FUNCTION arc.track('task_planning','task');
CREATE OR REPLACE TRIGGER arc_tree AFTER INSERT OR UPDATE OR DELETE ON simba_doc_tree FOR EACH ROW EXECUTE FUNCTION arc.track('doc_tree','id');
CREATE OR REPLACE TRIGGER arc_settings AFTER INSERT OR UPDATE OR DELETE ON wb_field FOR EACH ROW EXECUTE FUNCTION arc.track('field_settings','field');
CREATE OR REPLACE VIEW arc.subtasks AS SELECT task,parent,project,position FROM simba_task_meta WHERE NOT deleted AND parent IS NOT NULL;
CREATE OR REPLACE VIEW arc.task_edges AS SELECT source,kind,target,project FROM simba_task_relations;
CREATE OR REPLACE VIEW arc.roles AS SELECT role,count(*) FILTER(WHERE active=1) AS active_members FROM users GROUP BY role;
CREATE OR REPLACE VIEW arc.deliveries AS SELECT id AS event,'bale' AS channel,status,tries AS attempts FROM events WHERE status<>'local'
 UNION ALL SELECT event,'push','queued',attempts FROM phone_jobs;
CREATE OR REPLACE VIEW arc.file_metadata AS
 SELECT 'task' AS kind,task AS parent,id::text,byte_count AS bytes,mime FROM tsk_disc_attachment WHERE NOT deleted
 UNION ALL SELECT 'sheet',sheet,id::text,octet_length(body),mime FROM wb_attachment
 UNION ALL SELECT 'doc',doc,digest::text,raw_size,NULL FROM simba_doc_asset_blobs;
CREATE OR REPLACE VIEW arc.task_list AS SELECT e.id,e.title,e.position,t.status,t.priority,t.due,t.project,t.assignee,t.document,t.sheet,o.version,o.updated_at
 FROM entities e JOIN task_index t USING(id) JOIN arc.objects o ON o.kind=e.kind AND o.scope='' AND o.id=e.id WHERE e.kind='tasks';
INSERT INTO arc.migrations(version,phase) VALUES (5,'modules') ON CONFLICT DO NOTHING;
