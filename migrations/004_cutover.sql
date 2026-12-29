CREATE OR REPLACE FUNCTION arc.mark(k text,s text,x text,act text,prev jsonb) RETURNS void LANGUAGE plpgsql AS $$
DECLARE v bigint; n bigint; a bigint=arc.actor();
BEGIN
 INSERT INTO arc.objects AS o(kind,scope,id,created_by,updated_by,deleted_at,archived)
 VALUES(k,s,x,a,a,CASE WHEN act='delete' THEN now() END,CASE WHEN act='delete' THEN prev END)
 ON CONFLICT(kind,scope,id) DO UPDATE SET updated_by=a,updated_at=clock_timestamp(),version=o.version+1,deleted_at=excluded.deleted_at,archived=excluded.archived
 RETURNING version INTO v;
 INSERT INTO arc.journal(kind,scope,id,version,op,actor,prior) VALUES(k,s,x,v,act,a,prev) RETURNING seq INTO n;
 INSERT INTO arc.outbox(seq,topic) VALUES(n,k||'.'||act);
END $$;
CREATE OR REPLACE FUNCTION arc.entity_change() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE k text=coalesce(NEW.kind,OLD.kind); x text=coalesce(NEW.id,OLD.id); p jsonb=NEW.payload;
BEGIN
 IF TG_OP='UPDATE' AND NEW IS NOT DISTINCT FROM OLD THEN RETURN NULL;END IF;
 PERFORM arc.mark(k,'',x,lower(TG_OP),CASE WHEN k='sheets' THEN OLD.payload-'rows' ELSE OLD.payload END);
 IF k='tasks' THEN
  DELETE FROM arc.relations WHERE source_kind=k AND source_id=x AND relation='links' AND target_kind IN ('docs','sheets');
  IF TG_OP='DELETE' THEN DELETE FROM task_index WHERE id=x;
  ELSE
   INSERT INTO task_index(id,assignee,status,priority,due,project,document,sheet)
    VALUES(x,(p->>'uid')::bigint,(p->>'state')::int,(p->>'level')::int,nullif(p->>'due','')::date,nullif(p->>'project','')::bigint,nullif(p->>'doc',''),nullif(p->>'sheet',''))
    ON CONFLICT(id) DO UPDATE SET assignee=excluded.assignee,status=excluded.status,priority=excluded.priority,due=excluded.due,project=excluded.project,document=excluded.document,sheet=excluded.sheet WHERE task_index IS DISTINCT FROM excluded;
   INSERT INTO arc.relations(source_kind,source_id,relation,target_kind,target_id,created_by)
   SELECT k,x,'links',t,i,arc.actor() FROM (VALUES ('sheets',p->>'sheet'),('docs',p->>'doc'))r(t,i) WHERE i<>'';
  END IF;
 END IF;
 RETURN NULL;
END $$;
CREATE OR REPLACE FUNCTION arc.track() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE b jsonb; f jsonb; k text=TG_ARGV[0]; key text=TG_ARGV[1]; s text; x text;
BEGIN
 IF TG_OP='UPDATE' AND OLD IS NOT DISTINCT FROM NEW THEN RETURN NULL;END IF;
 IF k='users' THEN
  IF TG_OP='UPDATE' AND (OLD.name,OLD.role,OLD.username,OLD.active,OLD.theme,OLD.accent,OLD.font,OLD.size) IS NOT DISTINCT FROM (NEW.name,NEW.role,NEW.username,NEW.active,NEW.theme,NEW.accent,NEW.font,NEW.size) THEN RETURN NULL; END IF;
  PERFORM arc.mark(k,'',coalesce(NEW.id,OLD.id)::text,lower(TG_OP),NULL);
  RETURN NULL;
 END IF;
 b=to_jsonb(OLD);f=to_jsonb(NEW);
 s=coalesce(f->>'sheet',b->>'sheet',''); x=coalesce(f->>key,b->>key);
 IF TG_OP='UPDATE' AND b->>key IS DISTINCT FROM x THEN
  -- A structural reorder can move another stable key into this ordinal.
  IF NOT EXISTS (SELECT FROM sheet_records WHERE k='records' AND sheet=s AND row_key=b->>key)
  AND NOT EXISTS (SELECT FROM sheet_fields WHERE k='fields' AND sheet=s AND field_key=b->>key) THEN
   PERFORM arc.mark(k,s,b->>key,'delete',b);
  END IF;
  b=NULL;
 END IF;
 IF TG_OP='DELETE' AND (EXISTS (SELECT FROM sheet_records WHERE k='records' AND sheet=s AND row_key=x)
 OR EXISTS (SELECT FROM sheet_fields WHERE k='fields' AND sheet=s AND field_key=x)) THEN RETURN NULL;END IF;
 PERFORM arc.mark(k,s,x,lower(TG_OP),b);
 RETURN NULL;
END $$;
CREATE OR REPLACE TRIGGER arc_entity AFTER INSERT OR UPDATE OR DELETE ON entities FOR EACH ROW EXECUTE FUNCTION arc.entity_change();
CREATE OR REPLACE TRIGGER arc_record AFTER INSERT OR UPDATE OR DELETE ON sheet_records FOR EACH ROW EXECUTE FUNCTION arc.track('records','row_key');
CREATE OR REPLACE TRIGGER arc_field AFTER INSERT OR UPDATE OR DELETE ON sheet_fields FOR EACH ROW EXECUTE FUNCTION arc.track('fields','field_key');
CREATE OR REPLACE TRIGGER arc_project AFTER INSERT OR UPDATE OR DELETE ON projects FOR EACH ROW EXECUTE FUNCTION arc.track('projects','id');
CREATE OR REPLACE TRIGGER arc_user AFTER INSERT OR UPDATE OR DELETE ON users FOR EACH ROW EXECUTE FUNCTION arc.track('users','id');
CREATE OR REPLACE TRIGGER arc_reminder AFTER INSERT OR UPDATE OR DELETE ON reminders FOR EACH ROW EXECUTE FUNCTION arc.track('reminders','id');
CREATE OR REPLACE TRIGGER arc_thread AFTER INSERT OR UPDATE OR DELETE ON doc_comment_item FOR EACH ROW EXECUTE FUNCTION arc.track('threads','id');
CREATE OR REPLACE TRIGGER arc_comment AFTER INSERT OR UPDATE OR DELETE ON wb_comment FOR EACH ROW EXECUTE FUNCTION arc.track('comments','id');
CREATE OR REPLACE VIEW normalized_workspace AS SELECT value FROM arc.snapshot;
CREATE OR REPLACE FUNCTION arc.freeze_body() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'inactive workspace writer' USING ERRCODE='40001';END $$;
CREATE OR REPLACE TRIGGER arc_frozen BEFORE UPDATE OF body ON workspace FOR EACH ROW EXECUTE FUNCTION arc.freeze_body();
INSERT INTO arc.migrations(version,phase) VALUES (4,'live') ON CONFLICT DO NOTHING;
