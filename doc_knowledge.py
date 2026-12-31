import user_enforce as ue
import doc_assets
"""Scoped knowledge APIs: comments/mentions, block search and storage accounting."""
import json,re,html,hashlib,base64,datetime
from html.parser import HTMLParser
from psycopg.types.json import Jsonb
import sync,workbook

TOKEN=re.compile(r'^[A-Za-z0-9_-]{1,128}$')
def ident(x):
    if not isinstance(x,str) or not TOKEN.fullmatch(x):raise ValueError('invalid identifier')
    return x
def normalize(s):
    return ' '.join(str(s).translate(str.maketrans('يك‌۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک 01234567890123456789')).casefold().split())
def ensure(db):
    db.execute("""CREATE TABLE IF NOT EXISTS doc_comment_thread(id bigserial PRIMARY KEY,doc text NOT NULL,project text NOT NULL DEFAULT '',anchor jsonb NOT NULL,created_by bigint NOT NULL,created timestamptz NOT NULL DEFAULT now(),resolved boolean NOT NULL DEFAULT false,resolved_by bigint,resolved_at timestamptz);
CREATE INDEX IF NOT EXISTS doc_comment_thread_scope ON doc_comment_thread(doc,project,id);
CREATE TABLE IF NOT EXISTS doc_comment_item(id bigserial PRIMARY KEY,thread bigint NOT NULL REFERENCES doc_comment_thread(id),actor bigint NOT NULL,body text NOT NULL,mentions jsonb NOT NULL DEFAULT '[]',created timestamptz NOT NULL DEFAULT now());
CREATE INDEX IF NOT EXISTS doc_comment_item_thread ON doc_comment_item(thread,id);
CREATE TABLE IF NOT EXISTS doc_comment_state(id bigserial PRIMARY KEY,thread bigint NOT NULL REFERENCES doc_comment_thread(id),actor bigint NOT NULL,action text NOT NULL,created timestamptz NOT NULL DEFAULT now());""")
def scope(db,u,doc_id,write=False,active=False):
    ident(doc_id)
    if u['role']=='guest' or write and u['role'] not in ('owner','admin','member','manager'):raise PermissionError()
    e=db.execute("SELECT id,title,payload FROM entities WHERE kind='docs' AND id=%s",(doc_id,)).fetchone()
    if not e or str(e['payload'].get('project','')) not in ({str(p['id']) for p in sync.project_list(db,u)}|{''}):raise PermissionError()
    if ue.engaged(db,u) and not ue.document(db,u,doc_id,'edit' if write else 'view'):raise PermissionError()
    if active:
        import doc_tree
        if not doc_tree.is_active(db,doc_id):raise PermissionError()
    return e['payload']
