import user_enforce as ue
"""Workbooks: authenticated, stable-key operations; legacy workspace is the compatibility mirror."""
import json,re,uuid,datetime,base64,io
from urllib.parse import parse_qs,urlsplit,quote
from psycopg.types.json import Jsonb
import sync
import workbook_types as types
import workbook_formula as formula
import workbook_query as query
import workbook_io as tableio

WRITE={'owner','admin','manager','member'}
DELETE={'owner','admin','manager'}
ID=re.compile(r'^[a-zA-Z0-9_-]{1,64}$')
def ident(x):
    if not isinstance(x,str) or not ID.fullmatch(x): raise ValueError('invalid identifier')
    return x
def ensure(db):
    db.execute("""CREATE TABLE IF NOT EXISTS wb_field (sheet text NOT NULL, field text NOT NULL, type text NOT NULL, settings jsonb NOT NULL DEFAULT '{}', PRIMARY KEY(sheet,field));
CREATE TABLE IF NOT EXISTS wb_record (sheet text NOT NULL,row_key text NOT NULL,auto_id bigserial,created_by bigint,created_at timestamptz,updated_by bigint,updated_at timestamptz,PRIMARY KEY(sheet,row_key));
ALTER TABLE wb_record ADD COLUMN IF NOT EXISTS private boolean NOT NULL DEFAULT false;
CREATE TABLE IF NOT EXISTS wb_record_access(sheet text NOT NULL,row_key text NOT NULL,uid bigint NOT NULL,PRIMARY KEY(sheet,row_key,uid));
CREATE TABLE IF NOT EXISTS wb_conversion(id bigserial PRIMARY KEY,sheet text NOT NULL,field text NOT NULL,actor bigint NOT NULL,old_type text NOT NULL,old_settings jsonb NOT NULL,before_values jsonb NOT NULL,after_values jsonb NOT NULL,created timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS wb_history (id bigserial PRIMARY KEY,sheet text NOT NULL,row_key text NOT NULL,field text,actor bigint,changed timestamptz DEFAULT now(),before_value text,after_value text);
CREATE INDEX IF NOT EXISTS wb_history_row ON wb_history(sheet,row_key,id DESC);
CREATE TABLE IF NOT EXISTS wb_comment (id bigserial PRIMARY KEY,sheet text NOT NULL,row_key text NOT NULL,actor bigint NOT NULL,created timestamptz DEFAULT now(),body text NOT NULL);
CREATE INDEX IF NOT EXISTS wb_comment_row ON wb_comment(sheet,row_key,id DESC);
CREATE TABLE IF NOT EXISTS wb_view (id text PRIMARY KEY,sheet text NOT NULL,owner bigint NOT NULL,shared boolean NOT NULL DEFAULT false,name text NOT NULL,kind text NOT NULL,config jsonb NOT NULL DEFAULT '{}');
CREATE INDEX IF NOT EXISTS wb_view_access ON wb_view(sheet,owner,shared);
CREATE TABLE IF NOT EXISTS wb_sheet_tombstone(sheet text PRIMARY KEY,deleted timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS wb_attachment(id text PRIMARY KEY,sheet text NOT NULL,owner bigint NOT NULL,name text NOT NULL,mime text NOT NULL,body bytea NOT NULL,created timestamptz DEFAULT now());
CREATE INDEX IF NOT EXISTS wb_sheet_record_key ON sheet_records(sheet,row_key);
CREATE TABLE IF NOT EXISTS wb_cell_direction(sheet text NOT NULL,row_key text NOT NULL,field text NOT NULL,direction text NOT NULL CHECK(direction IN ('rtl','ltr')),updated_by bigint NOT NULL,updated_at timestamptz NOT NULL DEFAULT now(),PRIMARY KEY(sheet,row_key,field));
INSERT INTO wb_record(sheet,row_key) SELECT sheet,row_key FROM sheet_records ORDER BY sheet,ordinal ON CONFLICT DO NOTHING""")

def optimize_projection(db):
    db.execute("""CREATE OR REPLACE FUNCTION public.sync_simba_sheet(sid text, data jsonb)
RETURNS void LANGUAGE plpgsql AS $body$
BEGIN
 DELETE FROM sheet_fields WHERE sheet=sid AND ordinal>coalesce(jsonb_array_length(data->'cols'),0);
 DELETE FROM sheet_records WHERE sheet=sid AND ordinal>coalesce(jsonb_array_length(data->'rows'),0);
 IF data IS NULL THEN RETURN; END IF;
 INSERT INTO sheet_fields(sheet,ordinal,label,field_key,field_type)
 SELECT sid,f.n,f.v,coalesce(k.v,'c'||(f.n-1)),coalesce(t.v,'text')
 FROM jsonb_array_elements_text(data->'cols') WITH ORDINALITY AS f(v,n)
 LEFT JOIN jsonb_array_elements_text(data->'colIds') WITH ORDINALITY AS k(v,n) ON k.n=f.n
 LEFT JOIN jsonb_array_elements_text(data->'formats') WITH ORDINALITY AS t(v,n) ON t.n=f.n
 ON CONFLICT(sheet,ordinal) DO UPDATE SET label=excluded.label,field_key=excluded.field_key,field_type=excluded.field_type
 WHERE (sheet_fields.label,sheet_fields.field_key,sheet_fields.field_type) IS DISTINCT FROM (excluded.label,excluded.field_key,excluded.field_type);
 INSERT INTO sheet_records(sheet,ordinal,cells,row_key)
 SELECT sid,r.n,r.v,coalesce(k.v,'r'||(r.n-1))
 FROM jsonb_array_elements(data->'rows') WITH ORDINALITY AS r(v,n)
 LEFT JOIN jsonb_array_elements_text(data->'rowIds') WITH ORDINALITY AS k(v,n) ON k.n=r.n
 ON CONFLICT(sheet,ordinal) DO UPDATE SET cells=excluded.cells,row_key=excluded.row_key
 WHERE (sheet_records.cells,sheet_records.row_key) IS DISTINCT FROM (excluded.cells,excluded.row_key);
END $body$""")
def optimize_cell_patch(db):
    # Keep revisions and the existing normalized entity mirror, but avoid reprojecting 10k unchanged rows.
    f=db.execute("SELECT pg_get_functiondef('rebuild_simba()'::regprocedure) AS fn").fetchone()['fn']
    marker=' INSERT INTO revisions(rev,body) VALUES(NEW.rev,data);'
    if 'simba.workbook_patch' not in f:
        assert marker in f
        f=f.replace(marker,marker+"\n IF coalesce(current_setting('simba.workbook_patch',true),'')<>'' THEN\n  UPDATE entities e SET payload=x FROM jsonb_array_elements(data->'sheets') x WHERE e.kind='sheets' AND e.id=current_setting('simba.workbook_patch',true) AND x->>'id'=e.id;\n  RETURN NEW;\n END IF;",1)
        db.execute(f)
    f=db.execute("SELECT pg_get_functiondef('simba_sheet_changed()'::regprocedure) AS fn").fetchone()['fn']
    if 'simba.workbook_patch' not in f:
        marker='BEGIN'
        assert marker in f
        f=f.replace(marker,marker+"\n IF TG_OP='UPDATE' AND NEW.kind='sheets' AND NEW.id=coalesce(current_setting('simba.workbook_patch',true),'') THEN RETURN NULL; END IF;",1)
        db.execute(f)
