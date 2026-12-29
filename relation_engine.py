"""Universal links: stable typed endpoints, additive sidecar, no canonical rewrites."""
import re,uuid,json,datetime,unicodedata
from collections import deque,defaultdict
from urllib.parse import quote
from psycopg.types.json import Jsonb
import sync,workbook,doc_knowledge,doc_tree
ID=re.compile(r'^[A-Za-z0-9_-]{1,128}$')
KINDS={'project','task','document','block','sheet','record','user'}
SEMANTICS={'requirement','service','bug','test','meeting','decision','release','subtask'}
WRITE={'owner','admin','manager','member'}
ADMIN={'owner','admin'}
LOCK=735126
LABELS={'project':'پروژه','task':'کار','document':'سند','block':'بلوک سند','sheet':'کاربرگ','record':'رکورد','user':'عضو','requirement':'نیازمندی','service':'سرویس','bug':'باگ','test':'سناریوی تست','meeting':'جلسه','decision':'مصوبه','release':'نسخه انتشار','subtask':'زیرکار'}
BUILTINS={
 'related':('مرتبط با','مرتبط با',True,'restrict'),
 'documented_by':('دارای مستند','مستند مربوط به',False,'restrict'),
 'fixes':('رفع‌کننده','رفع‌شده توسط',False,'restrict'),
 'requires':('وابسته به','پیش‌نیاز',False,'restrict'),
 'covered_by':('پوشش داده‌شده توسط','پوشش‌دهنده',False,'restrict'),
 'created_from':('ایجادشده از','منشأ ایجاد',False,'archive'),
 'released_in':('منتشرشده در','شامل تغییرات',False,'restrict'),
 'native_member':('عضو پروژه','عضو در پروژه',False,'archive'),
 'native_creator':('ایجادشده توسط','ایجادکننده پروژه',False,'archive'),
 'native_embed':('نمایش کاربرگ','نمایش داده شده در بلوک',False,'archive'),
 'native_project':('عضو پروژه','شامل',False,'archive'),
 'native_document':('دارای سند','سند مربوط به',False,'archive'),
 'native_sheet':('دارای کاربرگ','کاربرگ مرتبط با',False,'archive'),
 'native_assignee':('ارجاع به','مسئول کار',False,'archive'),
 'native_parent':('زیرکار','دارای زیرکار',False,'archive'),
 'native_block':('مسدودکننده','وابسته به',False,'archive'),
 'native_related':('مرتبط با','مرتبط با',True,'archive'),
 'native_collaborator':('همکار','همکار کار',False,'archive'),
 'native_follower':('دنبال‌کننده','دنبال می‌کند',False,'archive'),
 'native_record':('ارجاع رکورد','ارجاع ورودی رکورد',False,'archive'),
 'native_document_parent':('زیرسند','دارای زیرسند',False,'archive'),
 'native_fs':('پایان به شروع','وابستگی پایان به شروع',False,'archive'),
 'native_ss':('شروع به شروع','وابستگی شروع به شروع',False,'archive'),
 'native_ff':('پایان به پایان','وابستگی پایان به پایان',False,'archive'),
 'native_sf':('شروع به پایان','وابستگی شروع به پایان',False,'archive')
}
class ConflictError(ValueError):pass
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS rel_type(id text PRIMARY KEY,forward text NOT NULL,reverse text NOT NULL,
      source_types jsonb NOT NULL DEFAULT '[]',target_types jsonb NOT NULL DEFAULT '[]',"symmetric" boolean NOT NULL DEFAULT false,
      delete_policy text NOT NULL CHECK(delete_policy IN ('restrict','unlink','archive')),builtin boolean NOT NULL DEFAULT false,
      native boolean NOT NULL DEFAULT false,active boolean NOT NULL DEFAULT true,created_by bigint,rev bigint NOT NULL DEFAULT 1,
      created timestamptz NOT NULL DEFAULT now());
    CREATE TABLE IF NOT EXISTS rel_sheet_kind(sheet text PRIMARY KEY,semantic text NOT NULL,actor bigint NOT NULL,changed timestamptz NOT NULL DEFAULT now());
    CREATE TABLE IF NOT EXISTS rel_edge(id text PRIMARY KEY,type text NOT NULL REFERENCES rel_type(id),source_kind text NOT NULL,
      source_scope text NOT NULL DEFAULT '',source_id text NOT NULL,target_kind text NOT NULL,target_scope text NOT NULL DEFAULT '',
      target_id text NOT NULL,source_project text NOT NULL DEFAULT '',target_project text NOT NULL DEFAULT '',
      creator bigint,created timestamptz NOT NULL DEFAULT now(),description text NOT NULL DEFAULT '',
      native boolean NOT NULL DEFAULT false,origin text NOT NULL DEFAULT '',state text NOT NULL DEFAULT 'active' CHECK(state IN ('active','archived','unlinked')),
      rev bigint NOT NULL DEFAULT 1,changed timestamptz NOT NULL DEFAULT now(),
      UNIQUE(type,source_kind,source_scope,source_id,target_kind,target_scope,target_id),
      CHECK((source_kind,source_scope,source_id)<>(target_kind,target_scope,target_id)));
    CREATE INDEX IF NOT EXISTS rel_edge_source ON rel_edge(source_kind,source_scope,source_id,state,type,id);
    CREATE INDEX IF NOT EXISTS rel_edge_target ON rel_edge(target_kind,target_scope,target_id,state,type,id);
    CREATE INDEX IF NOT EXISTS rel_edge_origin ON rel_edge(native,origin,state);
    CREATE TABLE IF NOT EXISTS rel_history(id bigserial PRIMARY KEY,edge text NOT NULL,action text NOT NULL,actor bigint,
      before_value jsonb,after_value jsonb,created timestamptz NOT NULL DEFAULT now());
    CREATE INDEX IF NOT EXISTS rel_history_edge ON rel_history(edge,id DESC);""")
    for key,(a,b,sym,policy) in BUILTINS.items():
        c.execute("""INSERT INTO rel_type(id,forward,reverse,"symmetric",delete_policy,builtin,native) VALUES(%s,%s,%s,%s,%s,true,%s)
          ON CONFLICT(id) DO NOTHING""",(key,a,b,sym,policy,key.startswith('native_')))
def ident(v):
    if not isinstance(v,str) or not ID.fullmatch(v):raise ValueError('شناسه نامعتبر است.')
    return v
def ref(v):
    if not isinstance(v,dict) or set(v)-{'kind','id','scope'}:raise ValueError('موجودیت نامعتبر است.')
    k=v.get('kind');i=ident(v.get('id'));s=v.get('scope','')
    if k not in KINDS:raise ValueError('نوع موجودیت نامعتبر است.')
    if k in ('record','block'):s=ident(s)
    elif s not in ('',None):raise ValueError('محدوده نامعتبر است.')
    else:s=''
    if k in ('project','user') and (not i.isascii() or not i.isdigit() or not 1<=int(i)<2**63 or str(int(i))!=i):raise ValueError('شناسه نامعتبر است.')
    return (k,s,i)
def obj(r):return dict(kind=r[0],scope=r[1],id=r[2])
def endpoints(e):return ((e['source_kind'],e['source_scope'],e['source_id']),(e['target_kind'],e['target_scope'],e['target_id']))
def actor(c,u):
    v=u.get('id') if isinstance(u,dict) else u
    if isinstance(v,bool) or not str(v).isdigit():raise PermissionError()
    r=c.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1',(int(v),)).fetchone()
    if not r:raise PermissionError()
    return dict(r)
def _extra(c,u,k,i,action,project='',sheet=None,document=None):
    try:import user_access
    except ModuleNotFoundError as e:
        if e.name!='user_access':raise
        return True
    # The USR layer is an additional ceiling, never a substitute for native ACL.
    import user_enforce as ue
    if ue.engaged(c,u):
        if k=='task':return ue.task(c,u,i,action)
        if k in ('document','block'):return ue.document(c,u,document or i,action)
        if k=='project':return ue.project(c,u,i,action)
        if k=='sheet':return ue.sheet(c,u,i,action)
        if k=='record':return ue.record(c,u,sheet,i,action)
        if k=='field':return ue.column(c,u,sheet,i,action)
    if k in ('block','user'):return True  # native team/user scope or checked parent document scope
    k={'document':'doc','field':'column'}.get(k,k)
    return bool(user_access.allowed(c,u,k,i,action=action,project=project or None,sheet=sheet,document=document,base_allowed=True))
def _href(r):
    k,s,i=r;q=lambda v:quote(v,safe='')
    if k=='record':return '/#workbook='+q(s)+'&row='+q(i)
    if k=='block':return '/#document='+q(s)+'&block='+q(i)
    return '/#'+{'project':'project','task':'task','document':'document','sheet':'workbook','user':'member'}[k]+'='+q(i)
def _text(x,n=300):return (str(x) if x is not None else '')[:n]
def _label(x):return _text(x,200).strip() or 'بدون عنوان'
class Resolver:
    def __init__(self,c,u):
        self.c=c;self.u=actor(c,u);self.projects={str(p['id']):p for p in sync.project_list(c,self.u)};self.cache={};self.project_cache={};self.field_cache={}
    def project_allowed(self,p):
        if p not in self.project_cache:self.project_cache[p]=not p or (p in self.projects and _extra(self.c,self.u,'project',p,'view',p))
        return self.project_cache[p]
    def field_allowed(self,sid,fid,p):
        key=(sid,fid,p)
        if key not in self.field_cache:self.field_cache[key]=_extra(self.c,self.u,'field',fid,'view',p,sheet=sid)
        return self.field_cache[key]
    def edge_field_allowed(self,sid,fid,p):
        # Native relation edges resolve and authorize both record endpoints first.
        # Authorizing the declared relation field here never exposes raw cells.
        import user_enforce as ue
        import user_access as ua
        if not ue.engaged(self.c,self.u):return self.field_allowed(sid,fid,p)
        return bool(ue.sheet(self.c,self.u,sid) and self.c.execute("SELECT 1 FROM sheet_fields s LEFT JOIN wb_field w ON w.sheet=s.sheet AND w.field=s.field_key WHERE s.sheet=%s AND s.field_key=%s AND coalesce(w.type,s.field_type)='relation'",(sid,fid)).fetchone() and ua.allowed(self.c,self.u,'column',fid,'view',project=p,sheet=sid,base_allowed=True))
    def get(self,r,write=False,archived=False):
        key=(r,write,archived)
        if key in self.cache:return self.cache[key]
        try:out=self._get(r,write,archived)
        except PermissionError:out=None
        self.cache[key]=out;return out
    def need(self,r,write=False,archived=False):
        v=self.get(r,write,archived)
        if not v:raise PermissionError('موجودیت در دسترس نیست.')
        return v
    def _get(self,r,write,archived):
        c=self.c;u=self.u;k,s,i=r
        if write and u['role'] not in WRITE:raise PermissionError()
        if u['role']=='guest' and k!='task':raise PermissionError()
        p='';semantic=k;status=None;owner=None;due=None;title='';raw=None
        if k=='project':
            p=i;v=self.projects.get(i)
            if not v:raise PermissionError()
            title=v['title'];a=c.execute('SELECT archived FROM simba_project_planning WHERE project=%s',(int(i),)).fetchone()
            status='archived' if a and a['archived'] else 'active'
            if status=='archived' and not archived:raise PermissionError()
        elif k=='user':
            v=c.execute('SELECT name,role FROM users WHERE id=%s AND active=1',(int(i),)).fetchone()
            if not v:raise PermissionError()
            title=v['name'];status=v['role']
        else:
            dbkind={'task':'tasks','document':'docs','block':'docs','sheet':'sheets','record':'sheets'}[k]
            eid=s if k in ('record','block') else i
            v=c.execute('SELECT title,payload FROM entities WHERE kind=%s AND id=%s',(dbkind,eid)).fetchone()
            if not v:raise PermissionError()
            raw=v['payload'];p=str(raw.get('project') or '')
            if not self.project_allowed(p):raise PermissionError()
            if p:
                pa=c.execute('SELECT archived FROM simba_project_planning WHERE project=%s',(int(p),)).fetchone()
                if pa and pa['archived'] and not archived:raise PermissionError()
            if k=='task':
                if u['role']=='guest' and raw.get('uid')!=u['id']:raise PermissionError()
                title=v['title'];status=raw.get('state');due=_text(raw.get('due'),32)
                if raw.get('uid'):
                    person=c.execute('SELECT name FROM users WHERE id=%s AND active=1',(raw['uid'],)).fetchone()
                    if person and _extra(c,u,'user',str(raw['uid']),'view',p):owner=person['name']
                m=c.execute('SELECT parent FROM simba_task_meta WHERE task=%s AND NOT deleted',(i,)).fetchone()
                if m and m['parent']:semantic='subtask'
            elif k in ('document','block'):
                if not archived and not doc_tree.is_active(c,eid):raise PermissionError()
                if k=='document':title=v['title']
                else:
                    if not _extra(c,u,'document',eid,'edit' if write else 'view',p,document=eid):raise PermissionError()
                    blocks=doc_knowledge.native_blocks(c,s) or []
                    matches=[b for b in blocks if isinstance(b,dict) and b.get('id')==i]
                    if len(matches)!=1:raise PermissionError()
                    block=matches[0]
                    title=doc_knowledge.block_text(block)[:200] or 'بلوک سند'
            elif k=='sheet':title=v['title']
            else:
                if not workbook.row_allowed(c,u,s,i) or not _extra(c,u,'sheet',s,'edit' if write else 'view',p,sheet=s):raise PermissionError()
                row=c.execute('SELECT cells FROM sheet_records WHERE sheet=%s AND row_key=%s',(s,i)).fetchone()
                if not row:raise PermissionError()
                fs=workbook.defs(c,s);values=row['cells'];title=''
                for f in fs:
                    ord_=f['ordinal']-1
                    if 0<=ord_<len(values) and f['type'] not in ('relation','lookup','rollup','formula','attachment','image','user') and self.field_allowed(s,f['id'],p):
                        val=values[ord_]
                        if isinstance(val,str) and val.strip():title=doc_knowledge.clean(val)[:200];break
                kind=c.execute('SELECT semantic FROM rel_sheet_kind WHERE sheet=%s',(s,)).fetchone()
                if kind:semantic=kind['semantic']
        if not self.project_allowed(p) or not _extra(c,u,k,i,'edit' if write else 'view',p,sheet=(s if k=='record' else i if k=='sheet' else None),document=(s if k=='block' else i if k=='document' else None)):raise PermissionError()
        return dict(**obj(r),semantic=semantic,kind_label=LABELS.get(semantic,LABELS[k]),title=_label(title),project=p,status=status,owner=owner,due=due,href=_href(r))
def types(c,u,include_native=False):
    a=actor(c,u)
    return [dict(r) for r in c.execute("""SELECT id,forward,reverse,source_types,target_types,"symmetric",delete_policy,builtin,native,rev
      FROM rel_type WHERE active AND (%s OR NOT native) ORDER BY builtin DESC,forward,id""",(bool(include_native),))]
def _type(c,key,write=False):
    r=c.execute('SELECT * FROM rel_type WHERE id=%s AND active',(ident(key),)).fetchone()
    if not r or write and r['native']:raise ValueError('نوع رابطه در دسترس نیست.')
    return dict(r)
def _fits(t,left,right):
    a=t['source_types'];b=t['target_types']
    return (not a or left['kind'] in a or left['semantic'] in a) and (not b or right['kind'] in b or right['semantic'] in b)
def _desc(d):
    v=d.get('description','')
    if not isinstance(v,str) or len(v)>1000 or '\0' in v:raise ValueError('توضیح نامعتبر است.')
    return v.strip()
def _stable(t,a,b):return uuid.uuid5(uuid.NAMESPACE_URL,'simba:rel:'+json.dumps([t,a,b],separators=(',',':'),ensure_ascii=True)).hex
def _ordered(t,a,b):
    if a==b:raise ValueError('ارتباط با خود مجاز نیست.')
    return (b,a) if t['symmetric'] and b<a else (a,b)
def _event(c,eid,act,uid,before,after):
    def safe(e):
        if not e:return None
        return {k:e[k] for k in ('id','type','source_kind','source_scope','source_id','target_kind','target_scope','target_id','source_project','target_project','description','state','rev','native','origin') if k in e}
    c.execute('INSERT INTO rel_history(edge,action,actor,before_value,after_value) VALUES(%s,%s,%s,%s,%s)',(eid,act,uid,Jsonb(safe(before)),Jsonb(safe(after))))
def _write_lock(c):c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
def _edge(c,eid,lock=False):
    return c.execute('SELECT * FROM rel_edge WHERE id=%s'+(' FOR UPDATE' if lock else ''),(ident(eid),)).fetchone()
def _visibility(res,e,write=False,archived=False):
    if not res.project_allowed(e['source_project']) or not res.project_allowed(e['target_project']):return None
    a,b=endpoints(e);left=res.get(a,write,archived);right=res.get(b,write,archived)
    if not left or not right:return None
    if e['native'] and e['type']=='native_record':
        fields=[x.split(':',1)[1] for x in e['origin'].split('|') if x.startswith('workbook.field:')]
        if not any(res.c.execute('SELECT 1 FROM sheet_fields WHERE sheet=%s AND field_key=%s',(a[1],f)).fetchone() and res.edge_field_allowed(a[1],f,left['project']) for f in fields):return None
    return (left,right)
def _pack(res,e,root=None,archived=False):
    sides=_visibility(res,e,archived=archived)
    if not sides:return None
    t=e if 'forward' in e else _type(res.c,e['type'])
    a,b=endpoints(e);direction='outgoing' if root==a else 'incoming' if root==b else None
    peer=sides[1] if direction=='outgoing' else sides[0] if direction=='incoming' else None
    return dict(id=e['id'],type=e['type'],label=t['forward'] if direction!='incoming' else t['reverse'],forward=t['forward'],reverse=t['reverse'],
      direction=direction,source=sides[0],target=sides[1],peer=peer,description=e['description'],
      creator=e['creator'],created=e['created'].isoformat() if e.get('created') else None,rev=e['rev'],native=e['native'],
      state=e['state'],can_edit=not e['native'] and e['state']=='active' and res.u['role'] in WRITE and bool(_visibility(res,e,True)))
def _adj(c,r,include_archived=False,type_ids=None):
    k,s,i=r;q="""SELECT e.*,t.forward,t.reverse,t."symmetric",t.delete_policy FROM rel_edge e JOIN rel_type t ON t.id=e.type
      WHERE t.active AND (e.source_kind,e.source_scope,e.source_id)=(%s,%s,%s)"""
    q2=q.replace('(e.source_kind,e.source_scope,e.source_id)','(e.target_kind,e.target_scope,e.target_id)')
    filters=("" if include_archived else " AND e.state='active'")+(" AND e.type=ANY(%s)" if type_ids else "")
    params=[k,s,i]+([type_ids] if type_ids else [])
    return c.execute(q+filters+' UNION ALL '+q2+filters+' ORDER BY id',params+params)
def links(c,u,endpoint,*,q='',kind='',type_id='',offset=0,limit=60,archived=False):
    res=Resolver(c,u);r=ref(endpoint);res.need(r,archived=archived)
    offset=int(offset);limit=int(limit)
    if offset<0 or offset>100000 or not 1<=limit<=100:raise ValueError('صفحه نامعتبر است.')
    if kind and kind not in KINDS|SEMANTICS:raise ValueError('نوع نامعتبر است.')
    if archived and res.u['role'] not in ADMIN:raise PermissionError()
    matches=[];counts=defaultdict(int);terms=tokens(q,optional=True)
    for e in _adj(c,r,archived,[ident(type_id)] if type_id else None):
        p=_pack(res,e,r,archived)
        if not p:continue
        peer=p['peer'];sem=peer['semantic'];counts[sem]+=1
        if kind and kind not in (peer['kind'],sem):continue
        if terms and not all(x in normalize(peer['title']+' '+p['label']+' '+p['description']) for x in terms):continue
        if len(matches)<offset+limit+1:matches.append(p)
    return dict(entity=res.need(r,archived=archived),items=matches[offset:offset+limit],groups=[dict(kind=k,label=LABELS[k],count=n) for k,n in sorted(counts.items())],
                has_more=len(matches)>offset+limit,offset=offset,can_write=res.u['role'] in WRITE)
def _create(c,res,d):
    t=_type(c,d.get('type'),True);a,b=_ordered(t,ref(d.get('source')),ref(d.get('target')))
    left=res.need(a,True);right=res.need(b,True)
    if not _fits(t,left,right):raise ValueError('نوع مبدأ یا مقصد مجاز نیست.')
    eid=_stable(t['id'],a,b);prior=_edge(c,eid,True);desc=_desc(d)
    if prior:
        if not _visibility(res,prior):raise PermissionError()
        if prior['native'] or prior['state']=='active':raise ConflictError('این ارتباط از قبل ثبت شده است.')
        # Restore is explicit; never revive a former archived edge silently.
        raise ConflictError('ارتباط قبلی وجود دارد؛ از بازیابی استفاده کنید.')
    e=c.execute("""INSERT INTO rel_edge(id,type,source_kind,source_scope,source_id,target_kind,target_scope,target_id,
      source_project,target_project,creator,description) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
      (eid,t['id'],*a,*b,left['project'],right['project'],res.u['id'],desc)).fetchone()
    _event(c,eid,'create',res.u['id'],None,e);return dict(ok=True,id=eid,relation=_pack(res,e,a))
