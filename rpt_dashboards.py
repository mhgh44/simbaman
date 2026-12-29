"""Named reports/dashboards with explicit per-recipient ACL and optimistic revisions."""
import uuid,json,datetime
from psycopg.types.json import Jsonb
import rpt_sources as src,rpt_query as qry,user_access as ua
def req(ok,*args):
    if not ok:raise ValueError('تعریف گزارش یا داشبورد نامعتبر است.')
def name(v):
    req(isinstance(v,str) and 0<len(v.strip())<=120);return v.strip()
def ensure(c):
    c.execute("""
    CREATE TABLE IF NOT EXISTS rpt_reports(
       id text PRIMARY KEY,owner bigint NOT NULL,project text NOT NULL DEFAULT '',
       title text NOT NULL,spec jsonb NOT NULL,shared jsonb NOT NULL DEFAULT '[]',rev bigint NOT NULL DEFAULT 1,
       archived boolean NOT NULL DEFAULT false,changed timestamptz NOT NULL DEFAULT now());
    CREATE TABLE IF NOT EXISTS rpt_dashboards(
       id text PRIMARY KEY,owner bigint NOT NULL,project text NOT NULL DEFAULT '',title text NOT NULL,
       widgets jsonb NOT NULL DEFAULT '[]',common jsonb NOT NULL DEFAULT '{}',shared jsonb NOT NULL DEFAULT '[]',
       rev bigint NOT NULL DEFAULT 1,archived boolean NOT NULL DEFAULT false,changed timestamptz NOT NULL DEFAULT now());
    CREATE INDEX IF NOT EXISTS rpt_report_owner ON rpt_reports(owner,archived,changed DESC);
    CREATE INDEX IF NOT EXISTS rpt_dashboard_owner ON rpt_dashboards(owner,archived,changed DESC);
    """)
def _get(c,u,id_,kind,action='view',archived=False):
    req(kind in ('report','dashboard'));req(action in ('view','edit','share','delete','restore','export'))
    s=src.Scope(c,u,'export' if action=='export' else 'view')
    table='rpt_reports' if kind=='report' else 'rpt_dashboards'
    r=c.execute('SELECT * FROM '+table+' WHERE id=%s',(ua.key(id_),)).fetchone()
    if not r or r['archived'] and not archived:raise PermissionError()
    own=r['owner']==s.u['id']
    if not own and (action not in ('view','export') or s.u['id'] not in r['shared']):raise PermissionError()
    if not s.project(r['project']) or not s.policy.allows(kind,r['id'],action,project=r['project']):raise PermissionError()
    return dict(r)
def get_report(c,u,id_,action='view'):
    r=_get(c,u,id_,'report',action)
    s=src.Scope(c,u,'export' if action=='export' else 'view')
    qry.checked(s,r['spec'])
    return {k:r[k] for k in ('id','title','spec','owner','project','shared','rev','archived')}
def check_share(c,u,kind,r,ids):
    req(isinstance(ids,list) and len(ids)<=50 and len(set(ids))==len(ids) and all(type(i) is int and i>0 for i in ids))
    _get(c,u,r['id'],kind,'share',archived=True)
    for uid in ids:
        if uid==r['owner']:continue
        s=src.Scope(c,uid)
        if not s.project(r['project']) or not s.policy.allows(kind,r['id'],'view',project=r['project']):raise PermissionError()
        if kind=='report':qry.checked(s,r['spec'])
    return sorted(set(ids)-{r['owner']})
def report_save(c,u,d):
    s=src.Scope(c,u);spec=d['spec'];qry.checked(s,spec)
    title=name(d['title']);p=spec.get('project') or ''
    rid=d.get('id')
    if rid:
        r=_get(c,u,rid,'report','edit',archived=True);req(r['rev']==d.get('rev') and r['project']==p and not r['archived'])
        # Existing recipients must still see the configured source/fields.
        for uid in r['shared']:
            try:qry.checked(src.Scope(c,uid),spec)
            except (PermissionError,ValueError):raise PermissionError('ابتدا اشتراک نامعتبر را اصلاح کنید.')
        changed=c.execute('UPDATE rpt_reports SET title=%s,spec=%s,rev=rev+1,changed=now() WHERE id=%s AND rev=%s RETURNING rev',(title,Jsonb(spec),rid,r['rev'])).fetchone();req(changed)
        return {'id':rid,'rev':changed['rev']}
    rid=uuid.uuid4().hex
    if not s.policy.allows('report',rid,'create',project=p):raise PermissionError()
    req(c.execute('SELECT count(*) n FROM rpt_reports WHERE owner=%s',(s.u['id'],)).fetchone()['n']<200)
    c.execute('INSERT INTO rpt_reports(id,owner,project,title,spec) VALUES(%s,%s,%s,%s,%s)',(rid,s.u['id'],p,title,Jsonb(spec)))
    return {'id':rid,'rev':1}
