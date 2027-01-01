"""Authorized report sources; no user-supplied SQL or private body text."""
import datetime,decimal,json,re
from zoneinfo import ZoneInfo
import user_access as ua,user_enforce as ue
TZ=ZoneInfo('Asia/Tehran')
LIMIT=10000
FIELDS={
 'tasks':{'id':('شناسه','text'),'title':('عنوان','text'),'project':('پروژه','text'),'assignee':('مسئول','text'),'creator':('ثبت‌کننده / سازنده کار','text'),'state':('وضعیت معنایی','text'),'workflow_state':('وضعیت گردش کار','text'),'assignee_id':('شناسه مسئول','text'),'project_id':('شناسه پروژه','text'),'tags':('برچسب','text'),'priority':('اولویت','text'),'created':('ایجاد','date'),'due':('سررسید','date'),'completed':('تکمیل','date'),'estimate_hours':('تخمین ساعت','number'),'actual_hours':('زمان ثبت‌شده ساعت','number'),'done':('تکمیل شده','bool'),'overdue':('عقب‌افتاده','bool'),'no_due':('بدون موعد','bool'),'blocked':('مانع مجاز قابل مشاهده','bool'),'is_subtask':('زیرکار','bool'),'manual_progress':('پیشرفت دستی درصد','number'),'weight':('وزن','number'),'lead_hours':('مدت ثبت تا تکمیل (ساعت)','number'),'cycle_hours':('مدت شروع تا تکمیل (ساعت)','number'),'wait_hours':('زمان انتظار ساعت','number'),'doing_hours':('زمان در حال انجام ساعت','number'),'reopens':('بازگشایی','number'),'on_time':('به‌موقع','bool'),'delay_days':('تأخیر روز','number')},
 'projects':{'id':('شناسه','text'),'title':('پروژه','text'),'created':('ایجاد','date'),'planned_start':('شروع برنامه','date'),'planned_end':('پایان برنامه','date'),'archived':('آرشیو','bool')},
 'time':{'id':('شناسه','text'),'task':('کار','text'),'project':('پروژه','text'),'member':('عضو','text'),'date':('روز ثبت','date'),'hours':('مدت بسته شده ساعت','number')},
 'docs':{'id':('شناسه','text'),'title':('سند','text'),'project':('پروژه','text'),'created':('ایجاد','date'),'status':('وضعیت','text')},
 'relations':{'id':('شناسه','text'),'type':('نوع رابطه','text'),'source':('مبدأ','text'),'target':('مقصد','text'),'project':('پروژه مبدأ','text'),'created':('ایجاد','date')},
 'notifications':{'id':('شناسه','text'),'type':('نوع اعلان شخصی','text'),'created':('ایجاد','date'),'urgent':('فوری','bool')},
 'automation':{'id':('شناسه','text'),'rule':('قانون شخصی','text'),'status':('نتیجه','text'),'created':('ایجاد','date'),'duration':('مدت ساعت','number')},
 'capacity':{'id':('شناسه','text'),'project':('پروژه','text'),'member':('عضو','text'),'sprint':('اسپرینت','text'),'starts':('شروع','date'),'ends':('پایان','date'),'hours':('ظرفیت ساعت','number')},
 'milestones':{'id':('شناسه','text'),'project':('پروژه','text'),'title':('نقطه عطف','text'),'due':('موعد','date'),'done':('تکمیل شده','bool')},
}
LABELS={'tasks':'کارها','projects':'پروژه‌ها','time':'زمان ثبت‌شده','sheet':'کاربرگ','docs':'اسناد','relations':'ارتباطات','notifications':'اعلان‌های شخصی','automation':'اتوماسیون شخصی','capacity':'ظرفیت اسپرینت','milestones':'نقاط عطف'}
DATES={'tasks':'created','projects':'created','time':'date','docs':'created','relations':'created','notifications':'created','automation':'created','capacity':'starts','milestones':'due'}
def req(ok):
    if not ok:raise ValueError('گزارش نامعتبر است.')
def date(v):
    if v is None or v=='':return None
    try:
        if isinstance(v,datetime.datetime):
            t=v if v.tzinfo else v.replace(tzinfo=TZ)
            return t.astimezone(TZ).date().isoformat()
        if isinstance(v,datetime.date):return v.isoformat()
        if type(v) is int:return datetime.datetime.fromtimestamp(v,TZ).date().isoformat() if v>0 else None
        if not isinstance(v,str):return None
        if len(v)==10:return datetime.date.fromisoformat(v).isoformat()
        t=datetime.datetime.fromisoformat(v.replace('Z','+00:00'))
        return date(t)
    except (ValueError,TypeError,OverflowError,OSError):return None