def _exists(c,r):
    k,scope,i=r
    if k=='project':return bool(c.execute('SELECT 1 FROM projects WHERE id=%s',(int(i),)).fetchone())
    if k=='user':return bool(c.execute('SELECT 1 FROM users WHERE id=%s',(int(i),)).fetchone())
    if k=='record':return bool(c.execute('SELECT 1 FROM sheet_records WHERE sheet=%s AND row_key=%s',(scope,i)).fetchone())
    if k=='block':return any(isinstance(b,dict) and b.get('id')==i for b in doc_knowledge.native_blocks(c,scope) or [])
    return bool(c.execute('SELECT 1 FROM entities WHERE kind=%s AND id=%s',({'task':'tasks','document':'docs','sheet':'sheets'}[k],i)).fetchone())
def action(c,u,d):
    if not isinstance(d,dict):raise ValueError('درخواست نامعتبر است.')
    _write_lock(c);res=Resolver(c,u);op=d.get('op')
    if res.u['role'] not in WRITE:raise PermissionError()
    if op=='create':return _create(c,res,d)
    if op=='classify':
        r=ref(d.get('sheet'));semantic=d.get('semantic')
        if r[0]!='sheet' or semantic not in (SEMANTICS-{'subtask'})|{''}:raise ValueError('دسته نامعتبر است.')
        res.need(r,True)
        if res.u['role'] not in ADMIN|{'manager'}:raise PermissionError()
        if semantic:c.execute("""INSERT INTO rel_sheet_kind(sheet,semantic,actor) VALUES(%s,%s,%s)
          ON CONFLICT(sheet) DO UPDATE SET semantic=excluded.semantic,actor=excluded.actor,changed=now()""",(r[2],semantic,res.u['id']))
        else:c.execute('DELETE FROM rel_sheet_kind WHERE sheet=%s',(r[2],))
        return dict(ok=True,semantic=semantic)
    if op=='type_set':return set_type(c,res,d)
    if op not in ('remove','archive','restore','edit','repair'):raise ValueError('عملیات نامعتبر است.')
    e=_edge(c,d.get('id'),True)
    if not e or e['native']:raise PermissionError()
    if type(d.get('rev')) is not int or d['rev']!=e['rev']:raise ConflictError('ارتباط تغییر کرده است.')
    if op=='repair':
        if res.u['role'] not in ADMIN:raise PermissionError()
        if not res.project_allowed(e['source_project']) or not res.project_allowed(e['target_project']):raise PermissionError()
        a,b=endpoints(e);missing=[r for r in (a,b) if not _exists(c,r)]
        if len(missing)!=1:raise ConflictError('فقط ارتباط دارای یک مقصد یتیم قابل اصلاح است.')
        new=ref(d.get('replacement'));old=missing[0];res.need(new,True);other=b if old==a else a;res.need(other,True)
        nextrow=_create(c,res,dict(type=e['type'],source=obj(new if old==a else a),target=obj(new if old==b else b),description=e['description']))
        after=c.execute("UPDATE rel_edge SET state='archived',rev=rev+1,changed=now() WHERE id=%s RETURNING *",(e['id'],)).fetchone()
        _event(c,e['id'],'repair',res.u['id'],e,after);return nextrow
    sides=_visibility(res,e,True,archived=(op=='restore'))
    if not sides:raise PermissionError()
    if op=='restore':
        # Restoration only with live/active endpoints and unchanged original scopes.
        if not _visibility(res,e,True,False):raise PermissionError()
        t=_type(c,e['type'],True)
        if not _fits(t,*sides):raise ConflictError('نوع ارتباط دیگر معتبر نیست.')
        state='active'
    elif op in ('archive','remove'):state='archived' if op=='archive' else 'unlinked'
    else:
        if e['state']!='active':raise ConflictError('ارتباط فعال نیست.')
        after=c.execute('UPDATE rel_edge SET description=%s,rev=rev+1,changed=now() WHERE id=%s RETURNING *',(_desc(d),e['id'])).fetchone()
        _event(c,e['id'],op,res.u['id'],e,after);return dict(ok=True,id=e['id'],rev=after['rev'])
    after=c.execute('UPDATE rel_edge SET state=%s,rev=rev+1,changed=now() WHERE id=%s RETURNING *',(state,e['id'])).fetchone()
    _event(c,e['id'],op,res.u['id'],e,after);return dict(ok=True,id=e['id'],rev=after['rev'])