def persist_cells(db,obj,s,rev,touched):
    from arc import store
    sid=s['id'];positions={k:i for i,k in enumerate(s['rowIds'])}
    for rid in sorted({x[0] for x in touched}):
        cur=db.execute('UPDATE sheet_records SET cells=%s WHERE sheet=%s AND row_key=%s',(Jsonb(s['rows'][positions[rid]]),sid,rid))
        if cur.rowcount!=1:raise ValueError('record unavailable')
    import relation_lifecycle as rel_life
    fids=list({x[1] for x in touched})
    if fids and rel_life.installed(db) and db.execute("SELECT 1 FROM wb_field WHERE sheet=%s AND field=ANY(%s) AND type='relation' LIMIT 1",(sid,fids)).fetchone():rel_life.refresh(db)
    changed_rev=store.bump(db)
    import ntf_engine
    ntf_engine.entity_changed(db,'sheet',sid,changed_rev)
    return dict(ok=True,rev=changed_rev)

def compact_workspace(db,u,projects,versions=None):
    allowed={str(x['id']) for x in projects}|{''}
    obj={'tasks':[],'docs':[],'sheets':[]}
    for r in db.execute("""SELECT e.kind,e.id,v.version,CASE WHEN e.kind='sheets' THEN payload-'rows'-'rowIds'||jsonb_build_object('rows','[]'::jsonb,'rowIds','[]'::jsonb) ELSE payload END AS payload
FROM entities e JOIN arc.objects v ON v.kind=e.kind AND v.scope='' AND v.id=e.id WHERE coalesce(payload->>'project','')=ANY(%s) ORDER BY e.kind,e.position""",(list(allowed),)):
        x=r['payload']
        if versions is not None and r['kind']=='tasks':versions[r['id']]=r['version']
        if r['kind']=='sheets':
            x['rowCount']=db.execute("""SELECT count(*) AS n FROM sheet_records q WHERE q.sheet=%s AND (%s OR NOT EXISTS(
SELECT 1 FROM wb_record m WHERE m.sheet=q.sheet AND m.row_key=q.row_key AND private AND created_by IS DISTINCT FROM %s AND NOT EXISTS(SELECT 1 FROM wb_record_access a WHERE a.sheet=m.sheet AND a.row_key=m.row_key AND a.uid=%s)))""",(r['id'],u['role'] in ('owner','admin'),u['id'],u['id'])).fetchone()['n']
        obj[r['kind']].append(x)
    return obj

def scope(db,u,sid):
    ident(sid)
    if u['role']=='guest': raise PermissionError()
    e=db.execute("SELECT id,title,payload->>'project' AS project FROM entities WHERE kind='sheets' AND id=%s",(sid,)).fetchone()
    if not e or str(e['project'] or '') not in ({str(x['id']) for x in sync.project_list(db,u)}|{''}):raise PermissionError()
    if ue.engaged(db,u) and not ue.sheet(db,u,sid):raise PermissionError()
    return e

def row_allowed(db,u,sid,rid):
    if u['role'] in ('owner','admin'):native=True
    else:native=not bool(db.execute("SELECT 1 FROM wb_record r WHERE sheet=%s AND row_key=%s AND private AND created_by IS DISTINCT FROM %s AND NOT EXISTS(SELECT 1 FROM wb_record_access a WHERE a.sheet=r.sheet AND a.row_key=r.row_key AND a.uid=%s)",(sid,rid,u['id'],u['id'])).fetchone())
    return native and (not ue.engaged(db,u) or ue.record(db,u,sid,rid))
def filter_visible_records(db,u,obj):
    if u['role'] in ('owner','admin'):return obj
    for s in obj['sheets']:
        hidden={r['row_key'] for r in db.execute("SELECT row_key FROM wb_record r WHERE sheet=%s AND private AND created_by IS DISTINCT FROM %s AND NOT EXISTS(SELECT 1 FROM wb_record_access a WHERE a.sheet=r.sheet AND a.row_key=r.row_key AND a.uid=%s)",(s['id'],u['id'],u['id']))}
        pairs=[(k,v) for k,v in zip(s.get('rowIds',[]),s['rows']) if k not in hidden]
        s['rowIds']=[k for k,v in pairs];s['rows']=[v for k,v in pairs]
    return obj
def defs(db,sid):
    return [dict(id=r['id'],label=r['label'],ordinal=r['ordinal'],type=r['type'],settings=r['settings']) for r in db.execute("""
SELECT s.field_key AS id,s.label,s.ordinal,coalesce(w.type,s.field_type,'text') AS type,coalesce(w.settings,'{}'::jsonb) AS settings
FROM sheet_fields s LEFT JOIN wb_field w ON w.sheet=s.sheet AND w.field=s.field_key WHERE s.sheet=%s ORDER BY s.ordinal""",(sid,))]
def jsontext(v):
    if v is None:return ''
    if isinstance(v,str):return v
    if isinstance(v,(list,dict,bool)):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
    return str(v)
def parse_raw(v,f):
    if v in ('',None):return None
    t=f['type']
    if t in ('relation','multiple_select','attachment','image','checkbox'):
        try:return json.loads(v)
        except (ValueError,TypeError):return v
    if t in ('number','currency','percentage','duration','auto_number'):
        try:return float(v)
        except (ValueError,TypeError):return v
    return v
def normalized(f,value,internal=False):
    # The browser/clipboard sends raw JSON for array-backed cells. Parse only
    # actual JSON lists; legacy comma-separated inputs retain their behavior.
    if f['type'] in ('relation','multiple_select','attachment','image') and isinstance(value,str) and value.lstrip().startswith('['):
        try:
            decoded=json.loads(value)
            if isinstance(decoded,list):value=decoded
        except (ValueError,TypeError,RecursionError):pass
    return jsontext(types.normalize(f['type'],value,f['settings'],internal=internal))
def new_id():return str(uuid.uuid4())
def fields_map(fields):return {f['id']:(i,f) for i,f in enumerate(fields)}
def view_list(db,u,sid):
    return [dict(id=r['id'],name=r['name'],kind=r['kind'],config=r['config'],shared=r['shared'],owner=r['owner']) for r in db.execute("SELECT * FROM wb_view WHERE sheet=%s AND (owner=%s OR shared) ORDER BY name,id",(sid,u['id']))]
def intended_fields(fields):
    return {f['id'] for f in fields}
def get_params(path):
    p=parse_qs(urlsplit(path).query)
    return {k:v[0] for k,v in p.items()}
def parsed(p,k,default):
    return json.loads(p[k]) if p.get(k) else default
def lookup_target(db,u,f):
    s=f['settings']; target=s.get('target_sheet') or s.get('sheet')
    if not target:raise ValueError('target not selected')
    scope(db,u,target)
    return target
def relation_ids(value):
    if value in ('',None):return []
    if isinstance(value,str):
        try:value=json.loads(value)
        except (ValueError,TypeError):value=[value]
    if isinstance(value,str):value=[value]
    if not isinstance(value,list) or len(value)>100 or len(set(value))!=len(value):raise ValueError('invalid relationship')
    return [ident(x) for x in value]
def validate_reference(db,u,sid,f,raw):
    if not raw:return
    if f['type']=='user':
        try:uid=int(raw)
        except (ValueError,TypeError):raise ValueError('invalid user')
        e=scope(db,u,sid); pid=e['project']
        if not db.execute("SELECT 1 FROM users z WHERE z.id=%s AND z.active=1 AND z.role<>'guest' AND (%s='' OR z.role IN ('owner','admin') OR NOT EXISTS(SELECT 1 FROM projects p WHERE p.id::text=%s AND p.restricted) OR EXISTS(SELECT 1 FROM project_members p WHERE p.project::text=%s AND p.uid=z.id))",(uid,str(pid or ''),str(pid or ''),str(pid or ''))).fetchone():raise ValueError('user unavailable')
    if f['type'] in ('attachment','image'):
        for file in json.loads(raw):
            if not db.execute('SELECT 1 FROM wb_attachment WHERE sheet=%s AND id=%s',(sid,file['id'])).fetchone():raise ValueError('attachment unavailable')