def num(v):
    if v is None:return None
    try:return float(v)
    except (ValueError,TypeError):return None
def bound(rows):
    if len(rows)>LIMIT:raise ValueError('دامنه بیش از ۱۰ هزار رکورد است؛ فیلتر پروژه را محدود کنید.')
    return rows
class Scope:
    def __init__(self,c,u,action='view'):
        self.c=c;self.u=ua.actor(c,u);self.policy=ue.Policy(c,u);self.action=action
        if self.u['role']=='guest' or not self.policy.allows('workspace','workspace',action):raise PermissionError()
        self.projects={}
        for p in c.execute("""SELECT p.* FROM projects p WHERE NOT restricted OR %s IN ('owner','admin') OR EXISTS(SELECT 1 FROM project_members m WHERE project=p.id AND uid=%s)""",(self.u['role'],self.u['id'])):
            if self.policy.allows('project',p['id'],action,project=p['id']):self.projects[str(p['id'])]=dict(p)
        self.people={r['id']:r['name'] for r in c.execute('SELECT id,name FROM users')}
        self.duplicated_people={x for x in self.people.values() if list(self.people.values()).count(x)>1}
        self.duplicate_projects={x['title'] for x in self.projects.values() if sum(y['title']==x['title'] for y in self.projects.values())>1}
    def project(self,p):
        p=str(p or '')
        return (p=='' and self.policy.allows('workspace','workspace',self.action)) or p in self.projects
    def label(self,p):
        title=self.projects.get(str(p or ''),{}).get('title','بدون پروژه')
        return title+' #'+str(p) if title in self.duplicate_projects else title
    def member(self,uid):
        title=self.people.get(uid,'بدون مسئول')
        return title+' #'+str(uid) if title in self.duplicated_people else title
    def require_project(self,p):
        if p and not self.project(p):raise PermissionError()
    def task_acl(self,t,meta):
        p=str(t.get('project') or '');tid=t['id']
        if not self.project(p):return False
        parents=[];seen={tid};cur=tid
        for _ in range(128):
            m=meta.get(cur)
            if not m or not m.get('parent'):break
            par=m['parent']
            if m['project']!=p or par in seen or par not in meta:return False
            seen.add(par);parents.append(('task',par));cur=par
        else:return False
        if not self.policy.allows('task',tid,self.action,project=p,parents=parents):return False
        return not parents or self.policy.allows('subtask',tid,self.action,project=p,parents=parents+[('task',tid)])
def history(events,t,today):
    out=dict(created=None,completed=None,lead_hours=None,cycle_hours=None,wait_hours=None,doing_hours=None,reopens=None,on_time=None,delay_days=None)
    if not events:return out
    p=str(t.get('project') or '')
    # Historical project move or incomplete source: never infer a complete timeline.
    if any(str(e['project_before'] or '') not in ('',p) or str(e['project_after'] or '') not in ('',p) for e in events):return out
    if events[0]['kind']!='task.create':return out
    st=None;due=None;created=events[0]['created'];first=None;last=None;last_due=None;reopens=0;wait=0;doing=0;prev=created
    for e in events:
        at=e['created'];ch=e['changes']
        if st==0:wait+=(at-prev).total_seconds()
        if st==1:doing+=(at-prev).total_seconds()
        prev=at
        if 'due' in ch:due=ch['due'].get('after')
        if 'state' not in ch:continue
        s=ch['state'];n=s.get('after')
        if n not in (0,1,2) or st is not None and s.get('before')!=st:return out
        if st==2 and n!=2:reopens+=1;last=None
        if n==1 and first is None:first=at
        if n==2 and st!=2:last=at;last_due=due
        st=n
    if st!=t.get('state'):return out
    out.update(created=date(created),reopens=reopens)
    if st==2 and last:
        out.update(completed=date(last),lead_hours=(last-created).total_seconds()/3600,cycle_hours=(last-first).total_seconds()/3600 if first and first<=last else None,wait_hours=wait/3600,doing_hours=doing/3600)
        if last_due:
            delta=(datetime.date.fromisoformat(date(last))-datetime.date.fromisoformat(last_due)).days
            out.update(on_time=delta<=0,delay_days=max(0,delta))
    return out