def set_type(c,res,d):
    if res.u['role'] not in ADMIN:raise PermissionError()
    def label(k):
        x=d.get(k)
        if not isinstance(x,str) or not x.strip() or len(x)>100:raise ValueError('عنوان نوع ارتباط نامعتبر است.')
        return x.strip()
    def kinds(k):
        x=d.get(k,[])
        if not isinstance(x,list) or len(x)>len(KINDS|SEMANTICS) or any(t not in KINDS|SEMANTICS for t in x):raise ValueError('محدوده نوع نامعتبر است.')
        return sorted(set(x))
    a,b=label('forward'),label('reverse');left,right=kinds('source_types'),kinds('target_types')
    sym=d.get('symmetric',False);pol=d.get('delete_policy','restrict')
    if type(sym) is not bool or pol not in ('restrict','unlink','archive') or sym and (a!=b or left!=right):raise ValueError('نوع متقارن یا سیاست حذف نامعتبر است.')
    key=d.get('id')
    if key:
        t=_type(c,key,True)
        if t['builtin'] or type(d.get('rev')) is not int or d['rev']!=t['rev']:raise ConflictError('نوع رابطه تغییر کرده یا ثابت است.')
        if (sym,left,right)!=(t['symmetric'],t['source_types'],t['target_types']) and c.execute('SELECT 1 FROM rel_edge WHERE type=%s LIMIT 1',(key,)).fetchone():raise ConflictError('محدوده نوع استفاده‌شده قابل تغییر نیست.')
        c.execute('UPDATE rel_type SET forward=%s,reverse=%s,source_types=%s,target_types=%s,"symmetric"=%s,delete_policy=%s,rev=rev+1 WHERE id=%s',(a,b,Jsonb(left),Jsonb(right),sym,pol,key))
    else:
        key=uuid.uuid4().hex;c.execute('INSERT INTO rel_type(id,forward,reverse,source_types,target_types,"symmetric",delete_policy,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',(key,a,b,Jsonb(left),Jsonb(right),sym,pol,res.u['id']))
    return dict(ok=True,id=key)