def common_check(s,x):
    req(isinstance(x,dict) and set(x)<={'project','from','to'})
    if x.get('project'):req(isinstance(x['project'],str) and x['project'].isdigit());s.require_project(x['project'])
    if x.get('from') or x.get('to'):
        req(set(x)>={'from','to'} and qry.val(x['from'],'date') and qry.val(x['to'],'date') and x['from']<=x['to'])
    return x
def widgets_check(c,u,widgets):
    req(isinstance(widgets,list) and len(widgets)<=24);out=[];seen=set();areas=set()
    for w in widgets:
        req(isinstance(w,dict) and set(w)=={'id','report','x','y','w','h'})
        wid=ua.key(w['id']);req(wid not in seen);seen.add(wid)
        get_report(c,u,w['report'])
        x,y,a,b=(w[k] for k in ('x','y','w','h'))
        req(all(type(v) is int for v in (x,y,a,b)) and 0<=x<12 and 0<=y<=200 and 1<=a<=12 and 1<=b<=12 and x+a<=12)
        cells={(i,j) for i in range(x,x+a) for j in range(y,y+b)};req(not cells&areas,'چیدمان ویجت‌ها هم‌پوشانی دارد.');areas|=cells
        out.append(dict(w))
    return out
def dashboard_save(c,u,d):
    s=src.Scope(c,u);title=name(d['title']);p=d.get('project') or '';s.require_project(p)
    common=common_check(s,d.get('common',{}));widgets=widgets_check(c,u,d.get('widgets',[]));did=d.get('id')
    if did:
        r=_get(c,u,did,'dashboard','edit',archived=True);req(r['rev']==d.get('rev') and r['project']==p and not r['archived'])
        result=c.execute('UPDATE rpt_dashboards SET title=%s,widgets=%s,common=%s,rev=rev+1,changed=now() WHERE id=%s AND rev=%s RETURNING rev',(title,Jsonb(widgets),Jsonb(common),did,r['rev'])).fetchone();req(result)
        return {'id':did,'rev':result['rev']}
    did=uuid.uuid4().hex;req(c.execute('SELECT count(*) n FROM rpt_dashboards WHERE owner=%s',(s.u['id'],)).fetchone()['n']<50)
    if not s.policy.allows('dashboard',did,'create',project=p):raise PermissionError()
    c.execute('INSERT INTO rpt_dashboards(id,owner,project,title,widgets,common) VALUES(%s,%s,%s,%s,%s,%s)',(did,s.u['id'],p,title,Jsonb(widgets),Jsonb(common)))
    return {'id':did,'rev':1}
def control(c,u,d):
    kind=d.get('kind');req(kind in ('report','dashboard'));table='rpt_reports' if kind=='report' else 'rpt_dashboards';op=d['op'];id_=d['id']
    r=_get(c,u,id_,kind,'share' if op=='share' else 'delete' if op=='archive' else 'restore' if op=='restore' else 'view',archived=True)
    if op=='clone':
        if kind=='report':return report_save(c,u,{'title':r['title'][:110]+' (کپی)','spec':get_report(c,u,id_)['spec']})
        widgets=[]
        for w in r['widgets']:
            try:get_report(c,u,w['report']);widgets.append(w)
            except (PermissionError,ValueError):continue
        return dashboard_save(c,u,{'title':r['title'][:110]+' (کپی)','project':r['project'],'widgets':widgets,'common':r['common']})
    req(r['rev']==d.get('rev'))
    if op=='share':
        ids=check_share(c,u,kind,r,d['shared'])
        out=c.execute('UPDATE '+table+' SET shared=%s,rev=rev+1,changed=now() WHERE id=%s AND rev=%s RETURNING rev',(Jsonb(ids),id_,r['rev'])).fetchone();req(out)
    elif op in ('archive','restore'):
        out=c.execute('UPDATE '+table+' SET archived=%s,rev=rev+1,changed=now() WHERE id=%s AND rev=%s RETURNING rev',(op=='archive',id_,r['rev'])).fetchone();req(out)
    else:raise ValueError()
    return {'id':id_,'rev':out['rev']}
