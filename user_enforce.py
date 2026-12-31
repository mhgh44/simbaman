"""Granular policy enforcement for audited routes.

Existing native authorization stays a hard ceiling. Until every module has a
safe projection and mutation hook, an affected non-owner is denied on an
unaudited HTTP endpoint, rather than receiving raw or aggregate data.
"""
import user_access as ua
from urllib.parse import parse_qs,urlsplit
from psycopg.types.json import Jsonb
SIMPLE={'text','long_text','rich_text','number','currency','percent','percentage','date','datetime','date_time','checkbox','single_select','multi_select','multiple_select','email','phone','url','rating','duration','user'}
def engaged(c,u):
    a=ua.actor(c,u)
    if a['role']=='owner':return False
    if not c.execute("SELECT to_regclass('simba_access_rule') present").fetchone()['present']:return False
    if c.execute('SELECT 1 FROM simba_access_role_user WHERE uid=%s',(a['id'],)).fetchone():return True
    if c.execute('SELECT 1 FROM simba_access_scope WHERE restricted LIMIT 1').fetchone():return True
    gs=list(ua.groups(c,a['id']))
    return bool(c.execute("""SELECT 1 FROM simba_access_rule WHERE effect='deny' AND
        ((subject_kind='user' AND subject=%s) OR (subject_kind='role' AND subject=%s)
         OR (subject_kind='group' AND subject=ANY(%s))) LIMIT 1""",(str(a['id']),a['role'],gs)).fetchone())
def project(c,u,pid,action='view'):
    if not ua.native_project_allowed(c,u,pid):return False
    return ua.allowed(c,u,'project',str(pid),action,base_allowed=True) if pid not in (None,'') else ua.allowed(c,u,'workspace','workspace',action,base_allowed=True)
def _task_parents(c,tid,p):
    seen={tid};out=[];cur=tid
    for _ in range(128):
        r=c.execute('SELECT parent,project FROM simba_task_meta WHERE task=%s AND NOT deleted',(cur,)).fetchone()
        if not r or not r['parent']:return out
        if r['project']!=p or r['parent'] in seen:raise PermissionError('نامعتبر')
        parent=r['parent'];seen.add(parent);out.append(('task',parent));cur=parent
    raise PermissionError('نامعتبر')
def task_payload(c,u,t,action='view'):
    p=str(t.get('project') or '');tid=t['id'];a=ua.actor(c,u)
    if a['role']=='guest':
        if action!='view' or t.get('uid')!=a['id'] or p and not c.execute('SELECT 1 FROM projects WHERE id=%s AND NOT restricted',(int(p),)).fetchone():return False
    elif not ua.native_project_allowed(c,a,p):return False
    if not engaged(c,a):return action in ua.CEILING[a['role']]
    parents=_task_parents(c,tid,p)
    if not ua.allowed(c,a,'task',tid,action,project=p,parents=parents,base_allowed=True):return False
    if parents and not ua.allowed(c,a,'subtask',tid,action,project=p,parents=parents+[('task',tid)],base_allowed=True):return False
    return True
def task(c,u,tid,action='view'):
    row=c.execute("SELECT payload FROM entities WHERE kind='tasks' AND id=%s",(ua.key(tid),)).fetchone()
    return bool(row and task_payload(c,u,row['payload'],action))
def _doc_parents(c,id_,p):
    seen={id_};out=[];cur=id_
    for _ in range(128):
        r=c.execute('SELECT parent,project FROM simba_doc_tree WHERE id=%s',(cur,)).fetchone()
        if not r or not r['parent']:return out
        if r['project']!=p or r['parent'] in seen:raise PermissionError('نامعتبر')
        parent=r['parent'];seen.add(parent)
        node=c.execute('SELECT id,kind,project FROM simba_doc_tree WHERE id=%s',(parent,)).fetchone()
        if not node or node['project']!=p:raise PermissionError('نامعتبر')
        out.append(('folder' if node['kind']=='folder' else 'doc',parent));cur=parent
    raise PermissionError('نامعتبر')