def relation_check(db,u,sid,f,raw,rowid,rows,fields):
    ids=relation_ids(raw)
    if not ids:return
    target=lookup_target(db,u,f)
    if f['settings'].get('cardinality') in ('one_to_one','many_to_one','one') and len(ids)>1:raise ValueError('only one linked record permitted')
    if any(not row_allowed(db,u,target,k) for k in ids) or db.execute("SELECT count(*) AS n FROM sheet_records WHERE sheet=%s AND row_key=ANY(%s)",(target,ids)).fetchone()['n']!=len(ids):raise ValueError('linked record not available')
    if f['settings'].get('cardinality') in ('one_to_one','one_to_many'):
        idx=fields_map(fields)[f['id']][0]
        if any(rid!=rowid and set(ids)&set(relation_ids(r[idx])) for rid,r in rows):raise ValueError('linked record already used')

def related_data(db,u,sid,f,data,fields):
    """No target is accessed unless visible to this sender."""
    opts=f['settings']; relation=opts.get('relation') or opts.get('relation_field')
    src=next((x for x in fields if x['id']==relation and x['type']=='relation'),None)
    if src is None:return None
    try: target=lookup_target(db,u,src)
    except (PermissionError,ValueError):return None
    ids=relation_ids(data.get(src['id']))
    ids=[x for x in ids if row_allowed(db,u,target,x)]
    if not ids:return [] if f['type']=='lookup' else 0
    tf=defs(db,target); source=opts.get('target_field') or opts.get('field')
    fi=next((i for i,x in enumerate(tf) if x['id']==source),None)
    rows=list(db.execute("SELECT row_key,cells FROM sheet_records WHERE sheet=%s AND row_key=ANY(%s) ORDER BY ordinal",(target,ids)))
    if f['type']=='lookup':
        return [r['cells'][fi] for r in rows] if fi is not None else []
    # Optional rollup condition uses field id and a comparison, never a SQL fragment.
    rule=opts.get('filter')
    if rule is not None:
        # Invalid or stale filters never silently expand the result set.
        try:op,value=rollup_filter(rule,tf)
        except ValueError:return None
        ri=next(i for i,x in enumerate(tf) if x['id']==rule['field'])
        rows=[r for r in rows if (str(r['cells'][ri])==value if op=='eq' else str(r['cells'][ri])!=value if op=='ne' else value in str(r['cells'][ri]))]
    agg=str(opts.get('aggregate') or opts.get('function') or 'COUNT').upper()
    if agg=='COUNT':return len(rows)
    if fi is None:return None
    vals=[]
    for r in rows:
        try:vals.append(float(r['cells'][fi]))
        except (ValueError,TypeError):pass
    if not vals:return None
    return {'SUM':lambda:sum(vals),'AVG':lambda:sum(vals)/len(vals),'MIN':lambda:min(vals),'MAX':lambda:max(vals)}.get(agg,lambda:None)()
def decorate(db,u,sid,fields,rows):
    if not any(f['type'] in types.READONLY or f['type']=='relation' for f in fields):return rows
    meta={r['row_key']:r for r in db.execute("SELECT * FROM wb_record WHERE sheet=%s AND row_key=ANY(%s)",(sid,[r['id'] for r in rows]))} if rows else {}
    formulas={f['id']:f['settings'].get('formula') or f['settings'].get('expression','') for f in fields if f['type']=='formula'}
    for r in rows:
        data={f['id']:parse_raw(v,f) for f,v in zip(fields,r['values'])}
        m=meta.get(r['id'],{}); errors={}
        for i,f in enumerate(fields):
            t=f['type']; v=None
            if t in ('lookup','rollup'):v=related_data(db,u,sid,f,data,fields)
            elif t=='auto_number':v=m.get('auto_id')
            elif t in ('created_by','created_at','updated_by','updated_at'):
                v=m.get(t)
                if hasattr(v,'isoformat'):v=v.isoformat()
            elif t=='relation':
                # Raw values are just IDs; supply visible target labels as separate display detail.
                try:
                    target=lookup_target(db,u,f); ids=[x for x in relation_ids(r['values'][i]) if row_allowed(db,u,target,x)]; r['values'][i]=jsontext(ids);data[f['id']]=ids;labels={x['row_key']:x['cells'][0] if x['cells'] else x['row_key'] for x in db.execute("SELECT row_key,cells FROM sheet_records WHERE sheet=%s AND row_key=ANY(%s)",(target,ids))} if ids else {}
                    r.setdefault('display',{})[f['id']]='، '.join(str(labels.get(k,'…')) for k in ids)
                except (PermissionError,ValueError):
                    r['values'][i]='';data[f['id']]=None
                continue
            else:continue
            data[f['id']]=v;r['values'][i]=jsontext(v)
        if formulas:
            ans=formula.calculate_row(formulas,data)
            for i,f in enumerate(fields):
                if f['id'] in ans:
                    val=ans[f['id']];r['values'][i]=jsontext(val['value']) if not val['error'] else str(val['error']);errors[f['id']]=val['error']
        if errors:r['errors']=errors
    return rows
DIRECTION_TYPES={'text','long_text'}
def attach_directions(db,u,sid,out):
    # Only cells already projected by the existing ACL-aware read are returned.
    rows=[str(r['id']) for r in (out.get('rows') or ([out['row']] if out.get('row') else [])) if r.get('id')]
    fields=[str(f['id']) for f in out.get('fields',[]) if f['type'] in DIRECTION_TYPES]
    out['cell_directions']=[]
    if rows and fields:
        out['cell_directions']=[dict(r) for r in db.execute('SELECT row_key AS row,field,direction FROM wb_cell_direction WHERE sheet=%s AND row_key=ANY(%s) AND field=ANY(%s)',(sid,rows,fields))]
    return out

def set_cell_direction(db,u,sid,d,fmap):
    if set(d)!={'sheet','action','row','field','direction','expected'}:raise ValueError('invalid direction request')
    rid=ident(d['row']);fid=ident(d['field']);direction=d['direction'];expected=d['expected']
    if direction not in ('auto','rtl','ltr') or expected not in ('auto','rtl','ltr'):raise ValueError('invalid direction')
    f=fmap.get(fid)
    if not f or f[1]['type'] not in DIRECTION_TYPES or f[1]['settings'].get('readonly'):raise ValueError('direction is only available for editable text cells')
    if not row_allowed(db,u,sid,rid):raise PermissionError()
    if ue.engaged(db,u) and not (ue.sheet(db,u,sid,'edit') and ue.record(db,u,sid,rid,'edit') and ue.column(db,u,sid,fid,'edit')):raise PermissionError()
    # Stable row/column key. Lock canonical record; no raw value update or version bump.
    if not db.execute('SELECT 1 FROM sheet_records WHERE sheet=%s AND row_key=%s FOR UPDATE',(sid,rid)).fetchone():raise ValueError('record missing')
    prior=db.execute('SELECT direction FROM wb_cell_direction WHERE sheet=%s AND row_key=%s AND field=%s FOR UPDATE',(sid,rid,fid)).fetchone()
    old=prior['direction'] if prior else 'auto'
    if expected!=old:return {'error':'جهت سلول هم‌زمان تغییر کرده است؛ دوباره بارگذاری کنید.','conflict':True}
    if direction=='auto':db.execute('DELETE FROM wb_cell_direction WHERE sheet=%s AND row_key=%s AND field=%s',(sid,rid,fid))
    elif direction!=old:
        db.execute('INSERT INTO wb_cell_direction(sheet,row_key,field,direction,updated_by) VALUES(%s,%s,%s,%s,%s) ON CONFLICT(sheet,row_key,field) DO UPDATE SET direction=excluded.direction,updated_by=excluded.updated_by,updated_at=now()',(sid,rid,fid,direction,u['id']))
    return {'ok':True,'direction':direction}