def task_rows(s,p,history_needed=True):
    c=s.c;s.require_project(p)
    ps=[str(p)] if p else list(s.projects)+['']
    allmeta={r['task']:r for r in c.execute('SELECT * FROM simba_task_meta WHERE NOT deleted AND project=ANY(%s)',(ps,))}
    q="""SELECT e.payload,m.created_at,m.created_by,m.manual_progress,m.progress_mode,m.weight,m.parent,m.status_id,
      x.seconds estimate,coalesce(te.seconds,0) actual,ss.project time_project
      FROM entities e LEFT JOIN simba_task_meta m ON m.task=e.id AND NOT m.deleted
      LEFT JOIN task_time_estimate x ON x.task=e.id LEFT JOIN task_schedule_scope ss ON ss.task=e.id
      LEFT JOIN (SELECT task,sum(ended_at-started_at) seconds FROM task_time_entry WHERE deleted_at IS NULL AND ended_at IS NOT NULL GROUP BY task) te ON te.task=e.id
      WHERE e.kind='tasks' AND coalesce(e.payload->>'project','')=ANY(%s) ORDER BY e.id LIMIT %s"""
    rows=bound(list(c.execute(q,(ps,LIMIT+1))))
    visible={r['payload']['id']:r for r in rows if s.task_acl(r['payload'],allmeta)}
    ids=list(visible);blocked={r['target'] for r in c.execute("""SELECT x.target FROM simba_task_relations x JOIN task_index ti ON ti.id=x.source
       WHERE x.kind='blocks' AND x.source=ANY(%s) AND x.target=ANY(%s) AND ti.status<>2""",(ids,ids))}
    events={}
    if history_needed and ids:
        audit=list(c.execute("""SELECT task,project_before,project_after,kind,(CASE WHEN changes ? 'state' THEN jsonb_build_object('state',changes->'state') ELSE '{}'::jsonb END || CASE WHEN changes ? 'due' THEN jsonb_build_object('due',changes->'due') ELSE '{}'::jsonb END) changes,created FROM tsk_disc_audit WHERE task=ANY(%s) AND kind IN ('task.create','task.update','task.delete') ORDER BY task,created,id LIMIT 50001""",(ids,)))
        if len(audit)>50000:raise ValueError('تاریخچه بیش از حد مجاز است؛ پروژه را محدود کنید.')
        for e in audit:events.setdefault(e['task'],[]).append(e)
    today=datetime.datetime.now(TZ).date().isoformat();out=[]
    workflows={x['project']:{v['id']:v['name'] for v in x['statuses']} for x in c.execute('SELECT project,statuses FROM simba_task_workflows WHERE project=ANY(%s)',(ps,))}
    for tid,r in visible.items():
        t=r['payload'];p2=t.get('project') or '';done=t['state']==2;due=date(t.get('due'))
        h=history(events.get(tid,[]),t,today) if history_needed else {}
        origin_ok=r['time_project']==(int(p2) if p2 else None)
        estimate=num(r['estimate'])/3600 if origin_ok and r['estimate'] is not None else None
        item=dict(id=tid,title=t['title'],project=s.label(p2),assignee=s.member(t.get('uid')),creator=s.member(r['created_by']) if r['created_by'] in s.people else 'نامشخص',assignee_id=str(t['uid']) if t.get('uid') else '',project_id=str(p2),tags=t.get('tags',''),workflow_state=workflows.get(str(p2),{}).get(r['status_id'],['ثبت','در حال انجام','انجام شده'][t['state']]),state=['ثبت','در حال انجام','انجام شده'][t['state']],priority=['عادی','مهم','فوری'][t['level']],created=date(r['created_at']),due=due,done=done,overdue=bool(not done and due and due<today),no_due=not bool(due),blocked=tid in blocked,is_subtask=r['parent'] in visible,estimate_hours=estimate,actual_hours=num(r['actual'])/3600 if origin_ok else None,manual_progress=num(r['manual_progress']) if r['progress_mode']=='manual' else None,weight=num(r['weight']))
        item.update(h)
        if item.get('created') is None:item['created']=date(r['created_at'])
        if not done and due:item['delay_days']=max(0,(datetime.date.fromisoformat(today)-datetime.date.fromisoformat(due)).days)
        out.append(item)
    return out,visible
def sheet_fields(s,sid):
    import workbook as wb
    p=ue.sheet_project(s.c,sid)
    if not s.project(p) or not s.policy.allows('sheet',sid,s.action,project=p):raise PermissionError()
    fs=wb.defs(s.c,sid);out={'id':('شناسه رکورد','text')}
    picks=[]
    for f in fs:
        t=f['type']
        if t in ('number','currency','percentage','percent','rating','duration'):tp='number'
        elif t in ('date','datetime','date_time'):tp='date'
        elif t=='checkbox':tp='bool'
        elif t in ('text','long_text','single_select','email','phone','url','user'):tp='text'
        else:continue
        if not s.policy.allows('column',f['id'],s.action,project=p,sheet=sid):continue
        out[f['id']]=(f['label'],tp);picks.append(f)
    return p,out,picks