def document(c,u,id_,action='view',kind='doc'):
    a=ua.actor(c,u)
    if a['role']=='guest':return False
    if kind=='folder':r=c.execute("SELECT project FROM simba_doc_tree WHERE kind='folder' AND id=%s",(ua.key(id_),)).fetchone()
    else:r=c.execute("SELECT coalesce(payload->>'project','') project FROM entities WHERE kind='docs' AND id=%s",(ua.key(id_),)).fetchone()
    if not r or not ua.native_project_allowed(c,a,r['project']):return False
    if not engaged(c,a):return action in ua.CEILING[a['role']]
    return ua.allowed(c,a,kind,id_,action,project=r['project'],parents=_doc_parents(c,id_,r['project']),base_allowed=True)
def sheet_project(c,sid):
    r=c.execute("SELECT coalesce(payload->>'project','') project FROM entities WHERE kind='sheets' AND id=%s",(ua.key(sid),)).fetchone()
    if not r:raise PermissionError('کاربرگ در دسترس نیست.')
    return r['project']
def sheet(c,u,sid,action='view'):
    p=sheet_project(c,sid)
    if not ua.native_project_allowed(c,u,p):return False
    return ua.allowed(c,u,'sheet',sid,action,project=p,base_allowed=True)
def record(c,u,sid,rid,action='view',native=True):
    if not native or not sheet(c,u,sid,'view'):return False
    return ua.allowed(c,u,'record',rid,action,project=sheet_project(c,sid),sheet=sid,base_allowed=True)
def column(c,u,sid,fid,action='view'):
    if not sheet(c,u,sid,'view'):return False
    if engaged(c,u):
        f=c.execute("""SELECT coalesce(w.type,s.field_type,'text') type FROM sheet_fields s LEFT JOIN wb_field w ON w.sheet=s.sheet AND w.field=s.field_key WHERE s.sheet=%s AND s.field_key=%s""",(sid,fid)).fetchone()
        if not f or f['type'] not in SIMPLE:return False
    return ua.allowed(c,u,'column',fid,action,project=sheet_project(c,sid),sheet=sid,base_allowed=True)
def attachment(c,u,id_,action='download',task_id=None,doc=None,sid=None):
    if task_id is not None:
        if not task(c,u,task_id,'view'):return False
        r=c.execute("SELECT coalesce(payload->>'project','') project FROM entities WHERE kind='tasks' AND id=%s",(task_id,)).fetchone()
        return ua.allowed(c,u,'attachment',task_id+':'+id_,action,project=r['project'],parents=[('task',task_id)],base_allowed=True)
    if doc is not None:
        if not document(c,u,doc):return False
        r=c.execute("SELECT coalesce(payload->>'project','') project FROM entities WHERE kind='docs' AND id=%s",(doc,)).fetchone()
        return ua.allowed(c,u,'attachment',id_,action,project=r['project'],document=doc,base_allowed=True)
    if sid is not None:
        if not sheet(c,u,sid):return False
        return ua.allowed(c,u,'attachment',sid+':'+id_,action,project=sheet_project(c,sid),sheet=sid,base_allowed=True)
    return False
def need(ok):
    if not ok:raise PermissionError('دسترسی ندارید.')
def scrub_task(c,u,t):
    t=dict(t)
    for k,fn in (('doc',document),('sheet',sheet)):
        if t.get(k):
            try:ok=fn(c,u,t[k])
            except (PermissionError,ValueError):ok=False
            if not ok:t[k]=''
    return t
def filter_projects(c,u,rows):
    if not engaged(c,u):return rows
    return [r for r in rows if project(c,u,r['id'])]
def filter_workspace(c,u,obj,compact=True):
    if not engaged(c,u):return obj
    import workbook as wb
    out={'tasks':[],'docs':[],'sheets':[]}
    for t in obj['tasks']:
        if task_payload(c,u,t):out['tasks'].append(scrub_task(c,u,t))
    for d in obj['docs']:
        if document(c,u,d['id']):
            # Actual body fetched only from authorized native-doc endpoint.
            out['docs'].append(dict(d,body=''))
    for s in obj['sheets']:
        if not sheet(c,u,s['id']):continue
        fields,visible=safe_rows(c,u,s['id'],wb.defs(c,s['id']))
        rows=[] if compact else [r['values'] for r in visible];ids=[r['id'] for r in visible]
        out['sheets'].append(dict(id=s['id'],title=s['title'],project=s.get('project',''),cols=[x['label'] for x in fields],
           colIds=[x['id'] for x in fields],formats=['text']*len(fields),rows=rows,rowIds=[] if compact else ids,rowCount=len(ids)))
    return out