def data_page(db,u,p):
    sid=ident(p['id']);scope(db,u,sid);fields=defs(db,sid)
    if ue.engaged(db,u):return attach_directions(db,u,sid,ue.data_page(db,u,sid,fields,p))
    views=view_list(db,u,sid)
    view=next((x for x in views if x['id']==p.get('view')),None);config=view['config'] if view else {}
    search=p.get('q',config.get('q',''));filters=parsed(p,'filters',config.get('filters'));sort=parsed(p,'sort',config.get('sort'));groups=parsed(p,'groups',config.get('groups'))
    virtual={f['id'] for f in fields if f['type'] in types.READONLY or f['type']=='relation'}
    used=set()
    def referenced(x):
        if isinstance(x,dict):
            if isinstance(x.get('field'),str):used.add(x['field'])
            for child in x.get('conditions',[]):referenced(child)
    referenced(filters)
    used.update(x.get('field') for x in (sort or []) if isinstance(x,dict))
    used.update(groups or [])
    resolved=bool(virtual and (search or groups or virtual&used))
    q_fields=fields
    if resolved:
        rows=list(db.execute("""SELECT row_key AS id,ordinal,cells AS values FROM sheet_records q WHERE sheet=%s AND (%s OR NOT EXISTS(
SELECT 1 FROM wb_record m WHERE m.sheet=q.sheet AND m.row_key=q.row_key AND private AND created_by IS DISTINCT FROM %s AND NOT EXISTS(SELECT 1 FROM wb_record_access a WHERE a.sheet=m.sheet AND a.row_key=m.row_key AND a.uid=%s))) ORDER BY ordinal LIMIT 10001""",(sid,u['role'] in ('owner','admin'),u['id'],u['id'])))
        if len(rows)>10000:raise ValueError('computed query limit')
        decorate(db,u,sid,fields,rows)
        db.execute('CREATE TEMP TABLE IF NOT EXISTS wb_resolved(sheet text,ordinal integer,cells jsonb,row_key text) ON COMMIT DROP')
        db.execute('TRUNCATE pg_temp.wb_resolved')
        with db.cursor().copy('COPY pg_temp.wb_resolved(sheet,ordinal,cells,row_key) FROM STDIN') as cp:
            for r in rows:cp.write_row((sid,r['ordinal'],Jsonb(r['values']),r['id']))
        q_fields=[dict(x) for x in fields]
        for i,f in enumerate(q_fields):
            if f['type'] in ('formula','rollup','auto_number'):
                vals=[r['values'][i] for r in rows if r['values'][i] not in ('',None)]
                if vals and all(re.fullmatch(r'[+-]?\d+(?:[.]\d+)?',str(x)) for x in vals):f['type']='number'
                elif vals and all(re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(x)) for x in vals):f['type']='date'
    out=query.query_rows(db,sid,q_fields,search=search,filters=filters,sort=sort,group=groups,limit=int(p.get('limit','100')),offset=int(p.get('offset','0')),viewer_id=u['id'],privileged=u['role'] in ('owner','admin'),resolved=resolved)
    decorate(db,u,sid,fields,out['rows'])
    return attach_directions(db,u,sid,dict(out,fields=fields,views=views,canWrite=u['role'] in WRITE,canDelete=u['role'] in DELETE))
def sheet_update(db,u,sid):
    scope(db,u,sid)
    from arc import store
    record=db.execute('SELECT rev FROM workspace WHERE id=1').fetchone()
    s=store.one(db,'sheets',sid)
    obj={'sheets':[s]}
    s.setdefault('rowIds',['r'+str(i) for i in range(len(s['rows']))])
    s.setdefault('colIds',['c'+str(i) for i in range(len(s['cols']))])
    s['formats']=(s.get('formats',[])+['text']*len(s['cols']))[:len(s['cols'])]
    return obj,s,record['rev']
def persist(db,obj,rev):
    from arc import store
    return {'ok':True,'rev':store.save_one(db,'sheets',obj['sheets'][0])}
def audit(db,sid,rid,fid,u,old,new,created=False):
    db.execute("""INSERT INTO wb_record(sheet,row_key,created_by,created_at,updated_by,updated_at)
VALUES(%s,%s,%s,CASE WHEN %s THEN now() END,%s,now())
ON CONFLICT(sheet,row_key) DO UPDATE SET updated_by=excluded.updated_by,updated_at=now()""",(sid,rid,u['id'] if created else None,created,u['id']))
    if old!=new:
        db.execute("INSERT INTO wb_history(sheet,row_key,field,actor,before_value,after_value) VALUES(%s,%s,%s,%s,%s,%s)",(sid,rid,fid,u['id'],old,new))
def check_unique(fields,s):
    for i,f in enumerate(fields):
        settings=f['settings']
        if settings.get('required') and f['type'] not in types.READONLY and any(r[i]=='' for r in s['rows']):raise ValueError('required field: '+f['label'])
        if settings.get('unique'):
            vals=[r[i] for r in s['rows'] if r[i]!='']
            if len(vals)!=len(set(vals)):raise ValueError('duplicate field: '+f['label'])
def rollup_filter(rule,fields):
    if not isinstance(rule,dict) or set(rule)!={'field','op','value'} or not isinstance(rule.get('field'),str) or rule['field'] not in intended_fields(fields):
        raise ValueError('rollup filter field unavailable')
    op,value=rule['op'],rule['value']
    if op not in ('eq','ne','contains') or not isinstance(value,str) or len(value)>1000 or '\x00' in value or any(0xD800<=ord(c)<=0xDFFF for c in value):
        raise ValueError('invalid rollup filter')
    return op,value

def field_setting(db,u,sid,fields,d):
    t=d['type']; raw=dict(d.get('settings') or {})
    if t=='formula' and 'expression' in raw and 'formula' not in raw:raw['formula']=raw.pop('expression')
    if t=='rollup' and 'aggregate' in raw:raw['aggregate']=str(raw['aggregate']).lower()
    settings=types.validate_settings(t,raw)
    if t=='relation':
        target=lookup_target(db,u,{'settings':settings});source=scope(db,u,sid);other=scope(db,u,target)
        if other['project'] and other['project']!=source['project'] and db.execute('SELECT 1 FROM projects WHERE id::text=%s AND restricted',(other['project'],)).fetchone():raise ValueError('private target must be in same project')
    if t in ('lookup','rollup'):
        rel=next((x for x in fields if x['id']==settings.get('relation_field') and x['type']=='relation'),None)
        if not rel:raise ValueError('relation field required')
        target=lookup_target(db,u,rel)
        target_fields=defs(db,target)
        if settings.get('target_field') and settings['target_field'] not in intended_fields(target_fields):raise ValueError('target field unavailable')
        if 'filter' in settings:
            if t!='rollup':raise ValueError('filter is available only for rollup')
            rollup_filter(settings['filter'],target_fields)
    if t=='formula':
        expr=settings.get('formula') or settings.get('expression','')
        fid=d.get('field')
        allowed=intended_fields(fields)|({fid} if fid else set())
        compiled=formula.compile_formula(expr,allowed)
        # Reject cycles across the complete graph, and preserve stable IDs on rename.
        graph={f['id']:formula.compile_formula(f['settings'].get('formula') or f['settings'].get('expression',''),allowed).dependencies for f in fields if f['type']=='formula' and f['id']!=fid}
        if fid:graph[fid]=compiled.dependencies
        def visit(k,path):
            if k in path:raise ValueError('cyclic formula')
            for n in graph.get(k,()):
                if n in graph:visit(n,path|{k})
        for k in graph:visit(k,set())
    return settings
def gantt_field_referenced(db,sid,fid):
    return bool(db.execute("SELECT 1 FROM wb_view WHERE sheet=%s AND kind='gantt' AND (config->>'ganttStart'=%s OR config->>'ganttEnd'=%s) LIMIT 1",(sid,fid,fid)).fetchone())
