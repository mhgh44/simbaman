-- Additive, transactional display-code registry. Existing IDs and payloads are untouched.
SELECT pg_advisory_xact_lock(187260011);
CREATE TABLE IF NOT EXISTS simba_project_code(
 project bigint PRIMARY KEY, code text NOT NULL UNIQUE,
 CHECK (code ~ '^[A-Z][A-Z0-9]{1,15}$' AND code <> 'GEN')
);
CREATE TABLE IF NOT EXISTS simba_code_counter(
 prefix text NOT NULL, kind text NOT NULL CHECK(kind IN ('docs','sheets')),
 last_number bigint NOT NULL CHECK(last_number>=1), PRIMARY KEY(prefix,kind)
);
CREATE TABLE IF NOT EXISTS simba_entity_code(
 kind text NOT NULL CHECK(kind IN ('docs','sheets')),
 entity_id text NOT NULL, prefix text NOT NULL, code text NOT NULL UNIQUE,
 number bigint NOT NULL CHECK(number>=1),
 PRIMARY KEY(kind,entity_id,prefix),
 UNIQUE(prefix,kind,number),
 CHECK(code ~ '^[A-Z][A-Z0-9]{1,15}-(DOC|WS)-[0-9]{3,}$')
);
CREATE OR REPLACE FUNCTION simba_project_code_base(p_title text,p_id bigint) RETURNS text
LANGUAGE plpgsql IMMUTABLE AS $$
DECLARE t text; k text;
BEGIN
 t := lower(trim(regexp_replace(translate(coalesce(p_title,''),'يك‌۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک 01234567890123456789'),'\s+',' ','g')));
 CASE t
 WHEN 'سمپق' THEN RETURN 'SAMP';
 WHEN 'سامپق' THEN RETURN 'SAMP';
 WHEN 'کارها' THEN RETURN 'KAR';
 WHEN 'کار ها' THEN RETURN 'KAR';
 WHEN 'کار' THEN RETURN 'KAR';
 ELSE NULL;
 END CASE;
 t := replace(replace(replace(replace(replace(replace(replace(t,'چ','ch'),'خ','kh'),'ش','sh'),'ژ','zh'),'غ','gh'),'ق','q'),'ث','s');
 t := translate(t,'اآبپتجحدذرزسصضطظعفکگلمنوهیءئؤة','aabptjhdzrzssztzafkglmnvhiayvh');
 k := left(regexp_replace(upper(t),'[^A-Z0-9]','','g'),8);
 IF k !~ '^[A-Z][A-Z0-9]+$' THEN k:= 'PRJ'||p_id::text; END IF;
 RETURN left(k,16);
END $$;
CREATE OR REPLACE FUNCTION simba_assign_project_code(p_id bigint,p_title text) RETURNS text
LANGUAGE plpgsql AS $$
DECLARE base text; candidate text; existing text; suffix text; n bigint:=1;
BEGIN
 PERFORM pg_advisory_xact_lock(187260012);
 SELECT code INTO existing FROM simba_project_code WHERE project=p_id;
 IF FOUND THEN RETURN existing; END IF;
 base:=simba_project_code_base(p_title,p_id);
 candidate:=base;
 WHILE candidate='GEN' OR EXISTS(SELECT 1 FROM simba_project_code WHERE code=candidate) LOOP
   n:=n+1; suffix:=n::text;
   candidate:=left(base,16-length(suffix))||suffix;
 END LOOP;
 INSERT INTO simba_project_code(project,code) VALUES(p_id,candidate);
 RETURN candidate;
END $$;
CREATE OR REPLACE FUNCTION simba_code_prefix(p_project text) RETURNS text
LANGUAGE sql STABLE AS $$
 SELECT coalesce((SELECT code FROM simba_project_code WHERE project::text=coalesce(p_project,'')),'GEN');