class Stripper(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
    def handle_data(self,d):self.parts.append(d)
    def handle_starttag(self,t,a):
        if t in ('br','p','li','div','tr'):self.parts.append(' ')
    def handle_endtag(self,t):
        if t in ('p','li','div','td','tr'):self.parts.append(' ')
def clean(s):
    if not isinstance(s,str):return ''
    p=Stripper()
    try:p.feed(s);return html.unescape(''.join(p.parts))
    except Exception:return str(s)
TEXT_KEYS={'text','code','caption','title','name','label','filename','content','items','description','message','language','rows','cells'}
def block_text(b):
    def walk(v,depth=0,include=False):
        if depth>40:return []
        if isinstance(v,str):return [clean(v)] if include and not v.startswith('data:') else []
        if isinstance(v,list):return [x for item in v for x in walk(item,depth+1,include)]
        if isinstance(v,dict):
            out=[]
            for k,x in v.items():
                if k in ('url','dataURL','base64','body','src','compat','original','id','type'):continue
                out.extend(walk(x,depth+1,include or k in TEXT_KEYS))
            return out
        return []
    return '\n'.join(walk(b.get('data',b),include=True))
def native_blocks(db,doc_id):
    r=db.execute('SELECT blocks FROM native_doc_blocks WHERE doc=%s',(doc_id,)).fetchone()
    return r['blocks'] if r else None
def check_anchor(db,doc_id,a):
    if a is None:return {'type':'document'}
    if not isinstance(a,dict):raise ValueError('anchor')
    typ=a.get('type','document')
    if typ=='document':return {'type':typ}
    if typ not in ('block','text','cell'):raise ValueError('anchor type')
    bid=ident(a.get('block'));blocks=native_blocks(db,doc_id) or []
    block=next((x for x in blocks if x.get('id')==bid),None)
    if not block:raise ValueError('block unavailable')
    out=dict(type=typ,block=bid)
    if typ=='text':
        l=a.get('start');r=a.get('end');txt=block_text(block)
        if type(l)!=int or type(r)!=int or not 0<=l<r<=len(txt):raise ValueError('text range')
        out.update(start=l,end=r,quote=txt[l:r][:500])
    if typ=='cell':
        row=a.get('row');col=a.get('column')
        rows=block.get('data',{}).get('content',[])
        if block.get('type')!='table' or type(row)!=int or type(col)!=int or not 0<=row<len(rows) or not isinstance(rows[row],list) or not 0<=col<len(rows[row]):raise ValueError('table cell')
        out.update(row=row,column=col,quote=clean(rows[row][col])[:500])
    return out
def visible_ids(db,u):return {str(p['id']) for p in sync.project_list(db,u)}|{''}
def member_visible(db,u,project,uid):
    if not project:return bool(db.execute("SELECT 1 FROM users WHERE id=%s AND active=1 AND role<>'guest'",(uid,)).fetchone())
    return bool(db.execute("""SELECT 1 FROM users v JOIN projects p ON p.id::text=%s WHERE v.id=%s AND v.active=1 AND v.role<>'guest'
AND (NOT p.restricted OR v.role IN ('owner','admin') OR EXISTS(SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=v.id))""",(project,uid)).fetchone())
def entity_mention(db,u,kind,eid,row=None):
    if kind=='user':
        try:uid=int(eid)
        except (ValueError,TypeError):raise ValueError('user')
        r=db.execute("SELECT name FROM users WHERE id=%s AND active=1 AND role<>'guest'",(uid,)).fetchone()
        if not r:raise PermissionError()
        return dict(kind='user',id=str(uid),label=r['name'],href='/#member='+str(uid))
    if kind not in ('task','document','workbook','record'):raise ValueError('mention kind')
    ident(eid)
    dbkind={'task':'tasks','document':'docs','workbook':'sheets','record':'sheets'}[kind]
    e=db.execute("SELECT title,payload->>'project' AS project FROM entities WHERE kind=%s AND id=%s",(dbkind,eid)).fetchone()
    if not e or str(e['project'] or '') not in visible_ids(db,u):raise PermissionError()
    if kind=='document':
        import doc_tree
        if not doc_tree.is_active(db,eid):raise PermissionError()
    if kind=='record':
        ident(row)
        if not workbook.row_allowed(db,u,eid,row):raise PermissionError()
        v=db.execute('SELECT cells->>0 AS label FROM sheet_records WHERE sheet=%s AND row_key=%s',(eid,row)).fetchone()
        if not v:raise PermissionError()
        return dict(kind='record',id=eid,row=row,label=(v['label'] or 'رکورد بدون عنوان')[:160],href='/#workbook='+eid+'&row='+row)
    link={'task':'/#task=','document':'/#document=','workbook':'/#workbook='}[kind]+eid
    return dict(kind=kind,id=eid,label=e['title'][:200],href=link)
def mention_search(db,u,doc_id,q):
    doc=scope(db,u,doc_id);q=normalize(q)[:100];project=str(doc.get('project',''));allowed=[p for p in visible_ids(db,u) if not p or p==project or not db.execute('SELECT 1 FROM projects WHERE id::text=%s AND restricted',(p,)).fetchone()];out=[]
    for r in db.execute("SELECT id,name FROM users WHERE active=1 AND role<>'guest' AND strpos(lower(translate(name,'يك','یک')),%s)>0 ORDER BY name LIMIT 15",(q,)):
        if member_visible(db,u,project,r['id']):out.append(dict(kind='user',id=str(r['id']),label=r['name'],href='/#member='+str(r['id'])))
    for r in db.execute("""SELECT id,kind,title FROM entities WHERE kind IN ('tasks','docs','sheets') AND coalesce(payload->>'project','')=ANY(%s) AND strpos(lower(translate(title,'يك','یک')),%s)>0 ORDER BY position LIMIT 30""",(allowed,q)):
        try:out.append(entity_mention(db,u,{'tasks':'task','docs':'document','sheets':'workbook'}[r['kind']],r['id']))
        except PermissionError:pass
    if q:
        rows=db.execute("""SELECT r.sheet,r.row_key FROM sheet_records r JOIN entities e ON e.kind='sheets' AND e.id=r.sheet
WHERE coalesce(e.payload->>'project','')=ANY(%s) AND strpos(lower(translate(coalesce(r.cells->>0,''),'يك','یک')),%s)>0
AND NOT EXISTS(SELECT 1 FROM wb_record m WHERE m.sheet=r.sheet AND m.row_key=r.row_key AND private) ORDER BY r.ordinal LIMIT 15""",(allowed,q))
        for r in rows:
            try:out.append(entity_mention(db,u,'record',r['sheet'],r['row_key']))
            except PermissionError:pass
    return {'items':out[:40]}
def safe_mentions(db,u,doc,data):
    if data is None:return []
    if not isinstance(data,list) or len(data)>20:raise ValueError('mentions')
    project=str(doc.get('project',''));out=[]
    for item in data:
        if not isinstance(item,dict):raise ValueError('mention')
        x=entity_mention(db,u,item.get('kind'),item.get('id'),item.get('row'))
        if x['kind']=='user' and not member_visible(db,u,project,int(x['id'])):raise PermissionError()
        # Do not store a private cross-project title in a document more widely visible.
        if x['kind'] not in ('user',):
            kind={'task':'tasks','document':'docs','workbook':'sheets','record':'sheets'}[x['kind']]
            target=db.execute('SELECT coalesce(payload->>\'project\',\'\') AS p FROM entities WHERE kind=%s AND id=%s',(kind,x['id'])).fetchone()['p']
            if target and target!=project and db.execute('SELECT 1 FROM projects WHERE id::text=%s AND restricted',(target,)).fetchone():raise PermissionError()
        if x['kind']=='record' and db.execute('SELECT 1 FROM wb_record WHERE sheet=%s AND row_key=%s AND private',(x['id'],x['row'])).fetchone():raise PermissionError()
        out.append(x)
    return out
def get_comments(db,u,doc_id):
    doc=scope(db,u,doc_id);project=str(doc.get('project',''));blocks=native_blocks(db,doc_id) or []
    ids={b.get('id') for b in blocks};threads=[]
    for r in db.execute("""SELECT t.id,t.anchor,t.created_by,t.created::text,t.resolved,t.resolved_by,t.resolved_at::text,u.name FROM doc_comment_thread t LEFT JOIN users u ON u.id=t.created_by WHERE doc=%s AND project=%s ORDER BY id DESC LIMIT 100""",(doc_id,project)):
        r=dict(r);anchor=r['anchor'];r['anchor_missing']=False
        if anchor.get('block'):
            block=next((x for x in blocks if x.get('id')==anchor['block']),None)
            if not block:r['anchor_missing']=True
            elif anchor['type']=='text':
                text=block_text(block);r['anchor_missing']=text[anchor['start']:anchor['end']][:500]!=anchor.get('quote','')
            elif anchor['type']=='cell':
                try:r['anchor_missing']=clean(block['data']['content'][anchor['row']][anchor['column']])[:500]!=anchor.get('quote','')
                except (KeyError,IndexError,TypeError):r['anchor_missing']=True
        r['items']=[dict(x) for x in db.execute("""SELECT c.id,c.actor,u.name,c.body,c.mentions,c.created::text FROM doc_comment_item c LEFT JOIN users u ON u.id=c.actor WHERE thread=%s ORDER BY id LIMIT 200""",(r['id'],))]
        r['states']=[dict(x) for x in db.execute("SELECT actor,action,created::text FROM doc_comment_state WHERE thread=%s ORDER BY id LIMIT 100",(r['id'],))]
        threads.append(r)
    return {'threads':threads}
def comment_action(db,u,d):
    doc_id=ident(d['doc']);doc=scope(db,u,doc_id,write=True,active=True);project=str(doc.get('project',''));op=d['op']
    if op=='create':
        anchor=check_anchor(db,doc_id,d.get('anchor'));thread=db.execute("INSERT INTO doc_comment_thread(doc,project,anchor,created_by) VALUES(%s,%s,%s,%s) RETURNING id",(doc_id,project,Jsonb(anchor),u['id'])).fetchone()['id']
    elif op in ('reply','resolve','reopen'):
        thread=int(d['thread'])
        if not db.execute("SELECT 1 FROM doc_comment_thread WHERE id=%s AND doc=%s AND project=%s FOR UPDATE",(thread,doc_id,project)).fetchone():raise PermissionError()
    else:raise ValueError('action')
    if op in ('create','reply'):
        body=d['text'].strip()
        if not body or len(body)>5000:raise ValueError('comment length')
        mentions=safe_mentions(db,u,doc,d.get('mentions'))
        db.execute("INSERT INTO doc_comment_item(thread,actor,body,mentions) VALUES(%s,%s,%s,%s)",(thread,u['id'],body,Jsonb(mentions)))
    else:
        db.execute("UPDATE doc_comment_thread SET resolved=%s,resolved_by=%s,resolved_at=now() WHERE id=%s",(op=='resolve',u['id'],thread))
        db.execute("INSERT INTO doc_comment_state(thread,actor,action) VALUES(%s,%s,%s)",(thread,u['id'],op))
    return {'ok':True,'id':thread}
def search_docs(db,u,q,project=None):
    if u['role']=='guest':raise PermissionError()
    import doc_tree
    q=normalize(q)
    if not q or len(q)>120:raise ValueError('query')
    allowed=visible_ids(db,u)
    if project is not None:
        if str(project) not in allowed:raise PermissionError()
        allowed={str(project)}
    protected=ue.engaged(db,u)
    visible=[]
    if protected:
        for x in db.execute("SELECT id FROM entities WHERE kind='docs' AND coalesce(payload->>'project','')=ANY(%s)",(list(allowed),)):
            if ue.doc_content(db,u,x['id']):visible.append(x['id'])
    # Full content index is trusted only when its saved prefix matches canonical body.
    candidates=db.execute("""SELECT e.id,e.title,coalesce(e.payload->>'project','') AS project,coalesce(e.payload->>'body','') AS body,
CASE WHEN ((n.rev=s.rev AND s.source='native') OR (n.doc IS NULL AND l.rev=s.rev AND s.source='legacy'))
AND left(s.content,50000)=coalesce(e.payload->>'body','') THEN s.content ELSE coalesce(e.payload->>'body','') END AS searchable,c.code AS display_code,
(n.rev=s.rev AND s.source='native' AND left(s.content,50000)=coalesce(e.payload->>'body','')) AS verified_native
FROM entities e LEFT JOIN document_search s ON s.doc=e.id LEFT JOIN native_doc_blocks n ON n.doc=e.id LEFT JOIN editor_documents l ON l.doc=e.id
LEFT JOIN simba_entity_code c ON c.kind='docs' AND c.entity_id=e.id AND c.prefix=simba_code_prefix(e.payload->>'project')
WHERE e.kind='docs' AND coalesce(e.payload->>'project','')=ANY(%s) AND (%s OR e.id=ANY(%s)) AND (strpos(lower(translate(CASE WHEN ((n.rev=s.rev AND s.source='native') OR (n.doc IS NULL AND l.rev=s.rev AND s.source='legacy'))
AND left(s.content,50000)=coalesce(e.payload->>'body','') THEN s.content ELSE coalesce(e.payload->>'body','') END,'يك‌۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک 01234567890123456789')),%s)>0 OR strpos(lower(coalesce(c.code,'')),%s)>0) ORDER BY (lower(coalesce(c.code,''))=%s) DESC,e.position LIMIT 60""",(list(allowed),not protected,visible,q,q,q))
    results=[]
    def snippet(t):
        norm=normalize(t);i=norm.find(q)
        if i<0:i=0
        return norm[max(0,i-75):i+len(q)+110]
    for r in candidates:
        if not doc_tree.is_active(db,r['id']):continue
        if q in (r['display_code'] or '').casefold():
            results.append(dict(doc=r['id'],title=r['title'],block=None,snippet=r['display_code'],displayCode=r['display_code'],project=r['project'],href='/#document='+r['id']))
            if len(results)>=60:break
            continue
        matched=False
        if r['verified_native']:
            for block in native_blocks(db,r['id']) or []:
                content=block_text(block)
                if q in normalize(content):
                    bid=block.get('id');valid=isinstance(bid,str) and TOKEN.fullmatch(bid)
                    results.append(dict(doc=r['id'],title=r['title'],block=bid if valid else None,snippet=snippet(content),displayCode=r['display_code'],project=r['project'],href='/#document='+r['id']+('&block='+bid if valid else '')))
                    matched=True
                    if len(results)>=60:break
        if not matched:
            results.append(dict(doc=r['id'],title=r['title'],block=None,snippet=snippet(r['searchable']),displayCode=r['display_code'],project=r['project'],href='/#document='+r['id']))
        if len(results)>=60:break
    return {'results':results,'truncated':len(results)>=60}
def _asset_sizes(obj):
    out={}
    def walk(v):
        if isinstance(v,str) and v.startswith('data:') and ';base64,' in v[:180]:
            head,payload=v.split(',',1);p=''.join(payload.split())
            if re.fullmatch(r'[A-Za-z0-9+/]*={0,2}',p):
                digest=hashlib.sha256(p.encode()).hexdigest();size=max(0,len(p)*3//4-len(p)+len(p.rstrip('=')))
                old=out.get(digest,(0,0));out[digest]=(size,old[1]+1)
        elif isinstance(v,dict):
            for x in v.values():walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    walk(obj);return out
def _json_bytes(v):return len(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode('utf-8')) if v is not None else 0
def _combine(a,b):
    for k,(n,c) in b.items():
        prev=a.get(k,(n,0));a[k]=(n,prev[1]+c)
def storage(db,u,doc_id):
    doc=scope(db,u,doc_id);project=str(doc.get('project',''));active=native_blocks(db,doc_id)
    legacy=db.execute('SELECT blocks,pg_column_size(blocks) AS stored FROM editor_documents WHERE doc=%s',(doc_id,)).fetchone()
    native=db.execute('SELECT pg_column_size(blocks) AS stored FROM native_doc_blocks WHERE doc=%s',(doc_id,)).fetchone()
    current=active if active is not None else legacy['blocks'] if legacy else []
    current_assets=_asset_sizes(current);all_assets=dict(current_assets)
    archive_bytes=0;asset_stats=None
    if legacy and active is not None:_combine(all_assets,_asset_sizes(legacy['blocks']))
    # Only current project's history is considered; never reveal archived content in another project.
    if u['role'] in ('owner','admin'):
        for r in db.execute("SELECT id,doc,project,asset_ref_count,asset_snapshot_sha,blocks,content,coalesce(pg_column_size(blocks),0)+coalesce(pg_column_size(content),0) AS stored FROM simba_document_history WHERE doc=%s AND project=%s",(doc_id,project)):
            archive_bytes+=int(r['stored'] or 0);_combine(all_assets,_asset_sizes(doc_assets.hydrate(db,'history',r)['blocks']))
        for r in db.execute("SELECT id,doc,project,asset_ref_count,asset_snapshot_sha,blocks,body,content,coalesce(pg_column_size(blocks),0)+coalesce(pg_column_size(body),0)+coalesce(pg_column_size(content),0) AS stored FROM simba_doc_versions WHERE doc=%s AND project=%s",(doc_id,project)):
            archive_bytes+=int(r['stored'] or 0);_combine(all_assets,_asset_sizes(doc_assets.hydrate(db,'version',r)['blocks']))
        asset_stats=doc_assets.stats(db,doc_id,project)
        archive_bytes+=asset_stats['stored_blob_bytes']+asset_stats['stored_reference_metadata_bytes']
        for r in db.execute("SELECT envelope,pg_column_size(envelope) AS stored FROM simba_doc_imports WHERE doc=%s AND project=%s",(doc_id,project)):
            archive_bytes+=int(r['stored'] or 0);_combine(all_assets,_asset_sizes(r['envelope']))
    authored=db.execute("""SELECT count(*) AS n,coalesce(sum(octet_length(e.payload->>'body')+coalesce(octet_length(n.blocks::text),octet_length(l.blocks::text),0)),0) AS sz
FROM simba_doc_tree t JOIN entities e ON e.id=t.id AND e.kind='docs' LEFT JOIN native_doc_blocks n ON n.doc=e.id LEFT JOIN editor_documents l ON l.doc=e.id WHERE t.kind='document' AND t.created_by=%s AND coalesce(e.payload->>'project','')=ANY(%s)""",(u['id'],list(visible_ids(db,u)))).fetchone()
    used_raw=sum(n*c for n,c in current_assets.values());unique=sum(n for n,c in current_assets.values());total_raw=sum(n*c for n,c in all_assets.values())
    return dict(logical_bytes=len(doc.get('body','').encode())+_json_bytes(current),stored_bytes=int(native['stored'] if native else 0)+int(legacy['stored'] if legacy else 0),attachment_raw_bytes=used_raw,unique_attachment_bytes=unique,history_bytes=archive_bytes if u['role'] in ('owner','admin') else None,history_only_attachment_count=len(set(all_assets)-set(current_assets)) if u['role'] in ('owner','admin') else None,retained_attachment_raw_bytes=total_raw,estimated_redundant_attachment_bytes=total_raw-sum(n for n,c in all_assets.values()),user_created_documents=authored['n'],user_logical_bytes=int(authored['sz']),limit_bytes=50*1024*1024,untracked_author_policy='legacy creator unknown',dedup_policy='new history/version assets content-addressed per document/project; existing and current/import snapshots inline',history_asset_dedup=asset_stats,retention_policy='keep_all',retention_note='هیچ نسخه یا پیوستی خودکار حذف نمی‌شود')

def embed_sheets(db,u,doc_id):
    doc=scope(db,u,doc_id);ids=list(visible_ids(db,u));project=str(doc.get('project',''));result=[]
    for r in db.execute("SELECT id,title,coalesce(payload->>'project','') AS project FROM entities WHERE kind='sheets' AND coalesce(payload->>'project','')=ANY(%s) ORDER BY position",(ids,)):
        if r['project'] and r['project']!=project and db.execute("SELECT 1 FROM projects WHERE id::text=%s AND restricted",(r['project'],)).fetchone():continue
        result.append(dict(id=r['id'],title=r['title'],project=r['project']))
    return {'sheets':result}
def check_embeds(db,u,doc,blocks):
    if not isinstance(blocks,list):raise ValueError('blocks')
    project=str(doc.get('project',''))
    for b in blocks:
        if b.get('type')!='embeddedSheet':continue
        d=b.get('data') or {}
        sid=ident(d.get('sheet'))
        target=workbook.scope(db,u,sid)
        p=str(target.get('project','') or '')
        if p and p!=project and db.execute('SELECT 1 FROM projects WHERE id::text=%s AND restricted',(p,)).fetchone():raise PermissionError()
        if d.get('mode','read') not in ('read','edit') or type(d.get('limit',20))!=int or not 1<=d.get('limit',20)<=100:raise ValueError('embedded sheet settings')
        view=d.get('view')
        if view and view not in {x['id'] for x in workbook.view_list(db,u,sid) if x['shared']}:raise PermissionError()