def normalize(x):
    s=unicodedata.normalize('NFKC',str(x or '')).lower()
    s=s.translate(str.maketrans('يكیىةۀؤإأٱ۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یکییههوااا01234567890123456789'))
    s=''.join(' ' if c in '\u200c\u200d\u200b\ufeff' or c.isspace() else '' if unicodedata.category(c)=='Mn' or c=='ـ' else c for c in s)
    return ' '.join(s.split())
def tokens(q,optional=False):
    if not isinstance(q,str) or len(q)>180:raise ValueError('عبارت جست‌وجو نامعتبر است.')
    terms=normalize(q).split()
    if not terms and not optional:raise ValueError('عبارت جست‌وجو وارد کنید.')
    if len(terms)>12:raise ValueError('حداکثر ۱۲ کلمه.')
    return list(dict.fromkeys(terms))
def _candidate_refs(res,kind=None):
    c=res.c;projects=[p for p in res.projects if res.project_allowed(p)]+['']
    if kind in (None,'project'):
        for p in sorted(res.projects):yield ('project','',p)
    if kind in (None,'user') and res.u['role']!='guest':
        for r in c.execute('SELECT id FROM users WHERE active=1 ORDER BY id'):yield ('user','',str(r['id']))
    if kind in (None,'task','subtask','document','block','sheet','record') or kind in SEMANTICS:
        dbk=[]
        if kind in (None,'task','subtask'):dbk.append('tasks')
        if kind in (None,'document','block'):dbk.append('docs')
        if kind in (None,'sheet','record') or kind in SEMANTICS-{'subtask'}:dbk.append('sheets')
        for r in c.execute("""SELECT kind,id FROM entities WHERE kind=ANY(%s) AND coalesce(payload->>'project','')=ANY(%s)
          ORDER BY kind,position,id""",(dbk,projects)):
            eid=r['id'];k={'tasks':'task','docs':'document','sheets':'sheet'}[r['kind']]
            if kind in (None,k) or (kind=='subtask' and k=='task'):yield (k,'',eid)
            if k=='document' and kind=='block' and res.get(('document','',eid)):
                for b in doc_knowledge.native_blocks(c,eid) or []:
                    if isinstance(b,dict) and isinstance(b.get('id'),str) and ID.fullmatch(b['id']):yield ('block',eid,b['id'])
            if k=='sheet' and (kind in (None,'record') or kind in SEMANTICS-{'subtask'}) and res.get(('sheet','',eid)):
                if kind in SEMANTICS:
                    sem=c.execute('SELECT semantic FROM rel_sheet_kind WHERE sheet=%s',(eid,)).fetchone()
                    if not sem or sem['semantic']!=kind:continue
                for row in c.execute("""SELECT q.row_key FROM sheet_records q WHERE q.sheet=%s AND (%s OR NOT EXISTS(
                  SELECT 1 FROM wb_record m WHERE m.sheet=q.sheet AND m.row_key=q.row_key AND private AND created_by IS DISTINCT FROM %s
                    AND NOT EXISTS(SELECT 1 FROM wb_record_access a WHERE a.sheet=m.sheet AND a.row_key=m.row_key AND a.uid=%s))) ORDER BY q.ordinal,q.row_key""",
                  (eid,res.u['role'] in ADMIN,res.u['id'],res.u['id'])):yield ('record',eid,row['row_key'])