def configs_refs(db,sid,fid):
    out=[]
    for r in db.execute("SELECT sheet,field,type,settings FROM wb_field"):
        s=r['settings'];t=r['type']
        if (r['sheet']==sid and t=='formula' and fid in str(s.get('formula') or s.get('expression',''))) or (r['sheet']==sid and (s.get('relation')==fid or s.get('relation_field')==fid)) or (s.get('target_sheet')==sid and s.get('target_field')==fid):
            if r['field']!=fid or r['sheet']!=sid:out.append(r['field'])
    return out
def row_references(db,sid,rid):
    for f in db.execute("SELECT sheet,field,settings FROM wb_field WHERE type='relation'"):
        if (f['settings'].get('target_sheet') or f['settings'].get('sheet'))!=sid:continue
        ordinal=db.execute("SELECT ordinal FROM sheet_fields WHERE sheet=%s AND field_key=%s",(f['sheet'],f['field'])).fetchone()
        if ordinal:
            for r in db.execute("SELECT cells->>%s AS value FROM sheet_records WHERE sheet=%s",(ordinal['ordinal']-1,f['sheet'])):
                if rid in relation_ids(r['value']):return True
    return False
def record_details(db,u,sid,rid):
    scope(db,u,sid);ident(rid);fields=defs(db,sid)
    if ue.engaged(db,u):return attach_directions(db,u,sid,ue.record_details(db,u,sid,rid,fields))
    if not row_allowed(db,u,sid,rid):raise PermissionError()
    row=db.execute("SELECT row_key AS id,ordinal,cells AS values FROM sheet_records WHERE sheet=%s AND row_key=%s",(sid,rid)).fetchone()
    if not row:raise ValueError('record missing')
    decorate(db,u,sid,fields,[row])
    # Hide history of a relation that is no longer visible.
    safe=[f['id'] for f in fields if f['type']!='relation']
    history=[dict(r) for r in db.execute("SELECT h.field,h.actor,h.changed::text,h.before_value,h.after_value FROM wb_history h WHERE sheet=%s AND row_key=%s AND (field=ANY(%s) OR field IS NULL) ORDER BY id DESC LIMIT 100",(sid,rid,safe))]
    comments=[dict(r) for r in db.execute("SELECT c.id,c.actor,u.name,c.created::text,c.body FROM wb_comment c LEFT JOIN users u ON u.id=c.actor WHERE sheet=%s AND row_key=%s ORDER BY id DESC LIMIT 100",(sid,rid))]
    related=[]
    for f in db.execute("SELECT sheet,field,settings FROM wb_field WHERE type='relation'"):
        if (f['settings'].get('target_sheet') or f['settings'].get('sheet'))!=sid:continue
        try:e=scope(db,u,f['sheet'])
        except PermissionError:continue
        ordinal=db.execute("SELECT ordinal FROM sheet_fields WHERE sheet=%s AND field_key=%s",(f['sheet'],f['field'])).fetchone()
        if ordinal:
            for r in db.execute("SELECT row_key,cells FROM sheet_records WHERE sheet=%s",(f['sheet'],)):
                if row_allowed(db,u,f['sheet'],r['row_key']) and rid in relation_ids(r['cells'][ordinal['ordinal']-1]):related.append({'sheet':f['sheet'],'title':e['title'],'row':r['row_key'],'label':r['cells'][0] if r['cells'] else ''})
                if len(related)>=100:break
    acl=db.execute('SELECT private,created_by FROM wb_record WHERE sheet=%s AND row_key=%s',(sid,rid)).fetchone() or {'private':False,'created_by':None}
    acl['members']=[r['uid'] for r in db.execute('SELECT uid FROM wb_record_access WHERE sheet=%s AND row_key=%s',(sid,rid))] if u['role'] in ('owner','admin') or acl['created_by']==u['id'] else []
    return attach_directions(db,u,sid,dict(row=row,fields=fields,values=row['values'],history=history,comments=comments,related=related,acl=acl))
def field_preview(db,u,sid,fields,s,d):
    t=d['type'];settings=field_setting(db,u,sid,fields,d); fid=d.get('field')
    if not fid:return {'converted':[],'errors':[]}
    i,old=fields_map(fields)[fid]
    if t==old['type'] and settings==old['settings']:return {'converted':[],'errors':[]}
    if t in types.READONLY and old['type'] not in types.READONLY and any(r[i] for r in s['rows']):
        return {'errors':[{'row':j+1,'message':'تبدیل به فیلد محاسباتی داده را حذف می‌کند.'} for j,r in enumerate(s['rows']) if r[i]][:100]}
    return types.conversion_preview(t,[parse_raw(r[i],old) if old['type'] in ('multiple_select','relation','image','attachment','checkbox') else r[i] for r in s['rows']],settings)
def form_rules(fields,config,values=None):
    rules=config.get('formRules',[])
    if not isinstance(rules,list) or len(rules)>100:raise ValueError('form rule limit')
    fm=fields_map(fields);graph={}
    for r in rules:
        if not isinstance(r,dict) or r.get('target') not in fm or r.get('field') not in fm or r['target']==r['field'] or r.get('op') not in ('eq','ne','contains','empty','not_empty') or fm[r['target']][1]['settings'].get('required'):raise ValueError('invalid form rule')
        graph.setdefault(r['target'],[]).append(r)
    done=set()
    def visit(fid,path):
        if fid in path:raise ValueError('cyclic form rule')
        if fid in done:return
        for r in graph.get(fid,[]):visit(r['field'],path|{fid})
        done.add(fid)
    for k in graph:visit(k,set())
    if values is None:return
    cache={}
    def visible(fid):
        if fid in cache:return cache[fid]
        result=True
        for r in graph.get(fid,[]):
            x=jsontext(values.get(r['field'])) if visible(r['field']) else '';y=str(r.get('value',''));op=r['op']
            result=result and (x==y if op=='eq' else x!=y if op=='ne' else y in x if op=='contains' else not x if op=='empty' else bool(x))
        cache[fid]=result;return result
    for k in values:
        if k not in fm or not visible(k) or k in (config.get('hidden') or []):raise ValueError('field not visible in submitted form')
def validate_view_config(fields,kind,config,previous=None):
    # Old saved views remain readable. Preserve unchanged legacy settings; only
    # newly introduced/edited advanced references must validate.
    previous=previous or {}
    fm={f['id']:f for f in fields}
    if kind=='gantt':
        start,end=config.get('ganttStart'),config.get('ganttEnd')
        if not isinstance(start,str) or not isinstance(end,str) or not start or not end or start==end:
            raise ValueError('دو ستون متفاوت تاریخ شروع و پایان لازم است.')
        if any(key not in fm or fm[key]['type'] not in ('date','datetime') for key in (start,end)):
            raise ValueError('شروع و پایان باید از ستون‌های تاریخ یا تاریخ و ساعت انتخاب شوند.')
    def changed(key):
        return key in config and config[key]!=previous.get(key)
    for key in ('groupField','cardTitle','cardImage'):
        if not changed(key):continue
        value=config[key]
        if not isinstance(value,str) or (value and value not in fm):raise ValueError('invalid view field')
        if value and key=='cardImage' and fm[value]['type']!='image':raise ValueError('invalid card image')
        if value and key=='groupField' and kind=='calendar' and fm[value]['type'] not in ('date','datetime'):raise ValueError('invalid calendar date field')
    if changed('cardFields'):
        values=config['cardFields']
        if not isinstance(values,list) or len(values)>100 or any(not isinstance(k,str) or k not in fm for k in values) or len(set(values))!=len(values):raise ValueError('invalid card fields')
    if changed('colors'):
        rules=config['colors']
        if not isinstance(rules,list) or len(rules)>50:raise ValueError('invalid color rules')
        for rule in rules:
            if not isinstance(rule,dict) or rule.get('field') not in fm or rule.get('target','') not in ({''}|set(fm)) or rule.get('op') not in ('eq','ne','contains','empty','not_empty','gt','gte','lt','lte') or rule.get('color') not in ('accent','red','green','amber') or not isinstance(rule.get('value',''),str) or len(rule.get('value',''))>1000:raise ValueError('invalid color rule')

