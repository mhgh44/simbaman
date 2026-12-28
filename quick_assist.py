"""Explicit, optional GPT review of a task form. Returns draft only to that form."""
import json,re,secrets,datetime as dt
import bridge,sync
ROLES=('owner','admin','manager','member')

def submit(c,u,d):
    if u['role'] not in ROLES:raise ValueError()
    if set(d)!={'text'} or not isinstance(d['text'],str) or not 1<=len(d['text'].strip())<=800:raise ValueError()
    hooks=bridge.hooks(c,u['id'],bridge.MESSAGE)
    if len(hooks)!=1:return dict(error='برای بررسی دقیق، یک اتصال فعال دستیار متنی ChatGPT لازم است.'),409
    sid=hooks[0]['id'];now=bridge.now()
    if c.execute("SELECT COUNT(*) AS n FROM simba_dispatch WHERE hook=%s AND created>%s",(sid,now-3600)).fetchone()['n']>=20:return dict(error='سقف درخواست‌های این ساعت پر شده است.'),429
    members=[dict(id=str(x['id']),name=x['name']) for x in c.execute("SELECT id,name FROM users WHERE active=1 ORDER BY name LIMIT 200").fetchall()]
    projects=[dict(id=str(x['id']),name=x['title']) for x in sync.project_list(c,u)][:200]
    eid='evt_'+secrets.token_hex(16)
    c.execute('INSERT INTO simba_dispatch(id,hook,body,created,retry) VALUES(%s,%s,%s,%s,%s)',(eid,sid,d['text'].strip(),now,now))
    c.execute('INSERT INTO simba_form_drafts(request_id,uid,created,members,projects) VALUES(%s,%s,%s,%s,%s)',(eid,u['id'],now,json.dumps(members,ensure_ascii=False),json.dumps(projects,ensure_ascii=False)))
    return dict(request_id=eid),200

def get(c,u,eid):
    if not isinstance(eid,str) or not re.fullmatch(r'evt_[a-f0-9]{32}',eid):return None
    r=c.execute('SELECT state,result FROM simba_form_drafts WHERE request_id=%s AND uid=%s AND created>%s',(eid,u['id'],bridge.now()-900)).fetchone()
    if not r:return None
    return dict(state=r['state'],draft=json.loads(r['result']) if r['result'] else None)

def complete(c,u,eid,args):
    r=c.execute("SELECT members,projects FROM simba_form_drafts WHERE request_id=%s AND uid=%s AND state='pending' FOR UPDATE",(eid,u['id'])).fetchone()
    if not r:raise ValueError()
    title=args['title'].strip();due=args['due'];assignee=args['assignee'];project=args['project'];level=args['level'];remind=args['remind'];text=args['text'].strip()
    if len(title)>300 or len(text)>500 or level not in ('','0','1','2'):raise ValueError()
    if due and dt.date.fromisoformat(due).isoformat()!=due:raise ValueError()
    if remind and (not due or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',remind)):raise ValueError()
    members={x['id'] for x in json.loads(r['members'])};projects={x['id'] for x in json.loads(r['projects'])}
    if assignee and assignee not in members:raise ValueError()
    if project and project not in projects:raise ValueError()
    if assignee and not c.execute('SELECT 1 FROM users WHERE id=%s AND active=1',(int(assignee),)).fetchone():assignee='';text+=' مسئول دیگر فعال نیست.'
    visible={str(x['id']):x for x in sync.project_list(c,u)}
    if project and project not in visible:project='';text+=' پروژه دیگر قابل مشاهده نیست.'
    if project and assignee and visible[project]['restricted']:
        if not c.execute("SELECT 1 FROM users WHERE id=%s AND (role IN ('admin','owner') OR id IN (SELECT uid FROM project_members WHERE project=%s))",(int(assignee),int(project))).fetchone():
            assignee='';text+=' مسئول پیشنهادی عضو پروژه خصوصی نیست؛ مسئول را انتخاب کنید.'
    if remind and dt.datetime.fromisoformat(due+'T'+remind+':00+03:30').timestamp()<=bridge.now():remind='';text+=' ساعت یادآوری گذشته است.'
    result=dict(title=title,due=due,assignee=assignee,project=project,level=level,remind=remind,text=text[:500])
    c.execute("UPDATE simba_form_drafts SET state='done',result=%s WHERE request_id=%s AND uid=%s",(json.dumps(result,ensure_ascii=False),eid,u['id']))
    return result