def _doc_searchable(c,i):
    v=c.execute("""SELECT coalesce(e.payload->>'body','') AS body,
      CASE WHEN ((n.rev=s.rev AND s.source='native') OR (n.doc IS NULL AND l.rev=s.rev AND s.source='legacy'))
      AND left(s.content,50000)=coalesce(e.payload->>'body','') THEN s.content ELSE coalesce(e.payload->>'body','') END AS searchable
      FROM entities e LEFT JOIN document_search s ON s.doc=e.id LEFT JOIN native_doc_blocks n ON n.doc=e.id
      LEFT JOIN editor_documents l ON l.doc=e.id WHERE e.kind='docs' AND e.id=%s""",(i,)).fetchone()
    return v['searchable'] if v else ''
def _search_parts(res,r,meta):
    c=res.c;k,s,i=r;out=[('عنوان',meta['title'])]
    if k=='task':
        v=c.execute("SELECT payload->>'body' AS body,payload->>'tags' AS tags FROM entities WHERE kind='tasks' AND id=%s",(i,)).fetchone()
        if v:
            out.extend([('توضیحات',doc_knowledge.clean(v['body'] or '')),('برچسب‌ها',v['tags'] or '')])
    elif k=='document':out.append(('متن سند',_doc_searchable(c,i)))
    elif k=='block':
        b=next((x for x in doc_knowledge.native_blocks(c,s) or [] if x.get('id')==i),None)
        if b:out.append(('متن بلوک',doc_knowledge.block_text(b)))
    elif k=='record':
        v=c.execute('SELECT cells FROM sheet_records WHERE sheet=%s AND row_key=%s',(s,i)).fetchone()
        if v:
            for f in workbook.defs(c,s):
                # Relation/derived/user/attachment fields may reference objects the
                # reader cannot see; search only literal authorized field text.
                if f['type'] in ('relation','lookup','rollup','formula','attachment','image','user') or not res.field_allowed(s,f['id'],meta['project']):continue
                ord_=f['ordinal']-1
                if 0<=ord_<len(v['cells']):
                    x=v['cells'][ord_]
                    if isinstance(x,str):out.append((f['label'],doc_knowledge.clean(x)))
    return out