def source_fields(s,source,sid=None):
    if source=='sheet':return sheet_fields(s,ua.key(sid))[1]
    req(source in FIELDS);return FIELDS[source]
def sheet_rows(s,sid,p):
    import workbook as wb
    project,fields,picks=sheet_fields(s,sid)
    if p and p!=project:raise PermissionError()
    allfields=wb.defs(s.c,sid);vis={f['id']:f for f in picks}
    projected,raw=ue.safe_rows(s.c,s.u,sid,allfields,s.action)
    ix={f['id']:i for i,f in enumerate(projected)}
    rows=[]
    for r in raw:
        x={'id':r['id']}
        for fid,(_,typ) in fields.items():
            if fid=='id' or fid not in ix:continue
            val=r['values'][ix[fid]]
            try:
                if val in (None,''):v=None
                elif typ=='number':v=num(val)
                elif typ=='date':v=date(val)
                elif typ=='bool':v=val in ('true','1',True,1) if val in ('true','false','1','0',True,False,0,1) else None
                else:v=str(val)[:4000]
            except (ValueError,TypeError):v=None
            x[fid]=v
        rows.append(x)
    return bound(rows)
def ref_allowed(s,ref):
    k,scope,eid=ref;c=s.c;u=s.u
    try:
        if k=='project':return s.project(eid)
        if k=='task':return ue.task(c,u,eid,s.action)
        if k=='document':return ue.document(c,u,eid,s.action)
        if k=='sheet':return ue.sheet(c,u,eid,s.action)
        if k=='block':return ue.document(c,u,scope,s.action)
        if k=='record':
            import workbook as wb
            return ue.record(c,u,scope,eid,s.action,native=wb.row_allowed(c,u,scope,eid))
        if k=='user':return eid.isdigit() and int(eid) in s.people
    except (PermissionError,ValueError):return False
    return False
def metadata(s):
    out=[]
    for x in s.c.execute("SELECT id,title,payload->>'project' project FROM entities WHERE kind='sheets' ORDER BY title LIMIT 500"):
        try:_,fields,_=sheet_fields(s,x['id'])
        except (PermissionError,ValueError):continue
        out.append(dict(id=x['id'],title=x['title'],project=x['project'] or '',fields=describe(fields)))
    return {'projects':[dict(id=k,title=v['title']) for k,v in s.projects.items()],'sources':[dict(id=k,label=v,fields=describe(FIELDS.get(k,{})),date=DATES.get(k)) for k,v in LABELS.items()],'sheets':out}