def action(db,u,d):
    sid=ident(d['sheet']);scope(db,u,sid);a=d['action']
    if u['role'] not in WRITE:raise PermissionError()
    fields=defs(db,sid);fmap=fields_map(fields)
    if a=='cell_direction':return set_cell_direction(db,u,sid,d,fmap)
    if a=='cell':
        from arc import store,cells
        try:return cells.edit(db,u,d)
        except store.Conflict as ex:return dict(ex.details,error='سلول هم‌زمان تغییر کرده؛ دوباره بارگذاری کنید.',conflict=True)
    if a=='upload':
        blob=base64.b64decode(d['data'],validate=True);name=d['name'].strip();mime=d.get('mime','application/octet-stream')
        if not blob or len(blob)>10*1024*1024 or not name or len(name)>240:raise ValueError('file size or name')
        signatures={'image/png':blob.startswith(b'\x89PNG\r\n\x1a\n'),'image/jpeg':blob.startswith(b'\xff\xd8\xff'),'image/webp':blob.startswith(b'RIFF') and blob[8:12]==b'WEBP','image/gif':blob[:6] in (b'GIF87a',b'GIF89a')}
        if mime.startswith('image/') and not signatures.get(mime):raise ValueError('invalid image')
        if mime not in (*signatures,'application/pdf','text/plain','text/csv','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'):mime='application/octet-stream'
        if db.execute('SELECT coalesce(sum(octet_length(body)),0) AS n FROM wb_attachment WHERE owner=%s',(u['id'],)).fetchone()['n']+len(blob)>100*1024*1024:raise ValueError('attachment quota')
        fid=new_id();db.execute('INSERT INTO wb_attachment(id,sheet,owner,name,mime,body) VALUES(%s,%s,%s,%s,%s,%s)',(fid,sid,u['id'],name,mime,blob))
        return {'ok':True,'file':{'id':fid,'name':name,'mime':mime}}
    if a=='row_privacy':
        rid=ident(d['row']);m=db.execute('SELECT created_by FROM wb_record WHERE sheet=%s AND row_key=%s',(sid,rid)).fetchone()
        if not m or (u['role'] not in ('owner','admin') and m['created_by']!=u['id']):raise PermissionError()
        members=d.get('members',[])
        if not isinstance(members,list) or len(members)>100 or any(type(x)!=int for x in members):raise ValueError('invalid members')
        for uid in members:validate_reference(db,u,sid,{'type':'user'},str(uid))
        db.execute('UPDATE wb_record SET private=%s,created_by=coalesce(created_by,%s) WHERE sheet=%s AND row_key=%s',(bool(d['private']),u['id'],sid,rid))
        db.execute('DELETE FROM wb_record_access WHERE sheet=%s AND row_key=%s',(sid,rid))
        for uid in set(members):db.execute('INSERT INTO wb_record_access VALUES(%s,%s,%s)',(sid,rid,uid))
        return {'ok':True}
    if a=='comment':
        rid=ident(d['row']);body=d['text'].strip()
        if not row_allowed(db,u,sid,rid):raise PermissionError()
        if not body or len(body)>3000:raise ValueError('comment length')
        if not db.execute("SELECT 1 FROM sheet_records WHERE sheet=%s AND row_key=%s",(sid,rid)).fetchone():raise ValueError('record missing')
        db.execute("INSERT INTO wb_comment(sheet,row_key,actor,body) VALUES(%s,%s,%s,%s)",(sid,rid,u['id'],body))
        return {'ok':True}
    if a=='view_save':
        name=d['name'].strip();kind=d.get('kind','grid');config=d.get('config') or {}; vid=d.get('view') or new_id()
        if not name or len(name)>120 or kind not in ('grid','form','kanban','calendar','gallery','gantt') or not isinstance(config,dict) or len(json.dumps(config))>24000:raise ValueError('invalid view')
        if d.get('shared') and u['role'] not in DELETE:raise PermissionError()
        old_view=db.execute('SELECT kind,config FROM wb_view WHERE id=%s AND sheet=%s AND owner=%s',(vid,sid,u['id'])).fetchone() if d.get('view') else None
        if d.get('view') and not old_view:raise PermissionError()
        previous=old_view['config'] if old_view and old_view['kind']==kind else {}
        validate_view_config(fields,kind,config,previous)
        if kind=='form':form_rules(fields,config)
        if d.get('view'):
            if not db.execute("UPDATE wb_view SET name=%s,kind=%s,shared=%s,config=%s WHERE id=%s AND sheet=%s AND owner=%s RETURNING id",(name,kind,bool(d.get('shared')),Jsonb(config),vid,sid,u['id'])).fetchone():raise PermissionError()
        else:db.execute("INSERT INTO wb_view(id,sheet,owner,name,kind,shared,config) VALUES(%s,%s,%s,%s,%s,%s,%s)",(vid,sid,u['id'],name,kind,bool(d.get('shared')),Jsonb(config)))
        return {'ok':True,'id':vid}
    if a=='view_delete':
        if not db.execute("DELETE FROM wb_view WHERE sheet=%s AND id=%s AND owner=%s RETURNING id",(sid,ident(d['view']),u['id'])).fetchone():raise PermissionError()
        return {'ok':True}
    obj,s,rev=sheet_update(db,u,sid); rowmap={rid:i for i,rid in enumerate(s['rowIds'])}
    if a.startswith('field_') and any(not row_allowed(db,u,sid,rid) for rid in s['rowIds']):raise PermissionError()
    if a=='field_preview':return field_preview(db,u,sid,fields,s,d)
    if a in ('cell','batch','addrow','import_preview','import_apply'):
        if a.startswith('import_'):
            raw=base64.b64decode(d['data'],validate=True)
            table=tableio.read_table(raw,d['kind'])
            if not d.get('mapping'):return {'headers':table['headers'],'rows':table['rows'][:10],'count':len(table['rows']),'issues':table['issues']}
            def validate(fid,v):
                _,f=fmap[fid]
                if f['type'] in types.READONLY:raise ValueError('readonly')
                normalized(f,v)
                return v
            preview=tableio.preview_import(table,d['mapping'],validate=validate,existing=[{f['id']:r[i] for i,f in enumerate(fields)} for r in s['rows']],duplicate_keys=d.get('duplicate_keys'),duplicate_policy=d.get('duplicate_policy','error'),ignore_unmapped=d.get('ignore_unmapped',False))
            if a=='import_preview':return dict(preview,rows=preview['rows'][:20],count=len(preview['rows']))
            if preview.get('errors'):return dict(preview,error='خطای ورود داده؛ هیچ داده‌ای ثبت نشد.')
            changes=[];append=preview['rows']
        elif a=='cell':changes=[d];append=[]
        elif a=='addrow':
            changes=[];append=[d.get('values',{})]
            if d.get('view'):
                v=next((x for x in view_list(db,u,sid) if x['id']==d['view'] and x['kind']=='form'),None)
                if not v:raise PermissionError()
                form_rules(fields,v['config'],append[0])
        else:changes=d.get('changes',[]);append=d.get('append',[])
        if not isinstance(changes,list) or not isinstance(append,list) or len(changes)>5000 or len(append)>10000:raise ValueError('batch size')
        touched=[];seen=set()
        for change in changes:
            rid=ident(change['row']);fid=ident(change['field']);i,f=fmap[fid];j=rowmap[rid]
            if not row_allowed(db,u,sid,rid):raise PermissionError()
            if (rid,fid) in seen:raise ValueError('duplicate cell')
            seen.add((rid,fid))
            if f['type'] in types.READONLY:raise ValueError('read only field')
            old=s['rows'][j][i]
            if 'expected' not in change or str(change['expected'])!=old: return {'error':'سلول هم‌زمان تغییر کرده؛ دوباره بارگذاری کنید.','conflict':True}
            value=normalized(f,change['value'])
            s['rows'][j][i]=value;touched.append((rid,fid,old,value,f))
        newrows=[]
        for vals in append:
            if not isinstance(vals,dict) or set(vals)-set(fmap):raise ValueError('unknown field')
            rid=new_id();row=[]
            for f in fields:
                v=vals.get(f['id'],f['settings'].get('default',''))
                if f['type'] in types.READONLY and f['id'] in vals:raise ValueError('read only field')
                value='' if f['type'] in types.READONLY else normalized(f,v)
                row.append(value)
                if value:touched.append((rid,f['id'],'',value,f))
            s['rowIds'].append(rid);s['rows'].append(row);newrows.append(rid)
        check_unique(fields,s)
        rows=list(zip(s['rowIds'],s['rows']))
        for rid,fid,old,value,f in touched:
            validate_reference(db,u,sid,f,value)
            if f['type']=='relation':relation_check(db,u,sid,f,value,rid,rows,fields)
        for rid in newrows:audit(db,sid,rid,None,u,'','',True)
        for rid,fid,old,value,f in touched:audit(db,sid,rid,fid,u,old,value)
        # Return only canonical values that changed representation, so undo
        # can compare the exact persisted raw string even if a filter hides it.
        canonical={(rid,fid):value for rid,fid,old,value,f in touched}
        normalization=[dict(row=x['row'],field=x['field'],value=canonical[x['row'],x['field']]) for x in changes if canonical[x['row'],x['field']]!=x['value']]
        return dict(persist_cells(db,obj,s,rev,touched) if touched and not newrows else persist(db,obj,rev),rows=newrows,normalization=normalization)
    if a=='row_move':
        rid=ident(d['row']);i=rowmap[rid]
        if any(not row_allowed(db,u,sid,k) for k in s['rowIds']):raise PermissionError()
        direction=int(d.get('direction',0))
        if direction not in (-1,1):raise ValueError('invalid move')
        dest=max(0,min(len(s['rowIds'])-1,i+direction))
        for arr in (s['rowIds'],s['rows']):arr.insert(dest,arr.pop(i))
        return persist(db,obj,rev)
    if a=='deleterow':
        if u['role'] not in DELETE:raise PermissionError()
        rid=ident(d['row']);i=rowmap[rid]
        if not row_allowed(db,u,sid,rid):raise PermissionError()
        if row_references(db,sid,rid):return {'error':'این رکورد در کاربرگ دیگری استفاده شده است.'}
        import relation_lifecycle as rel_life
        rel_life.before_removed(db,'record',sid,[rid],u)
        s['rowIds'].pop(i);s['rows'].pop(i)
        audit(db,sid,rid,None,u,'record','deleted')
        return persist(db,obj,rev)
    if a=='field_save':
        fid=d.get('field');label=d['label'].strip();t=d['type']
        if not label or len(label)>120:raise ValueError('field name')
        settings=field_setting(db,u,sid,fields,d)
        if fid:
            i,old=fmap[fid]
            if d.get('expectedType') and d['expectedType']!=old['type']:return {'error':'نوع ستون تغییر کرده؛ دوباره بررسی کنید.'}
            if t not in ('date','datetime') and gantt_field_referenced(db,sid,fid):return {'error':'ابتدا ستون تاریخ نمای گانت را تغییر دهید.'}
            if t!=old['type'] or settings!=old['settings']:
                preview=field_preview(db,u,sid,fields,s,d)
                if preview.get('errors'):return dict(preview,error='داده ناسازگار وجود دارد؛ تغییری ثبت نشد.')
                if t!=old['type']:
                    if configs_refs(db,sid,fid):return {'error':'ابتدا وابستگی‌های فیلد را بررسی کنید.'}
                    if t not in types.READONLY:
                        db.execute('INSERT INTO wb_conversion(sheet,field,actor,old_type,old_settings,before_values,after_values) VALUES(%s,%s,%s,%s,%s,%s,%s)',(sid,fid,u['id'],old['type'],Jsonb(old['settings']),Jsonb(dict(zip(s['rowIds'],[r[i] for r in s['rows']]))),Jsonb(dict(zip(s['rowIds'],[jsontext(x) for x in preview['converted']])))))
                        for j,r in enumerate(s['rows']):
                            nv=jsontext(preview['converted'][j]); audit(db,sid,s['rowIds'][j],fid,u,r[i],nv);r[i]=nv
            s['cols'][i]=label;s['formats'][i]='text'
            fields[i]=dict(id=fid,label=label,type=t,settings=settings,ordinal=i+1)
        else:
            fid=new_id();i=max(0,min(len(fields),int(d.get('position',len(fields)))))
            if len(fields)>=200:raise ValueError('field limit')
            f=dict(id=fid,label=label,type=t,settings=settings,ordinal=i+1)
            copy_from=d.get('copy_from');copy_vals=None
            if copy_from:
                j,src=fmap[ident(copy_from)]
                if src['type']!=t:raise ValueError('copy type mismatch')
                copy_vals=[r[j] for r in s['rows']]
            fields.insert(i,f);s['colIds'].insert(i,fid);s['cols'].insert(i,label);s['formats'].insert(i,'text')
            for j,r in enumerate(s['rows']):r.insert(i,'' if t in types.READONLY else copy_vals[j] if copy_vals is not None else normalized(f,settings.get('default','')))
        check_unique(fields,s)
        for rid,row in zip(s['rowIds'],s['rows']):
            if row[i]:
                validate_reference(db,u,sid,fields[i],row[i])
                if t=='relation':relation_check(db,u,sid,fields[i],row[i],rid,zip(s['rowIds'],s['rows']),fields)
        db.execute("INSERT INTO wb_field(sheet,field,type,settings) VALUES(%s,%s,%s,%s) ON CONFLICT(sheet,field) DO UPDATE SET type=excluded.type,settings=excluded.settings",(sid,fid,t,Jsonb(settings)))
        if d.get('field') and 'position' in d:
            pos=max(0,min(len(fields)-1,int(d['position'])))
            for arr in [s['colIds'],s['cols'],s['formats']]+s['rows']:arr.insert(pos,arr.pop(i))
        return dict(persist(db,obj,rev),id=fid)
    if a=='field_revert':
        fid=ident(d['field']);i,f=fmap[fid]
        cv=db.execute('SELECT * FROM wb_conversion WHERE sheet=%s AND field=%s ORDER BY id DESC LIMIT 1',(sid,fid)).fetchone()
        if not cv or dict(zip(s['rowIds'],[r[i] for r in s['rows']]))!=cv['after_values']:return {'error':'پس از تبدیل، مقادیر تغییر کرده‌اند؛ بازگشت خودکار ممکن نیست.'}
        if configs_refs(db,sid,fid):return {'error':'ابتدا وابستگی‌های فیلد را بررسی کنید.'}
        for rid,r in zip(s['rowIds'],s['rows']):audit(db,sid,rid,fid,u,r[i],cv['before_values'][rid]);r[i]=cv['before_values'][rid]
        db.execute('UPDATE wb_field SET type=%s,settings=%s WHERE sheet=%s AND field=%s',(cv['old_type'],Jsonb(cv['old_settings']),sid,fid))
        db.execute('DELETE FROM wb_conversion WHERE id=%s',(cv['id'],))
        return persist(db,obj,rev)
    if a=='field_delete':
        if u['role'] not in DELETE:raise PermissionError()
        fid=ident(d['field']);i,f=fmap[fid]
        if gantt_field_referenced(db,sid,fid):return {'error':'ابتدا ستون تاریخ نمای گانت را تغییر دهید.'}
        if len(fields)<2 or configs_refs(db,sid,fid):return {'error':'ستون آخر یا ستون دارای وابستگی قابل حذف نیست.'}
        s['colIds'].pop(i);s['cols'].pop(i);s['formats'].pop(i)
        for r in s['rows']:r.pop(i)
        db.execute("DELETE FROM wb_field WHERE sheet=%s AND field=%s",(sid,fid))
        return persist(db,obj,rev)
    if a=='field_move':
        fid=ident(d['field']);i,_=fmap[fid];p=max(0,min(len(fields)-1,int(d['position'])))
        for arr in [s['colIds'],s['cols'],s['formats']]+s['rows']:arr.insert(p,arr.pop(i))
        return persist(db,obj,rev)
    raise ValueError('unknown workbook action')