def search(c,u,q,kind=None,offset=0,limit=40,*,names_only=False):
    if kind not in KINDS|SEMANTICS|{None,''}:raise ValueError('نوع جست‌وجو نامعتبر است.')
    terms=tokens(q,optional=names_only);offset=int(offset);limit=int(limit)
    if offset<0 or offset>100000 or not 1<=limit<=100:raise ValueError('صفحه نامعتبر است.')
    res=Resolver(c,u);results=[];skipped=0
    for r in _candidate_refs(res,kind or None):
        m=res.get(r)
        if not m or kind and kind not in (m['kind'],m['semantic']):continue
        parts=[('عنوان',m['title'])] if names_only else _search_parts(res,r,m)
        norms=[(label,normalize(value)) for label,value in parts]
        joined=' '.join(s for _,s in norms)
        if not all(t in joined for t in terms):continue
        if skipped<offset:skipped+=1;continue
        hit=[]
        for label,s in norms:
            indexes=[s.find(t) for t in terms if t in s]
            if indexes:
                i=min(indexes);hit.append(dict(field=label,snippet=s[max(0,i-55):i+130]))
            if len(hit)>=4:break
        results.append(dict(entity=m,reasons=hit or [dict(field='عنوان',snippet=m['title'])]))
        if len(results)>limit:break
    return dict(items=results[:limit],has_more=len(results)>limit,offset=offset)
def graph(c,u,endpoint,*,depth=2,limit=150,type_ids=None):
    depth=int(depth);limit=int(limit)
    if not 0<=depth<=5 or not 1<=limit<=300:raise ValueError('عمق یا اندازه نمودار نامعتبر است.')
    if type_ids is not None:
        if not isinstance(type_ids,list) or len(type_ids)>50:raise ValueError('فیلتر نامعتبر است.')
        type_ids=[ident(x) for x in type_ids]
    res=Resolver(c,u);r=ref(endpoint);root=res.need(r)
    q=deque([(r,0)]);nodes={r:dict(root,depth=0)};edges={};truncated=False
    while q:
        current,level=q.popleft()
        if level>=depth:continue
        for e in _adj(c,current,type_ids=type_ids):
            if e['id'] in edges:continue
            visible=_visibility(res,e)
            if not visible:continue
            a,b=endpoints(e);peer=b if a==current else a
            if peer not in nodes:
                if len(nodes)>=limit:truncated=True;continue
                m=visible[1] if a==current else visible[0];nodes[peer]=dict(m,depth=level+1);q.append((peer,level+1))
            if len(edges)>=2000:truncated=True;continue
            edges[e['id']]=dict(id=e['id'],type=e['type'],source=obj(a),target=obj(b),forward=e['forward'],reverse=e['reverse'],native=e['native'])
    return dict(root=obj(r),nodes=list(nodes.values()),edges=list(edges.values()),truncated=truncated)