def project_fields(c,u,sid,fields):
    # Derived values and raw file/relationship references are not exposed in
    # a protected projection until their full source authorization is proven.
    fields_out=[];indices=[]
    for i,f in enumerate(fields):
        if f['type'] not in SIMPLE or not column(c,u,sid,f['id']):continue
        fields_out.append(dict(f,ordinal=len(fields_out)+1));indices.append(i)
    return fields_out,indices
class Policy:
    """Request-snapshot evaluator; caller resolves native object scope first."""
    def __init__(self,c,u):
        self.a=ua.actor(c,u);self.actions=set(ua.CEILING[self.a['role']]);self.rules={};self.restricted=set()
        if self.a['role']=='owner':return
        role=c.execute("""SELECT r.id,r.base_role,r.active,r.actions FROM simba_access_role_user x JOIN simba_access_role r ON r.id=x.role_id WHERE x.uid=%s""",(self.a['id'],)).fetchone()
        if role:self.actions&=set(role['actions']) if role['active'] and role['base_role']==self.a['role'] else set()
        subjects={('user',str(self.a['id'])),('role',self.a['role'])}|{('group',g) for g in ua.groups(c,self.a['id'])}
        if role:subjects.add(('role',role['id']))
        for r in c.execute('SELECT kind,entity,action,subject_kind,subject,effect FROM simba_access_rule'):
            if (r['subject_kind'],r['subject']) in subjects:self.rules.setdefault((r['kind'],r['entity'],r['action']),set()).add(r['effect'])
        self.restricted={(x['kind'],x['entity'],x['action']) for x in c.execute('SELECT kind,entity,action FROM simba_access_scope WHERE restricted')}
    def allows(self,kind,eid,action='view',project=None,sheet=None,document=None,parents=()):
        needed={'view',action}
        if not needed<=self.actions:return False
        if self.a['role']=='owner':return True
        for k,i in ua.scope_keys(kind,eid,project,sheet,document,parents):
            for act in needed:
                key=(k,i,act);effects=self.rules.get(key,set())
                if 'deny' in effects or key in self.restricted and 'allow' not in effects:return False
        return True
def safe_rows(c,u,sid,fields,action='view'):
    p=sheet_project(c,sid);need(ua.native_project_allowed(c,u,p));policy=Policy(c,u)
    need(policy.allows('sheet',sid,action,project=p))
    picks=[i for i,f in enumerate(fields) if f['type'] in SIMPLE and policy.allows('column',f['id'],action,project=p,sheet=sid)]
    projected=[dict(fields[i],ordinal=j+1) for j,i in enumerate(picks)]
    rows=[]
    for scan,r in enumerate(c.execute("""SELECT q.row_key,q.ordinal,q.cells FROM sheet_records q WHERE q.sheet=%s
       AND (%s OR NOT EXISTS(SELECT 1 FROM wb_record m WHERE m.sheet=q.sheet AND m.row_key=q.row_key AND private
        AND created_by IS DISTINCT FROM %s AND NOT EXISTS(SELECT 1 FROM wb_record_access a WHERE a.sheet=m.sheet AND a.row_key=m.row_key AND a.uid=%s)))
       ORDER BY q.ordinal LIMIT 10001""",(sid,policy.a['role'] in ('owner','admin'),policy.a['id'],policy.a['id']))):
        if scan>=10000:raise PermissionError('حد نمایش امن')
        if policy.allows('record',r['row_key'],action,project=p,sheet=sid):rows.append({'id':r['row_key'],'ordinal':r['ordinal'],'values':[r['cells'][i] for i in picks]})
    return projected,rows
def data_page(c,u,sid,fields,p,action='view'):
    import workbook as wb
    import workbook_query as query
    projected,rows=safe_rows(c,u,sid,fields,action)
    # Private projection contains only authorized simple fields and records.
    # Saved views can refer to hidden fields/preferences; omit in protected mode.
    if p.get('view'):raise PermissionError('نمای ذخیره‌شده در حالت دسترسی محدود در دسترس نیست.')
    c.execute('CREATE TEMP TABLE IF NOT EXISTS wb_resolved(sheet text,ordinal integer,cells jsonb,row_key text) ON COMMIT DROP')
    c.execute('TRUNCATE pg_temp.wb_resolved')
    with c.cursor().copy('COPY pg_temp.wb_resolved(sheet,ordinal,cells,row_key) FROM STDIN') as cp:
        for i,r in enumerate(rows):cp.write_row((sid,i+1,Jsonb(r['values']),r['id']))
    out=query.query_rows(c,sid,projected,search=p.get('q',''),filters=wb.parsed(p,'filters',None),sort=wb.parsed(p,'sort',None),group=wb.parsed(p,'groups',None),limit=int(p.get('limit','100')),offset=int(p.get('offset','0')),viewer_id=None,privileged=True,resolved=True)
    return dict(out,fields=projected,views=[],canWrite=False,canDelete=False,restricted=True)