def export_data(db,u,p):
    sid=ident(p['id']);scope(db,u,sid)
    if ue.engaged(db,u):
        data=lambda args:ue.data_page(db,u,sid,defs(db,sid),args,'export')
    else:data=lambda args:data_page(db,u,args)
    first=data(dict(p,offset='0',limit='200'))
    fields=first['fields'];views=first['views'];view=next((v for v in views if v['id']==p.get('view')),None)
    config=(view or {}).get('config',{})
    fm=fields_map(fields)
    requested=parsed(p,'fields',None)
    if requested is not None:
        if not isinstance(requested,list) or not requested or any(not isinstance(k,str) or k not in fm for k in requested) or len(set(requested))!=len(requested):raise ValueError('invalid export fields')
        order=requested
        hidden=set()
    else:
        order=config.get('order') or config.get('columns') or [f['id'] for f in fields]
        order=[k for k in order if k in fm]+[f['id'] for f in fields if f['id'] not in order]
        hidden=set(config.get('hidden') or [])
    indices=[fm[k][0] for k in order if k in fm and k not in hidden]
    if first['total']>10000:raise ValueError('export limit')
    rows=first['rows']
    for off in range(200,first['total'],200):rows.extend(data(dict(p,offset=str(off),limit='200'))['rows'])
    return tableio.export_table([fields[i]['label'] for i in indices],[[r['values'][i] for i in indices] for r in rows],p.get('kind','csv'))