def impact(c,u,endpoint):
    res=Resolver(c,u)
    if isinstance(endpoint,dict) and endpoint.get('kind')=='folder':
        if set(endpoint)-{'kind','id','scope'} or endpoint.get('scope') not in ('',None):raise ValueError('محدوده نامعتبر است.')
        if res.u['role'] not in doc_tree.DELETE_ROLES:raise PermissionError()
        fid=ident(endpoint.get('id'))
        # Match canonical folder archive/trash scope; never accept arbitrary descendant IDs.
        allowed={p for p in doc_tree._allowed(c,res.u) if res.project_allowed(p)}
        nodes=doc_tree._load(c,allowed);folder=nodes.get(fid)
        if not folder or folder['kind']!='folder':raise PermissionError()
        if folder['project']:res.need(('project','',folder['project']),True,True)
        children={}
        for n in nodes.values():children.setdefault(n['parent'],[]).append(n['id'])
        stack=[fid];visited=set();refs=[]
        while stack:
            i=stack.pop()
            if i in visited:continue
            visited.add(i);n=nodes[i]
            if n['kind']=='document':refs.extend(child_refs(c,dict(kind='document',id=i)))
            stack.extend(children.get(i,[]))
    else:
        r=ref(endpoint);res.need(r,True,True);refs=child_refs(c,endpoint)
    items=[];seen=set()
    for x in refs:
        for e in _adj(c,x):
            if e['id'] in seen:continue
            seen.add(e['id'])
            shown=_pack(res,e,x,True)
            if shown:items.append(dict(relation=shown,policy=e['delete_policy']))
    return dict(items=items,visible_count=len(items))
def prepare_delete(c,u,endpoint,*,archive=False):
    """Call in same transaction immediately BEFORE canonical deletion/archive.
    No counts of invisible links. Native links remain source-of-truth.
    """
    _write_lock(c);res=Resolver(c,u);r=ref(endpoint);res.need(r,True,True)
    rows=list(_adj(c,r))
    if not archive and any(not e['native'] and e['delete_policy']=='restrict' for e in rows):
        raise ConflictError('حذف مجاز نیست؛ ابتدا وابستگی‌های محدودکننده را بررسی کنید.')
    for e in rows:
        if e['native']:continue
        state='archived' if archive or e['delete_policy']=='archive' else 'unlinked'
        after=c.execute('UPDATE rel_edge SET state=%s,rev=rev+1,changed=now() WHERE id=%s RETURNING *',(state,e['id'])).fetchone()
        _event(c,e['id'],'endpoint_archive' if archive else 'endpoint_delete',res.u['id'],e,after)
    return dict(ok=True)
def restore_orphans(c,u,endpoint):
    """After canonical restore report only visible, eligible archived links.
    Caller may explicitly restore each by action; never auto-link a reused ID.
    """
    res=Resolver(c,u);r=ref(endpoint);res.need(r,True)
    out=[]
    for e in _adj(c,r,True):
        if e['state']=='archived' and not e['native'] and _visibility(res,e,True):
            p=_pack(res,e,r)
            if p:out.append(p)
    return dict(items=out)
def native_snapshot(c):
    """Read only authoritative existing links, never mutate old fields/cells."""
    entities={}
    for e in c.execute("""SELECT kind,id,payload-'rows'-'rowIds' AS payload FROM entities
      WHERE kind IN ('tasks','docs','sheets')"""):
        k={'tasks':'task','docs':'document','sheets':'sheet'}[e['kind']]
        entities[(k,'',e['id'])]=e['payload']
    projects={str(e['id']):e for e in c.execute('SELECT id,created_by FROM projects')}
    users={str(e['id']) for e in c.execute('SELECT id FROM users')}
    records={(r['sheet'],r['row_key']) for r in c.execute('SELECT sheet,row_key FROM sheet_records')}
    blocks=set()
    for r in c.execute('SELECT doc,blocks FROM native_doc_blocks'):
        for b in r['blocks'] or []:
            if isinstance(b,dict) and isinstance(b.get('id'),str) and ID.fullmatch(b['id']):blocks.add((r['doc'],b['id']))
    def exists(r):
        k,s,i=r
        return r in entities or k=='project' and i in projects or k=='user' and i in users or k=='record' and (s,i) in records or k=='block' and (s,i) in blocks
    def proj(r):
        k,s,i=r
        if k=='project':return i
        if k=='user':return ''
        p=entities.get(('sheet' if k=='record' else 'document','',s),{}) if k in ('record','block') else entities.get(r,{})
        return str(p.get('project') or '')
    out={}
    def add(t,a,b,origin,creator=None,created=None,desc=''):
        try:a=ref(obj(a));b=ref(obj(b))
        except ValueError:return
        if a==b or not exists(a) or not exists(b):return
        if BUILTINS[t][2] and b<a:a,b=b,a
        key=_stable(t,a,b)
        if key in out:
            origins=set(out[key]['origin'].split('|'));origins.add(origin);out[key]['origin']='|'.join(sorted(origins))[:2000];return
        stamp=datetime.datetime.fromtimestamp(created,datetime.timezone.utc) if isinstance(created,(int,float)) and 0<created<4102444800 else created if isinstance(created,datetime.datetime) else None
        out[key]=dict(id=key,type=t,a=a,b=b,source_project=proj(a),target_project=proj(b),origin=origin,creator=creator,created=stamp,description=desc)
    for r,p in entities.items():
        project=str(p.get('project') or '')
        if project:add('native_project',r,('project','',project),'entity.project')
        if r[0]=='task':
            for key,kind,t in [('doc','document','native_document'),('sheet','sheet','native_sheet'),('uid','user','native_assignee')]:
                if p.get(key):add(t,r,(kind,'',str(p[key])),'task.'+key)
    for r in c.execute('SELECT task,parent,created_by,created_at FROM simba_task_meta WHERE NOT deleted AND parent IS NOT NULL'):
        add('native_parent',('task','',r['task']),('task','',r['parent']),'task.parent',r['created_by'],r['created_at'])
    for r in c.execute('SELECT source,target,kind,created_by,created_at FROM simba_task_relations'):
        add('native_block' if r['kind']=='blocks' else 'native_related',('task','',r['source']),('task','',r['target']),'task.relation',r['created_by'],r['created_at'])
    for r in c.execute('SELECT id,source,target,kind,lag_days,created_by,created_at FROM simba_task_temporal'):
        if r['kind'] in ('fs','ss','ff','sf'):add('native_'+r['kind'],('task','',r['source']),('task','',r['target']),'task.temporal:'+r['id'],r['created_by'],r['created_at'],f"فاصله زمانی: {r['lag_days']} روز")
    for r in c.execute('SELECT task,uid,kind,added_by,added_at FROM simba_task_people'):
        add('native_collaborator' if r['kind']=='collaborator' else 'native_follower',('task','',r['task']),('user','',str(r['uid'])),'task.people',r['added_by'],r['added_at'])
    for r in c.execute("SELECT id,parent,created_by,created_at FROM simba_doc_tree WHERE kind='document' AND parent IS NOT NULL"):
        add('native_document_parent',('document','',r['id']),('document','',r['parent']),'doc.parent',r['created_by'],r['created_at'])
    for f in c.execute("""SELECT w.sheet,w.field,w.settings,s.ordinal FROM wb_field w JOIN sheet_fields s ON s.sheet=w.sheet AND s.field_key=w.field WHERE w.type='relation'"""):
        target=f['settings'].get('target_sheet') or f['settings'].get('sheet')
        if not isinstance(target,str):continue
        for r in c.execute('SELECT row_key,cells->>%s AS value FROM sheet_records WHERE sheet=%s',(f['ordinal']-1,f['sheet'])):
            try:ids=workbook.relation_ids(r['value'])
            except ValueError:continue # canonical malformed legacy values remain untouched
            for rid in ids:
                add('native_record',('record',f['sheet'],r['row_key']),('record',target,rid),'workbook.field:'+f['field'])
    if 'native_member' in BUILTINS:
        for r in c.execute('SELECT project,uid FROM project_members'):
            add('native_member',('project','',str(r['project'])),('user','',str(r['uid'])),'project.member')
        for p,r in projects.items():
            if r.get('created_by'):add('native_creator',('project','',p),('user','',str(r['created_by'])),'project.creator',r['created_by'])
    if 'native_embed' in BUILTINS:
        for r in c.execute('SELECT doc,blocks FROM native_doc_blocks'):
            for b in r['blocks'] or []:
                if isinstance(b,dict) and b.get('type')=='embeddedSheet' and isinstance(b.get('data'),dict):
                    sid=b['data'].get('sheet')
                    if isinstance(sid,str) and isinstance(b.get('id'),str):add('native_embed',('block',r['doc'],b['id']),('sheet','',sid),'doc.embed')
    return out
