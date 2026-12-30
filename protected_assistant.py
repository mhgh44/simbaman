"""Deterministic read-only assistant for policy-affected users; no model or proposal."""
import datetime as dt,re
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import user_access as ua,user_enforce as ue,assistant,workbook as wb,doc_knowledge as dk,doc_tree
TZ=ZoneInfo('Asia/Tehran')
HELP='دستیار محدود فقط خواندنی است. «کارهای من»، «امروز»، «فردا»، «عقب‌افتاده»، «فوری‌ها»، «پروژه‌ها»، «جستجوی کار …»، «جستجوی سند …» یا «جستجوی رکورد …» را بفرستید. تغییر داده و درخواست آزاد فعال نیست.'
MENU=[['کارهای من','امروز','فردا'],['عقب‌افتاده','فوری‌ها','در حال انجام'],['پروژه‌ها','راهنما']]
LABEL=('برای انجام','در حال انجام','انجام‌شده')
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_guarded_reply(
       event BIGINT PRIMARY KEY REFERENCES events(id) ON DELETE CASCADE,
       uid BIGINT NOT NULL REFERENCES users(id), refs JSONB NOT NULL)""")
def clean(v,n=200):
    return ' '.join(dk.clean(str(v or '')).split())[:n]
def normalize(v):return assistant.norm(clean(v,5000))
def project_of(c,kind,id_):
    r=c.execute("SELECT coalesce(payload->>'project','') p FROM entities WHERE kind=%s AND id=%s",(kind+'s',id_)).fetchone()
    return r['p'] if r else None
def ref(kind,id_,project='',**kw):return dict(kind=kind,id=str(id_),project=str(project or ''),**kw)
def allowed_ref(c,u,r):
    k=r['kind'];i=r['id'];p=r['project']
    if k=='project':return ue.project(c,u,i)
    if k=='task':return project_of(c,k,i)==p and ue.task(c,u,i)
    if k=='doc':return project_of(c,k,i)==p and doc_tree.is_active(c,i) and ue.doc_content(c,u,i)
    if k=='record':
        sid=r['sheet']
        if project_of(c,'sheet',sid)!=p or not ue.sheet(c,u,sid) or not ue.record(c,u,sid,i):return False
        for f in r.get('fields',[]):
            # The exact field still exists and retains its authorized simple type.
            x=next((x for x in wb.defs(c,sid) if x['id']==f['id']),None)
            if not x or x['type']!=f['type'] or x['type'] not in ue.SIMPLE or not ue.column(c,u,sid,f['id']):return False
        return True
    return False
def event_allowed(c,uid,event):
    """None means ordinary event; bool means guarded event reauthorized now."""
    if not c.execute("SELECT to_regclass('simba_guarded_reply') present").fetchone()['present']:return None
    r=c.execute('SELECT uid,refs FROM simba_guarded_reply WHERE event=%s',(event,)).fetchone()
    if not r:return None
    if r['uid']!=uid:return False
    try:
        # Revocation cutoff also hides historic content even if the scope was
        # subsequently restored; do not resurrect old private snapshots.
        cut=c.execute('SELECT event_id FROM simba_access_cutoff WHERE uid=%s',(uid,)).fetchone()
        if cut and event<=cut['event_id']:return False
        u=ua.actor(c,uid)
        return all(allowed_ref(c,u,x) for x in r['refs'])
    except (ValueError,PermissionError,KeyError,TypeError):return False
def emit(c,uid,answer,refs):
    import sync
    if not all(allowed_ref(c,ua.actor(c,uid),x) for x in refs):return None
    eid=sync.emit(c,uid,answer,'bot')
    if eid:c.execute('INSERT INTO simba_guarded_reply(event,uid,refs) VALUES(%s,%s,%s)',(eid,uid,Jsonb(refs)))
    return eid
def task_items(c,u,query='',mode='all',detail=False):
    out=[];refs=[];day=dt.datetime.now(TZ).date();tomorrow=day+dt.timedelta(days=1);q=normalize(query)
    for r in c.execute("SELECT id,payload FROM entities WHERE kind='tasks' ORDER BY position,id LIMIT 50001"):
        t=r['payload'];p=str(t.get('project') or '')
        if not ue.task_payload(c,u,t):continue
        due=t.get('due') or '';state=t.get('state')
        if not q and (t.get('uid')!=u['id'] or state==2):continue
        if mode=='today' and due!=day.isoformat() or mode=='next' and due!=tomorrow.isoformat() or mode=='late' and not(due and due<day.isoformat()) or mode=='hot' and t.get('level')!=2 or mode=='doing' and state!=1:continue
        if q:
            if detail:
                if q not in (normalize(t['title']),normalize(r['id'])):continue
            elif q not in normalize(t['title']+' '+str(t.get('body') or '')+' '+str(t.get('tags') or '')):continue
        line='• '+clean(t['title'],180)+' | '+LABEL[state]
        if due:line+=' | مهلت '+due
        if detail and t.get('body'):line+='\n  '+clean(t['body'],500)
        out.append(line);refs.append(ref('task',r['id'],p))
        if len(out)>=8:break
    return ('کارهای قابل مشاهده:\n'+'\n'.join(out) if out else 'کار قابل مشاهده‌ای پیدا نشد.',refs)
def projects(c,u):
    out=[];refs=[]
    for r in c.execute('SELECT id,title FROM projects ORDER BY id'):
        p=str(r['id'])
        if ue.project(c,u,p):out.append('• '+clean(r['title']));refs.append(ref('project',p,p))
        if len(out)>=12:break
    return ('پروژه‌های قابل مشاهده:\n'+'\n'.join(out) if out else 'پروژه قابل مشاهده‌ای پیدا نشد.',refs)
def documents(c,u,q):
    out=[];refs=[];seen=set()
    for r in dk.search_docs(c,u,q)['results']:
        i=r['doc'];p=str(r['project'] or '')
        if i in seen or not ue.doc_content(c,u,i):continue
        seen.add(i);out.append('• '+clean(r['title'])+' - '+clean(r['snippet'],220));refs.append(ref('doc',i,p))
        if len(out)>=8:break
    return ('سندهای قابل مشاهده:\n'+'\n'.join(out) if out else 'سند قابل مشاهده‌ای پیدا نشد.',refs)
def records(c,u,q):
    out=[];refs=[];count=0;q=normalize(q)
    for r in c.execute("SELECT id,title,coalesce(payload->>'project','') p FROM entities WHERE kind='sheets' ORDER BY position,id"):
        sid,p=r['id'],r['p']
        if not ue.sheet(c,u,sid):continue
        fs,rows=ue.safe_rows(c,u,sid,wb.defs(c,sid))
        for row in rows:
            count+=1
            if count>10000:raise PermissionError('bounded search')
            visible=[(f,clean(v,220)) for f,v in zip(fs,row['values']) if f['type']!='user']
            matches=[(f,v) for f,v in visible if q in normalize(v)]
            if not matches:continue
            displayed=matches[:3];first=next(((f,v) for f,v in visible if v),None)
            if first and first not in displayed:displayed=[first]+displayed[:2]
            parts=[clean(f['label'],70)+': '+v for f,v in displayed]
            out.append('• '+clean(r['title'])+' | '+' ؛ '.join(parts))
            # Every field involved in either match or displayed text must
            # remain visible when the response is delivered or re-opened.
            fields={f['id']:{'id':f['id'],'type':f['type']} for f,v in displayed+matches}
            refs.append(ref('record',row['id'],p,sheet=sid,fields=list(fields.values())))
            if len(out)>=8:break
        if len(out)>=8:break
    return ('رکوردهای قابل مشاهده:\n'+'\n'.join(out) if out else 'رکورد قابل مشاهده‌ای پیدا نشد.',refs)
def parse(value):
    # No partial keyword triggers, model interpretation or free text fallback.
    s=assistant.norm(value)
    modes={'کارهای من':'all','امروز':'today','فردا':'next','عقب افتاده':'late','فوری ها':'hot','در حال انجام':'doing'}
    if s in modes:return ('tasks',modes[s])
    if s in ('پروژه ها','پروژه های من','گزارش پروژه ها'):return ('projects','')
    if s in ('راهنما','منو','شروع','/start'):return ('help','')
    for prefix,kind in [('جستجوی کار','task_search'),('جستجو کار','task_search'),('جزئیات کار','task_detail'),('جستجوی سند','doc_search'),('جستجو سند','doc_search'),('جستجوی رکورد','record_search'),('جستجو رکورد','record_search')]:
        if s.startswith(prefix+' '):
            q=s[len(prefix)+1:].strip()
            if 1<=len(q)<=180:return (kind,q)
    return ('help','')
def answer(c,uid,value):
    u=ua.actor(c,uid)
    import product_capabilities as pc
    capability=pc.respond(c,uid,value)
    if capability is not None:return capability,[]
    kind,arg=parse(value)
    try:
        if kind=='tasks':return task_items(c,u,mode=arg)
        if kind=='projects':return projects(c,u)
        if kind=='task_search':return task_items(c,u,query=arg)
        if kind=='task_detail':return task_items(c,u,query=arg,detail=True)
        if kind=='doc_search':return documents(c,u,arg)
        if kind=='record_search':return records(c,u,arg)
    except (ValueError,PermissionError,KeyError,TypeError):
        return ('نتیجه قابل مشاهده‌ای پیدا نشد یا درخواست خارج از محدوده خواندن امن است.',[])
    return HELP,[]
def message(c,uid,value):
    text,refs=answer(c,uid,value)
    return emit(c,uid,text[:2600],refs)
def epoch(c,uid):
    r=c.execute("SELECT rev,coalesce((SELECT event_id FROM simba_access_cutoff WHERE uid=%s),0) cut FROM workspace WHERE id=1",(uid,)).fetchone()
    return f"{r['rev']}:{r['cut']}"
def chat_page(c,uid,before=None):
    rows=[]
    for r in c.execute("""SELECT e.id,e.side,e.text,e.ts,e.status,e.ephemeral
        FROM events e LEFT JOIN simba_guarded_reply g ON g.event=e.id AND g.uid=e.uid
        WHERE e.uid=%s AND NOT e.dismissed AND (e.side IN ('web','bale') OR (e.side='bot' AND g.event IS NOT NULL))
        AND (%s::bigint IS NULL OR e.id<%s) ORDER BY e.id DESC LIMIT 100""",(uid,before,before)):
        if r['side']=='bot' and event_allowed(c,uid,r['id']) is not True:continue
        rows.append(dict(r))
        if len(rows)>30:break
    return dict(messages=rows[:30][::-1],has_more=len(rows)>30)