def list_all(c,u):
    s=src.Scope(c,u);uid=s.u['id'];reports=[];dashboards=[]
    for r in c.execute("SELECT id,archived FROM rpt_reports WHERE owner=%s OR shared @> %s ORDER BY changed DESC LIMIT 200",(uid,Jsonb([uid]))):
        try:
            x=_get(c,u,r['id'],'report','view',archived=True)
            if x['archived'] and x['owner']!=uid:continue
        except (ValueError,PermissionError):continue
        invalid=False
        try:
            if not x['archived']:qry.checked(s,x['spec'])
        except (ValueError,PermissionError):
            if x['owner']!=uid:continue
            invalid=True
        row={k:x[k] for k in ('id','title','owner','project','rev','archived')}
        if invalid:row['invalid']=True
        elif x['owner']==uid:row.update(spec=x['spec'],shared=x['shared'])
        reports.append(row)
    for r in c.execute("SELECT id FROM rpt_dashboards WHERE owner=%s OR shared @> %s ORDER BY changed DESC LIMIT 100",(uid,Jsonb([uid]))):
        try:x=_get(c,u,r['id'],'dashboard','view',archived=True)
        except (ValueError,PermissionError):continue
        if x['archived'] and x['owner']!=uid:continue
        ws=[]
        for w in x['widgets']:
            try:get_report(c,u,w['report']);ws.append(w)
            except (ValueError,PermissionError):continue
        row={k:x[k] for k in ('id','title','owner','project','rev','archived','common')};row['widgets']=ws
        if x['owner']==uid:row['shared']=x['shared']
        dashboards.append(row)
    result=src.metadata(s);result.update(reports=reports,dashboards=dashboards,uid=uid,can_create=s.policy.allows('report','new','create'),can_share=s.policy.allows('report','new','share'))
    if result['can_share']:result['people']=[dict(id=x['id'],name=x['name']) for x in c.execute('SELECT id,name FROM users WHERE active=1 ORDER BY name')]
    else:result['people']=[]
    return result
def saved_spec(c,u,rid,action='view',dashboard=None,common=None):
    r=get_report(c,u,rid,action);spec=dict(r['spec'])
    if dashboard:
        d=_get(c,u,dashboard,'dashboard',action)
        if rid not in {w['report'] for w in d['widgets']}:raise PermissionError()
        common=d['common'] if common is None else common
    if common:
        s=src.Scope(c,u,action);common_check(s,common)
        if common.get('project'):
            if spec.get('project') and spec['project']!=common['project']:raise ValueError('فیلتر پروژه با این گزارش سازگار نیست.')
            spec['project']=common['project']
        if common.get('from'):
            fields=src.source_fields(s,spec['source'],spec.get('sheet'))
            existing=spec.get('period');field=existing['field'] if existing else src.DATES.get(spec['source']) or next((k for k,v in fields.items() if v[1]=='date'),None)
            if not field:raise ValueError('این گزارش فیلد تاریخ ندارد.')
            lo=max(common['from'],existing['from']) if existing else common['from'];hi=min(common['to'],existing['to']) if existing else common['to']
            if lo>hi:raise ValueError('بازه مشترک با بازه گزارش هم‌پوشانی ندارد.')
            spec['period']={'field':field,'from':lo,'to':hi}
    qry.checked(src.Scope(c,u,action),spec)
    return r,spec

def field_impact(c,u,sid,fid):
    s=src.Scope(c,u);_,fields,_=src.sheet_fields(s,sid)
    req(fid in fields and fid!='id')
    count=0
    for r in c.execute("SELECT id FROM rpt_reports WHERE NOT archived AND spec->>'sheet'=%s AND (owner=%s OR shared @> %s) LIMIT 201",(sid,s.u['id'],Jsonb([s.u['id']]))):
        try:report=get_report(c,u,r['id'])
        except (PermissionError,ValueError):continue
        spec=report['spec'];refs=set(spec.get('columns',[])+spec.get('group',[]))
        refs.update(x.get('field') for x in spec.get('metrics',[])+spec.get('filters',[]))
        refs.add((spec.get('period') or {}).get('field'));refs.add((spec.get('sort') or {}).get('field'))
        count+=fid in refs
    return {'count':count}

def dashboard_template(c,u,d):
    import rpt_templates as tpl
    req(set(d)<={'op','template','title','project','tag','sheet','field'})
    key=d.get('template');req(key in tpl.DASH_NAMES)
    s=src.Scope(c,u);p=d.get('project') or '';s.require_project(p)
    title=name(d.get('title') or tpl.DASH_NAMES[key][0])
    tag=d.get('tag');sheet=d.get('sheet');field=d.get('field')
    if key=='bugs':
        req(bool(sheet)==bool(field))
        if sheet:
            sheet_project,fields,_=src.sheet_fields(s,sheet)
            req(field!='id' and field in fields)
            req(not p or p==sheet_project)
    else:req(not sheet and not field)
    pack=tpl.dashboard_pack(key,tag,sheet,field)
    widgets=[]
    # Atomic group: no orphan reports if quota, schema or permission check fails.
    with c.transaction():
        for i,(label,spec) in enumerate(pack):
            if p:spec=dict(spec,project=p)
            r=report_save(c,u,{'title':(title+' · '+label)[:120],'spec':spec})
            widgets.append({'id':uuid.uuid4().hex,'report':r['id'],'x':(i%2)*6,'y':(i//2)*4,'w':6 if i+1<len(pack) or i%2 else 12,'h':4})
        result=dashboard_save(c,u,{'title':title,'project':p,'widgets':widgets,'common':{'project':p} if p else {}})
    result.update(template=key,widgets=len(widgets),needs_sheet=key=='bugs' and not sheet)
    return result