def migrate_native(c,locked=False):
    """Idempotent projection migration. Native source remains authoritative.
    Call at release and after canonical changes which alter native links.
    No commit, no modification of canonical data, no user-triggered notifications.
    """
    if not locked:_write_lock(c);ensure(c)
    snapshot=native_snapshot(c)
    old={e['id']:e for e in c.execute('SELECT * FROM rel_edge WHERE native')}
    added=updated=archived=0
    for eid,e in snapshot.items():
        prior=old.get(eid)
        if not prior:
            c.execute("""INSERT INTO rel_edge(id,type,source_kind,source_scope,source_id,target_kind,target_scope,target_id,
             source_project,target_project,creator,created,description,native,origin) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
             coalesce(%s,now()),%s,true,%s)""",(eid,e['type'],*e['a'],*e['b'],e['source_project'],e['target_project'],e['creator'],e['created'],e['description'],e['origin']))
            added+=1
        elif prior['origin']!=e['origin'] or prior['description']!=e['description'] or prior['state']!='active':
            # Retain original project scope; re-projection never widens old link ACL.
            c.execute("UPDATE rel_edge SET origin=%s,description=%s,state='active',rev=rev+1,changed=now() WHERE id=%s",(e['origin'],e['description'],eid));updated+=1
    for eid,e in old.items():
        if eid not in snapshot and e['state']=='active':
            c.execute("UPDATE rel_edge SET state='archived',rev=rev+1,changed=now() WHERE id=%s",(eid,));archived+=1
    return dict(added=added,updated=updated,archived=archived,active_native=len(snapshot))
def child_refs(c,endpoint):
    r=ref(endpoint);out=[r]
    if r[0]=='sheet':
        out.extend(('record',r[2],x['row_key']) for x in c.execute('SELECT row_key FROM sheet_records WHERE sheet=%s',(r[2],)))
    if r[0]=='document':
        out.extend(('block',r[2],b['id']) for b in doc_knowledge.native_blocks(c,r[2]) or [] if isinstance(b,dict) and isinstance(b.get('id'),str) and ID.fullmatch(b['id']))
    if r[0]=='project':
        for e in c.execute("SELECT kind,id FROM entities WHERE coalesce(payload->>'project','')=%s",(r[2],)):
            k={'tasks':'task','docs':'document','sheets':'sheet'}.get(e['kind'])
            if k:out.extend(child_refs(c,dict(kind=k,id=e['id'])))
    return out
def prepare_delete_tree(c,u,endpoint,*,archive=False):
    """Parent deletion includes contained records/blocks, even private children.
    Parent ACL is verified. Hidden children are never returned or counted.
    """
    _write_lock(c);res=Resolver(c,u);r=ref(endpoint);res.need(r,True,True)
    rows={e['id']:e for x in child_refs(c,endpoint) for e in _adj(c,x)}
    if not archive and any(not e['native'] and e['delete_policy']=='restrict' for e in rows.values()):
        raise ConflictError('حذف مجاز نیست؛ ابتدا وابستگی‌های محدودکننده را بررسی کنید.')
    for e in rows.values():
        if e['native']:continue
        state='archived' if archive or e['delete_policy']=='archive' else 'unlinked'
        after=c.execute('UPDATE rel_edge SET state=%s,rev=rev+1,changed=now() WHERE id=%s RETURNING *',(state,e['id'])).fetchone()
        _event(c,e['id'],'endpoint_archive' if archive else 'endpoint_delete',res.u['id'],e,after)
    return dict(ok=True)