def describe(fields):return [dict(id=k,label=v[0],type=v[1]) for k,v in fields.items()]
def rows_for(s,source,p=None,sid=None,history_needed=True):
    c=s.c;s.require_project(p)
    ps=[str(p)] if p else list(s.projects)+[''];pnums=[int(x) for x in ps if x];u=s.u
    if source=='sheet':return sheet_rows(s,sid,p)
    if source=='tasks':return task_rows(s,p,history_needed)[0]
    if source=='projects':
        plans={str(x['project']):x for x in c.execute('SELECT project,archived,planned_start,planned_end FROM simba_project_planning WHERE project=ANY(%s)',(pnums,))}
        return [dict(id=k,title=x['title'],created=date(x['created_at']),planned_start=date(plans.get(k,{}).get('planned_start')),planned_end=date(plans.get(k,{}).get('planned_end')),archived=bool(plans.get(k,{}).get('archived'))) for k,x in s.projects.items() if k in ps]
    if source=='time':
        _,tasks=task_rows(s,p,False);out=[]
        for r in bound(list(c.execute("""SELECT e.id,e.task,e.uid,e.started_at,e.ended_at,sc.project FROM task_time_entry e JOIN task_schedule_scope sc ON sc.task=e.task
          WHERE e.task=ANY(%s) AND e.deleted_at IS NULL AND e.ended_at IS NOT NULL ORDER BY e.id LIMIT %s""",(list(tasks),LIMIT+1)))):
            t=tasks[r['task']]['payload'];p2=t.get('project') or ''
            if r['project']!=(int(p2) if p2 else None):continue
            out.append(dict(id=str(r['id']),task=t['title'],project=s.label(p2),member=s.member(r['uid']),date=date(r['started_at']),hours=(r['ended_at']-r['started_at'])/3600))
        return out
    if source=='docs':
        out=[]
        for r in bound(list(c.execute("""SELECT e.id,e.title,e.payload->>'project' project,t.created_at,t.status AS own_status FROM entities e LEFT JOIN simba_doc_tree t ON t.id=e.id WHERE e.kind='docs' AND coalesce(e.payload->>'project','')=ANY(%s) ORDER BY e.id LIMIT %s""",(ps,LIMIT+1)))):
            if not ue.document(c,u,r['id'],s.action):continue
            out.append(dict(id=r['id'],title=r['title'],project=s.label(r['project']),created=date(r['created_at']),status=r['own_status'] or 'active'))
        return out
    if source=='relations':
        import relation_engine as rel
        res=rel.Resolver(c,u);out=[]
        for e in bound(list(c.execute("""SELECT * FROM rel_edge WHERE state='active' AND source_project=ANY(%s) AND target_project=ANY(%s) ORDER BY id LIMIT %s""",(ps,list(s.projects)+[''],LIMIT+1)))):
            sides=rel._visibility(res,e)
            if not sides or not all(ref_allowed(s,x) for x in rel.endpoints(e)):continue
            out.append(dict(id=e['id'],type=e['type'],source=sides[0]['title'],target=sides[1]['title'],project=s.label(e['source_project']),created=date(e['created'])))
        return out
    if source=='notifications':
        import ntf_engine as nt
        out=[]
        for e in bound(list(c.execute('SELECT id,event_type,entity_kind,entity_id,source_project,created,urgent FROM simba_ntf_event WHERE uid=%s ORDER BY id LIMIT %s',(u['id'],LIMIT+1)))):
            if p and str(e['source_project'] or '')!=p:continue
            if not nt.authorized(c,u['id'],e['entity_kind'],e['entity_id'],e['source_project']):continue
            kind={'task':'task','doc':'document','sheet':'sheet','project':'project'}.get(e['entity_kind'])
            if s.action=='export' and (not kind or not ref_allowed(s,(kind,'',e['entity_id']))):continue
            out.append(dict(id=str(e['id']),type=e['event_type'],created=date(e['created']),urgent=e['urgent']))
        return out
    if source=='automation':
        import automation_adapters as ad
        out=[]
        for r in bound(list(c.execute("""SELECT x.*,a.name,a.project,a.owner FROM aut_runs x JOIN aut_rules a ON a.id=x.rule WHERE a.owner=%s ORDER BY x.created_at DESC LIMIT %s""",(u['id'],LIMIT+1)))):
            p2=str(r['project'])
            if p2 not in ps or not s.policy.allows('automation',r['rule'],s.action,project=p2):continue
            if r['task'] and not ref_allowed(s,('task','',r['task'])):continue
            try:ad.subject_allowed(c,u,r['project'],r['subject_kind'],r['subject_id'],r['subject_scope'],r['field'])
            except (PermissionError,ValueError):continue
            if s.action=='export' and r['subject_kind'] and (r['subject_kind'] not in ('task','document','sheet','record','project') or not ref_allowed(s,(r['subject_kind'],r['subject_scope'] or '',r['subject_id']))):continue
            out.append(dict(id=r['id'],rule=r['name'],status=r['status'],created=date(r['created_at']),duration=(r['finished_at']-r['created_at']).total_seconds()/3600 if r['finished_at'] else None))
        return out
    if source=='capacity':
        return [dict(id=str(x['sprint'])+':'+str(x['uid']),project=s.label(x['project']),member=s.member(x['uid']),sprint=x['title'],starts=date(x['starts']),ends=date(x['ends']),hours=x['minutes']/60) for x in bound(list(c.execute("""SELECT a.*,b.project,b.title,b.starts,b.ends FROM simba_project_capacity a JOIN simba_project_sprint b ON b.id=a.sprint WHERE NOT b.archived AND b.project=ANY(%s) ORDER BY b.starts,a.uid LIMIT %s""",(pnums,LIMIT+1))))]
    if source=='milestones':
        return [dict(id=x['id'],project=s.label(x['project']),title=x['title'],due=date(x['due']),done=x['status']=='done') for x in bound(list(c.execute("""SELECT id,project,title,due,status FROM simba_project_milestone WHERE NOT archived AND project=ANY(%s) ORDER BY id LIMIT %s""",(pnums,LIMIT+1))))]
    raise ValueError('منبع نامعتبر است.')