def compact(obj):
    for s in obj['sheets']:
        s['rowCount']=len(s.get('rows',[]));s['rows']=[];s['rowIds']=[]
    return obj
def hydrate(current,changes):
    """Compact clients may change only sheet metadata through legacy /state."""
    old={x['id']:x for x in current['sheets']}
    def restore(s):
        s.pop('rowCount',None)
        prior=old.get(s['id'])
        if prior:
            for field in ('rows','rowIds','cols','colIds','formats'):
                if field in prior:s[field]=prior[field]
        return s
    if 'changes' in changes:
        for item in changes['changes']:
            if item.get('kind')=='sheets':
                if 'cells' in item:raise ValueError('use workbook API')
                restore(item['value'])
    else:
        changes['sheets']=[restore(x) for x in changes['sheets']]
    return changes
def legacy_record_meta(db,u,old,new):
    prior={x['id']:set(x.get('rowIds',['r'+str(i) for i in range(len(x['rows']))])) for x in old['sheets']}
    for x in new['sheets']:
        for rid in set(x.get('rowIds',['r'+str(i) for i in range(len(x['rows']))]))-prior.get(x['id'],set()):
            db.execute('INSERT INTO wb_record(sheet,row_key,created_by,created_at,updated_by,updated_at) VALUES(%s,%s,%s,now(),%s,now()) ON CONFLICT DO NOTHING',(x['id'],rid,u['id'],u['id']))
def guard_legacy(db,u,old,new):
    prior={x['id']:x for x in old['sheets']}
    newer={x['id']:x for x in new['sheets']}
    for sid,before in prior.items():
        after=newer.get(sid)
        if after is None:
            if any(not row_allowed(db,u,sid,k) for k in before.get('rowIds',[])):raise ValueError('private record access')
            if db.execute("SELECT 1 FROM wb_field WHERE type='relation' AND settings->>'target_sheet'=%s AND sheet<>%s",(sid,sid)).fetchone():raise ValueError('workbook linked')
            db.execute("INSERT INTO wb_sheet_tombstone(sheet) VALUES(%s) ON CONFLICT DO NOTHING",(sid,))
        elif after.get('project','')!=before.get('project',''):
            if db.execute("SELECT 1 FROM wb_field WHERE type='relation' AND (sheet=%s OR settings->>'target_sheet'=%s)",(sid,sid)).fetchone():raise ValueError('workbook linked')
    for s in new['sheets']:
        before=prior.get(s['id'])
        if before is None and db.execute('SELECT 1 FROM wb_sheet_tombstone WHERE sheet=%s',(s['id'],)).fetchone():raise ValueError('record identifier reserved')
        if before and any(s.get(k)!=before.get(k) for k in ('rows','rowIds','cols','colIds','formats')):
            if db.execute("SELECT 1 FROM wb_field WHERE sheet=%s UNION ALL SELECT 1 FROM wb_record WHERE sheet=%s AND private LIMIT 1",(s['id'],s['id'])).fetchone():raise ValueError('use workbook API')
def attachment_visible(db,u,sid,fid,owner):
    if u['role'] in ('owner','admin') or u['id']==owner:return True
    for f in defs(db,sid):
        if f['type'] not in ('attachment','image'):continue
        for r in db.execute("SELECT row_key,cells->>%s AS value FROM sheet_records WHERE sheet=%s AND strpos(cells->>%s,%s)>0",(f['ordinal']-1,sid,f['ordinal']-1,fid)):
            if not row_allowed(db,u,sid,r['row_key']):continue
            try:
                if any(x.get('id')==fid for x in json.loads(r['value'])):return True
            except (TypeError,ValueError,AttributeError):continue
    return False

def handle(app,db,u,path,d):
    try:
        # A savepoint guarantees that every failed validation rolls back partial writes.
        with db.transaction():
            p=get_params(app.path)
            if path=='/workbook' and app.command=='GET':out=data_page(db,u,p)
            elif path=='/workbook-record' and app.command=='GET':out=record_details(db,u,p['id'],p['row'])
            elif path=='/workbook-file' and app.command=='GET':
                scope(db,u,p['id']);r=db.execute('SELECT body,name,mime,owner FROM wb_attachment WHERE sheet=%s AND id=%s',(p['id'],ident(p['file']))).fetchone()
                if not r or not attachment_visible(db,u,p['id'],p['file'],r['owner']):return app.send(None,404)
                inline=r['mime'] in ('image/png','image/jpeg','image/webp','image/gif')
                return app.send(bytes(r['body']),kind=r['mime'] if inline else 'application/octet-stream',extra_headers={'Content-Disposition':('inline' if inline else 'attachment')+"; filename*=UTF-8''"+quote(r['name']),'X-Content-Type-Options':'nosniff'})
            elif path=='/workbook-export' and app.command=='GET':
                out=export_data(db,u,p);kind=p.get('kind','csv')
                return app.send(out,kind='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' if kind=='xlsx' else 'text/csv; charset=utf-8',extra_headers={'Content-Disposition':'attachment; filename="workbook.'+kind+'"'})
            elif path=='/workbook-action' and app.command=='POST':out=action(db,u,d)
            else:return app.send(None,404)
            if out.get('error'):
                # Errors returned as structured validation must roll back earlier writes.
                raise Rejected(out)
        if app.command=='POST':db.commit()
        return app.send(out)
    except Rejected as e:return app.send(e.args[0])
    except PermissionError:return app.send(None,403)
    except (ValueError,TypeError,KeyError,IndexError,OverflowError) as e:
        return app.send({'error':'ثبت نشد؛ مقادیر یا تنظیمات فیلد را بررسی کنید.','detail':str(e)[:200] if isinstance(e,types.FieldError) else 'invalid workbook operation'})
class Rejected(Exception):pass