def record_details(c,u,sid,rid,fields):
    projected,rows=safe_rows(c,u,sid,fields)
    row=next((x for x in rows if x['id']==rid),None);need(row is not None)
    # Row-wide legacy history may contain hidden field values. Field history
    # only, after projection; comments/related are withheld pending guarantees.
    safe=[f['id'] for f in projected]
    h=[dict(x) for x in c.execute("SELECT field,actor,changed::text,before_value,after_value FROM wb_history WHERE sheet=%s AND row_key=%s AND field=ANY(%s) ORDER BY id DESC LIMIT 100",(sid,rid,safe))]
    return dict(row=row,fields=projected,values=row['values'],history=h,comments=[],related=[],acl={},restricted=True)
def doc_content(c,u,id_,action='view'):
    if not document(c,u,id_,action):return False
    if not engaged(c,u):return True
    # Native documents can embed data URLs and historical binary blocks. If a
    # policy may hide any attachment in this document, do not export raw bytes.
    policy=Policy(c,u)
    prefix=id_+':'
    return not any(k=='attachment' and i.startswith(prefix) for k,i,_ in policy.restricted|{x for x,v in policy.rules.items() if 'deny' in v})
def route_gate(c,u,path,method,url,d):
    if not engaged(c,u):return
    if path in ("/rpt","/rpt-schedule") and method in ("GET","POST"):return
    q=parse_qs(urlsplit(url).query,keep_blank_values=True);arg=lambda k:q.get(k,[None])[0]
    get=method=='GET'
    if path in ('/user-sessions','/prefs','/profile','/avatar','/push-key'):return
    if get and path in ('/feed','/assignment-targets','/chat-history','/product-help') or method=='POST' and path=='/message':return
    if path=='/notification-settings' or get and path in ('/notification-history','/notification-event','/notification-reminders') or method=='POST' and path in ('/notification-read','/notification-retry','/notification-snooze','/notification-viewed'):return
    if get and path=='/state':return
    if get and path in ('/relations','/relation-types','/relation-search','/relation-graph','/relation-impact'):return
    if path.startswith('/api/v1/'):
        parts=path.split('/')[3:]
        if len(parts)==2 and parts[0]=='tasks':
            if get:need(task(c,u,parts[1]))
            elif d.get('action')=='create':
                new=dict(d.get('patch') or {},id=parts[1]);need(task_payload(c,u,new,'create'))
            elif d.get('action') in ('patch','delete'):
                need(task(c,u,parts[1],'edit' if d['action']=='patch' else 'delete'))
                for action,name in [('status','state'),('assign','uid')]:
                    if name in (d.get('patch') or {}):need(task(c,u,parts[1],action))
            else:need(False)
            return
        if get and len(parts)==3 and parts[0]=='records':need(record(c,u,parts[1],parts[2]));return
        if get and len(parts)==2 and parts[0]=='sheets':need(sheet(c,u,parts[1]));return
        if method=='POST' and len(parts)==4 and parts[0]=='cells':
            sid,rid,fid=parts[1:];need(sheet(c,u,sid,'edit') and record(c,u,sid,rid,'edit') and column(c,u,sid,fid,'edit'));return
        need(False)
    if method=='POST' and path=='/workbook-action' and d.get('action')=='cell_direction':
        sid,rid,fid=d.get('sheet'),d.get('row'),d.get('field');need(sheet(c,u,sid,'edit') and record(c,u,sid,rid,'edit') and column(c,u,sid,fid,'edit'));return
    if get and path in ('/workbook','/workbook-record','/workbook-export'):
        sid=arg('id');act='export' if path=='/workbook-export' else 'view'
        need(sheet(c,u,sid,act))
        if path=='/workbook-record':need(record(c,u,sid,arg('row')))
        return
    if get and path=='/workbook-file':need(attachment(c,u,arg('file'),sid=arg('id')));return
    if path in ('/native-doc','/native-doc-meta','/editor.html','/doc-export','/document-history','/doc-versions'):
        did=arg('id');act='export' if path=='/doc-export' else 'view' if get else 'edit';need(doc_content(c,u,did,act));return
    if path=='/doc-drafts' and get:need(doc_content(c,u,arg('id'),'edit'));return
    if path=='/doc-draft-action' and method=='POST':need(doc_content(c,u,d.get('doc'),'edit'));return
    if path=='/doc-presence' and method=='POST':need(doc_content(c,u,d.get('doc'),'view'));return
    if path=='/doc-version-action':
        op=d.get('op');act='restore' if op=='restore' else 'edit' if op=='name' else 'view';need(doc_content(c,u,d.get('doc'),act));return
    if path=='/doc-tree-action' and method=='POST' and d.get('op') in ('transfer_options','transfer_preview','transfer_commit'):
        need(u['role'] in ('owner','admin'));return
    if path=='/doc-tree' and get:return
    if path=='/doc-search' and method=='POST':return
    if get and path in ('/task-core','/task-filter-meta') or method=='POST' and path=='/task-filter-query':return
    if path=='/task-core-action' and method=='POST':
        # Only single-task status/progress operations reviewed. Edge, people,
        # project and workflow mutations require additional endpoint checks.
        op=d.get('op');need(op=='status_set');need(task(c,u,d.get('id'),'status'));return
    if get and path=='/task-attachment':need(attachment(c,u,arg('file'),task_id=arg('task')));return
    # Aggregate reports, automation, discussion/history, workspace PUT, raw
    # document embeds and all newly added routes require an explicit review.
    raise PermissionError('این عملیات در حالت دسترسی محدود هنوز فعال نیست.')