$$;
CREATE OR REPLACE FUNCTION simba_assign_entity_code(p_kind text,p_id text,p_project text) RETURNS text
LANGUAGE plpgsql AS $$
DECLARE pref text; existing text; seq bigint; new_code text;
BEGIN
 IF p_kind NOT IN ('docs','sheets') THEN RETURN NULL; END IF;
 pref:=simba_code_prefix(p_project);
 SELECT code INTO existing FROM simba_entity_code WHERE kind=p_kind AND entity_id=p_id AND prefix=pref;
 IF FOUND THEN RETURN existing; END IF;
 -- The entities row is already locked by insert/update; the atomic counter UPSERT serializes concurrent allocations for this prefix/kind.
 INSERT INTO simba_code_counter(prefix,kind,last_number) VALUES(pref,p_kind,1)
 ON CONFLICT(prefix,kind) DO UPDATE SET last_number=simba_code_counter.last_number+1
 RETURNING last_number INTO seq;
 new_code:=pref||CASE WHEN p_kind='docs' THEN '-DOC-' ELSE '-WS-' END||lpad(seq::text,greatest(3,length(seq::text)),'0');
 INSERT INTO simba_entity_code(kind,entity_id,prefix,code,number) VALUES(p_kind,p_id,pref,new_code,seq);
 RETURN new_code;
END $$;
CREATE OR REPLACE FUNCTION simba_project_code_insert() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN PERFORM simba_assign_project_code(NEW.id,NEW.title); RETURN NEW; END $$;
CREATE OR REPLACE FUNCTION simba_entity_code_write() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.kind NOT IN ('docs','sheets') THEN RETURN NEW; END IF;
 IF TG_OP='UPDATE' THEN
   IF coalesce(OLD.payload->>'project','')=coalesce(NEW.payload->>'project','') THEN RETURN NEW; END IF;
 END IF;
 PERFORM simba_assign_entity_code(NEW.kind,NEW.id,NEW.payload->>'project'); RETURN NEW;
END $$;
DO $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='public.projects'::regclass AND tgname='simba_project_code_insert_trg') THEN
   CREATE TRIGGER simba_project_code_insert_trg AFTER INSERT ON public.projects FOR EACH ROW EXECUTE FUNCTION simba_project_code_insert();
 END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='public.entities'::regclass AND tgname='simba_entity_code_write_trg') THEN
   CREATE TRIGGER simba_entity_code_write_trg AFTER INSERT OR UPDATE OF payload ON public.entities FOR EACH ROW EXECUTE FUNCTION simba_entity_code_write();
 END IF;
END $$;
DO $$
DECLARE r record;
BEGIN
 FOR r IN SELECT p.id,p.title FROM projects p WHERE NOT EXISTS(SELECT 1 FROM simba_project_code k WHERE k.project=p.id)
 ORDER BY CASE WHEN trim(p.title) IN ('سمپق','سامپق','کارها','کار ها','کار') THEN 0 ELSE 1 END,p.id
 LOOP PERFORM simba_assign_project_code(r.id,r.title); END LOOP;
 FOR r IN SELECT e.kind,e.id,e.payload->>'project' AS project FROM entities e WHERE e.kind IN ('docs','sheets')
 AND NOT EXISTS(SELECT 1 FROM simba_entity_code c WHERE c.kind=e.kind AND c.entity_id=e.id AND c.prefix=simba_code_prefix(e.payload->>'project'))
 ORDER BY e.kind,e.position,e.id
 LOOP PERFORM simba_assign_entity_code(r.kind,r.id,r.project); END LOOP;
 -- Reserve codes for legacy archived sheets that can be restored.
 FOR r IN SELECT o.kind,o.id,o.archived->>'project' AS project FROM arc.objects o
 WHERE o.kind='sheets' AND o.scope='' AND o.deleted_at IS NOT NULL AND jsonb_typeof(o.archived)='object'
 AND NOT EXISTS(SELECT 1 FROM simba_entity_code c WHERE c.kind=o.kind AND c.entity_id=o.id AND c.prefix=simba_code_prefix(o.archived->>'project'))
 ORDER BY o.id
 LOOP PERFORM simba_assign_entity_code(r.kind,r.id,r.project); END LOOP;
END $$;