def safe_feed(c,u):
    """No unscoped server-generated content, counts or history from a denied
    resource is returned to a policy-affected actor; retained in storage."""
    import assistant
    a=ua.actor(c,u);uid=a['id'];notes=[];chat=[];pending=[]
    for r in c.execute("SELECT id,text,ts,seen,viewed_at,status,task FROM events WHERE uid=%s AND side='note' AND task IS NOT NULL AND NOT dismissed ORDER BY id DESC LIMIT 1000",(uid,)):
        if task(c,u,r['task']):notes.append(dict(r))
        if len(notes)>=100:break
    # Account and constant personal action confirmations are safe in this feed.
    import ntf_engine
    for r in c.execute("""SELECT e.id,e.text,e.ts,e.seen,e.viewed_at,e.status,e.task,n.id AS notification_id FROM events e JOIN simba_ntf_event n ON n.legacy_id=e.id AND n.uid=e.uid WHERE e.uid=%s AND e.side='note' AND e.task IS NULL AND NOT e.dismissed AND (n.entity_kind IN ('account','release') OR n.entity_kind='personal' AND (n.dedupe LIKE 'action:reminder:legacy:%%' OR n.dedupe LIKE 'action:meeting-removal:%%')) ORDER BY e.id DESC LIMIT 100""",(uid,)):
        if ntf_engine.event_payload(c,uid,r['notification_id']):notes.append(dict(r))
    notes=ntf_engine.visible_legacy_notes(c,uid,sorted(notes,key=lambda r:r['id'],reverse=True)[:100])
    import protected_assistant as pa
    history=pa.chat_page(c,uid)
    for r in c.execute("SELECT id,text,ts,period,project,task,extra_task FROM reminders WHERE uid=%s ORDER BY ts LIMIT 1000",(uid,)):
        bound=r['task'] or r['extra_task'];ok=task(c,u,bound) if bound else project(c,u,r['project']) if r['project'] is not None else True
        if ok:pending.append({**{k:v for k,v in r.items() if k not in ('task','extra_task')},'personal':not bound})
    bot=c.execute('SELECT bot FROM bale').fetchone();linked=bool(c.execute('SELECT chat FROM links WHERE uid=%s AND chat IS NOT NULL',(uid,)).fetchone())
    return dict(guard_epoch=pa.epoch(c,uid),menu=pa.MENU,ai=False,team_ai=False,bot=bot['bot'] if bot else '',linked=linked,chat=history['messages'],chat_more=history['has_more'],notes=notes,pending=pending,restricted=True)
