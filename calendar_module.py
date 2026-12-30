"""Additive meeting calendar; callers must authenticate. No provider sends."""
import datetime as dt, json, re, time, uuid, calendar
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import project_hub, task_schedule
TZ=ZoneInfo('Asia/Tehran')
MIN=dt.date(1900,1,1); MAX=dt.date(2100,12,31)
WRITERS={'owner','admin','manager','member'}
def ensure(c):
    c.execute("""
    CREATE TABLE IF NOT EXISTS cal_meetings(
      id text PRIMARY KEY, creator bigint NOT NULL, payload jsonb NOT NULL,
      rev bigint NOT NULL DEFAULT 1, cutoff date, deleted boolean NOT NULL DEFAULT false,
      created bigint NOT NULL, changed bigint NOT NULL);
    CREATE TABLE IF NOT EXISTS cal_exceptions(
      series text NOT NULL REFERENCES cal_meetings(id), anchor date NOT NULL,
      payload jsonb, canceled boolean NOT NULL DEFAULT false, PRIMARY KEY(series,anchor));
    CREATE TABLE IF NOT EXISTS cal_notes(
      id text PRIMARY KEY, creator bigint NOT NULL, day date NOT NULL,
      title text NOT NULL, body text NOT NULL, clock text NOT NULL DEFAULT '',
      rev bigint NOT NULL DEFAULT 1, deleted boolean NOT NULL DEFAULT false,
      created bigint NOT NULL, changed bigint NOT NULL);
    CREATE INDEX IF NOT EXISTS cal_notes_owner_day ON cal_notes(creator,day) WHERE NOT deleted;
    CREATE TABLE IF NOT EXISTS cal_work_config(id integer PRIMARY KEY CHECK(id=1), body jsonb NOT NULL, rev bigint NOT NULL);
    CREATE TABLE IF NOT EXISTS cal_due_cursor(id integer PRIMARY KEY CHECK(id=1), stamp bigint NOT NULL);
    CREATE INDEX IF NOT EXISTS cal_meeting_creator ON cal_meetings(creator) WHERE NOT deleted;
    """)
    c.execute("INSERT INTO cal_work_config VALUES(1,%s,1) ON CONFLICT DO NOTHING",(Jsonb(dict(days=[0,1,2,3,4],start='08:00',end='16:00',holidays=[])),))
def date(s):
    if not isinstance(s,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',s):raise ValueError('invalid date')
    d=dt.date.fromisoformat(s)
    if not MIN<=d<=MAX:raise ValueError('date out of range')
    return d
def integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError('invalid number')
    return x
def string(x,maxlen,required=False):
    if not isinstance(x,str) or len(x)>maxlen or (required and not x.strip()):raise ValueError('invalid text')
    return x.strip()
def person(c,uid):
    if type(uid) is not int:return None
    r=c.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1',(uid,)).fetchone()
    return dict(r) if r else None
def actor(c,u):
    a=person(c,u.get('id'))
    if not a:raise PermissionError('account unavailable')
    return a
def project_access(c,uid,project):return project is None or project_hub.can_access(c,uid,project)
def idstr(x):
    if not isinstance(x,str) or not re.fullmatch('[a-f0-9]{32}',x):raise ValueError('invalid meeting id')
    return x
def timestamp(x):
    if not isinstance(x,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:[+-]\d{2}:\d{2}|Z)',x):raise ValueError('offset required')
    d=dt.datetime.fromisoformat(x.replace('Z','+00:00')).astimezone(TZ)
    date(d.date().isoformat())
    return d
def wall(d,t):
    naive=dt.datetime.combine(d,t.replace(tzinfo=None))
    x=naive.replace(tzinfo=TZ,fold=0)
    if x.astimezone(dt.timezone.utc).astimezone(TZ).replace(tzinfo=None)!=naive:return None
    return x
def external_contacts(data):
    org=string(data.get('organization',''),200)
    rows=data.get('external_participants',[])
    if not isinstance(rows,list) or len(rows)>50:raise ValueError('invalid external participants')
    out=[]; seen=set()
    for x in rows:
        if not isinstance(x,dict) or not set(x)<= {'name','organization'}:raise ValueError('invalid external participant')
        name=string(x.get('name',''),160,True);company=string(x.get('organization',''),200)
        key=(' '.join(name.split()).casefold(),' '.join(company.split()).casefold())
        if key in seen:raise ValueError('duplicate external participant')
        seen.add(key);out.append(dict(name=name,organization=company))
    return org,out

def note_view(r):
    return dict(id=r['id'],creator=r['creator'],day=r['day'].isoformat(),title=r['title'],body=r['body'],time=r['clock'],rev=r['rev'],editable=True)

def get_note(c,u,id):
    a=actor(c,u)
    r=c.execute('SELECT * FROM cal_notes WHERE id=%s AND creator=%s AND NOT deleted',(idstr(id),a['id'])).fetchone()
    if not r:raise PermissionError('note unavailable')
    n=note_view(r);n['editable']=a['role'] in WRITERS;return n

def note_action(c,a,d,now):
    if a['role'] not in WRITERS:raise PermissionError('note write unavailable')
    op=d['op'];id=idstr(d.get('id'))
    r=c.execute('SELECT * FROM cal_notes WHERE id=%s FOR UPDATE',(id,)).fetchone()
    if r and (r['creator']!=a['id'] or r['deleted']):raise PermissionError('note unavailable')
    if op=='note_delete':
        if not r:raise PermissionError('note unavailable')
        if type(d.get('rev')) is not int or d['rev']!=r['rev']:raise ValueError('note changed; refresh')
        c.execute('UPDATE cal_notes SET deleted=true,rev=rev+1,changed=%s WHERE id=%s',(now,id))
        return dict(ok=True,id=id,rev=r['rev']+1)
    n=d.get('note')
    if not isinstance(n,dict) or not set(n)<= {'title','body','day','time'}:raise ValueError('invalid note')
    day=date(n.get('day'));title=string(n.get('title',''),200,True);body=string(n.get('body',''),10000);clock=n.get('time','')
    if not isinstance(clock,str) or clock and not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',clock):raise ValueError('invalid time')
    vals=(day,title,body,clock)
    if r:
        if d.get('rev') is None and vals==(r['day'],r['title'],r['body'],r['clock']):return dict(ok=True,id=id,rev=r['rev'])
        if type(d.get('rev')) is not int or d['rev']!=r['rev']:raise ValueError('note changed; refresh')
        c.execute('UPDATE cal_notes SET day=%s,title=%s,body=%s,clock=%s,changed=%s,rev=rev+1 WHERE id=%s',(*vals,now,id))
        return dict(ok=True,id=id,rev=r['rev']+1)
    if d.get('rev') is not None:raise PermissionError('note unavailable')
    # Serialize identical client IDs before insert; no duplicates on retried requests.
    c.execute('INSERT INTO cal_notes(id,creator,day,title,body,clock,created,changed) VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING',(id,a['id'],*vals,now,now))
    r=c.execute('SELECT * FROM cal_notes WHERE id=%s',(id,)).fetchone()
    if not r or r['creator']!=a['id'] or r['deleted'] or vals!=(r['day'],r['title'],r['body'],r['clock']):raise PermissionError('note unavailable')
    return dict(ok=True,id=id,rev=r['rev'])

def normalize(c,a,data):
    if not isinstance(data,dict):raise ValueError('invalid meeting')
    start=timestamp(data.get('start'));end=timestamp(data.get('end'))
    duration=int(end.timestamp()-start.timestamp())
    if not 60<=duration<=7*86400:raise ValueError('invalid duration')
    scope=data.get('scope','personal');p=data.get('project')
    if scope not in ('personal','team','project'):raise ValueError('invalid scope')
    if scope=='project':
        p=integer(p,1,2**63-1)
        if not project_access(c,a['id'],p):raise PermissionError('project unavailable')
    elif p is not None:raise ValueError('project requires project scope')
    participants=data.get('participants',[])
    if not isinstance(participants,list) or len(participants)>100 or len(set(participants))!=len(participants):raise ValueError('invalid participants')
    for uid in participants:
        if not person(c,uid) or not project_access(c,uid,p):raise PermissionError('participant unavailable')
    remind=data.get('reminders',[])
    if not isinstance(remind,list) or len(remind)>10 or len(set(remind))!=len(remind):raise ValueError('invalid reminders')
    for n in remind:integer(n,0,10080)
    docs=data.get('docs',[])
    if not isinstance(docs,list) or len(docs)>30 or len(set(docs))!=len(docs) or any(not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',x) for x in docs):raise ValueError('invalid docs')
    if docs:
        import doc_tree
        allowed={n['id'] for n in doc_tree.get(c,a)['nodes'] if n['kind']=='document' and n['status']=='active' and (not n.get('project') or scope=='project' and str(n.get('project'))==str(p))}
        if not set(docs)<=allowed:raise PermissionError('document unavailable')
    link=string(data.get('link',''),1000)
    if link and not re.fullmatch(r'https?://[^\s<>]+',link,re.I):raise ValueError('invalid meeting link')
    rule=data.get('rule')
    if rule:
        if not isinstance(rule,dict) or rule.get('mode','calendar')!='calendar':raise ValueError('invalid recurrence')
        rule=task_schedule.normalize_rule(rule,start.date().isoformat())
        # Saturday-start weekly rule implemented in next_anchor below.
    org,external=external_contacts(data)
    return dict(organization=org,external_participants=external,title=string(data.get('title',''),200,True),description=string(data.get('description',''),5000),
        start=start.isoformat(),end=end.isoformat(),duration=duration,scope=scope,project=p,participants=sorted(participants),
        reminders=sorted(remind,reverse=True),location=string(data.get('location',''),500),link=link,docs=docs,
        decisions=string(data.get('decisions',''),5000),rule=rule)
def visible(c,a,r,payload=None):
    if r['deleted']:return False
    p=payload or r['payload'];uid=a['id']
    if not project_access(c,uid,p['project']):return False
    invited=uid==r['creator'] or uid in p['participants']
    return invited or a['role']!='guest' and p['scope'] in ('team','project')
def editable(a,r):return a['role'] in WRITERS and (a['id']==r['creator'] or a['role'] in ('owner','admin') and r['payload']['scope']!='personal')
def get_meeting(c,u,id):
    a=actor(c,u)
    parts=id.split(':',1) if isinstance(id,str) else []
    if not parts:raise ValueError('invalid meeting id')
    r=c.execute('SELECT * FROM cal_meetings WHERE id=%s',(idstr(parts[0]),)).fetchone()
    if not r or r['deleted']:raise PermissionError('meeting unavailable')
    anchor=date(parts[1]) if len(parts)==2 else timestamp(r['payload']['start']).date()
    if anchor not in anchors(r['payload'],r['cutoff'],anchor):raise PermissionError('meeting unavailable')
    e=c.execute('SELECT * FROM cal_exceptions WHERE series=%s AND anchor=%s',(r['id'],anchor)).fetchone()
    if e and e['canceled']:raise PermissionError('meeting unavailable')
    p=e['payload'] if e and e['payload'] is not None else occurrence(r['payload'],anchor)
    if not p or not visible(c,a,r,p):raise PermissionError('meeting unavailable')
    return view_row(c,a,r,anchor,p)
def meeting_access(c,uid,id):
    try:return bool(get_meeting(c,{'id':uid},id))
    except (ValueError,TypeError,PermissionError):return False
def view_row(c,a,r,anchor,p):
    p=dict(p);p.setdefault('organization','');p.setdefault('external_participants',[])
    if p['docs']:
        import doc_tree
        allowed={n['id'] for n in doc_tree.get(c,a)['nodes'] if n['kind']=='document' and n['status']=='active'}
        p=dict(p,docs=[x for x in p['docs'] if x in allowed])
    result=dict(p,id=r['id'],anchor=anchor.isoformat(),creator=r['creator'],rev=r['rev'],editable=editable(a,r))
    if visible(c,a,r):
        result.update(series_start=r['payload']['start'],series_end=r['payload']['end'],rule=r['payload']['rule'])
    return result
def next_anchor(rule,d):
    if rule['unit']!='week' or not rule['weekdays']:return task_schedule.next_date(rule,d)
    a=date(rule['anchor']);s=a-dt.timedelta(days=(a.weekday()+2)%7)
    for i in range(1,7*rule['interval']+8):
        x=d+dt.timedelta(days=i)
        if x>MAX:return None
        if x.weekday() in rule['weekdays'] and ((x-s).days//7)%rule['interval']==0:return x
    return None
def anchors(p,cutoff,stop):
    a=timestamp(p['start']).date();rule=p['rule'];i=1
    while a and a<=stop and (cutoff is None or a<cutoff) and i<=74000:
        if rule and ((rule['end_count'] and i>rule['end_count']) or (rule['end_date'] and a>date(rule['end_date']))):break
        yield a
        if not rule:break
        a=next_anchor(rule,a);i+=1
def occurrence(p,a):
    base=timestamp(p['start']);start=wall(a,base.timetz())
    if start is None:return None
    end=dt.datetime.fromtimestamp(start.timestamp()+p['duration'],TZ)
    return dict(p,start=start.isoformat(),end=end.isoformat())
def all_occurrences(c,r,lo,hi):
    p=r['payload']; exceptions={x['anchor']:x for x in c.execute('SELECT * FROM cal_exceptions WHERE series=%s',(r['id'],))}
    # Include displaced exceptions even if original anchor is outside requested range.
    for a in anchors(p,r['cutoff'],hi+dt.timedelta(days=1)):
        e=exceptions.pop(a,None)
        if e and e['canceled']:continue
        if e and e['payload'] is not None:q=e['payload']
        else:
            if a<lo-dt.timedelta(days=7):continue
            q=occurrence(p,a)
        if q and timestamp(q['end']).date()>=lo and timestamp(q['start']).date()<=hi:yield a,q
    for a,e in exceptions.items():
        if e['canceled'] or not e['payload'] or r['cutoff'] and a>=r['cutoff']:continue
        q=e['payload']
        if timestamp(q['end']).date()>=lo and timestamp(q['start']).date()<=hi:yield a,q
def config(c):
    r=c.execute('SELECT body,rev FROM cal_work_config WHERE id=1').fetchone()
    return dict(r['body'],rev=r['rev'],timezone='Asia/Tehran')
def business_due(conf,start,n):
    if n==0:return start
    direction=1 if n>0 else -1
    holidays={h['date'] for h in conf['holidays']}
    for i in range(36600):
        start+=dt.timedelta(days=direction)
        if not MIN<=start<=MAX:raise ValueError('out of range')
        if (start.weekday()+2)%7 in conf['days'] and start.isoformat() not in holidays:n-=direction
        if n==0:return start
    raise ValueError('out of range')
def get(c,u,lo,hi,scope='personal',project=None,members=None):
    a=actor(c,u);lo=date(lo);hi=date(hi)
    if hi<lo or (hi-lo).days>93:raise ValueError('range over 94 days')
    if scope not in ('personal','team','project'):raise ValueError('invalid scope')
    if a['role']=='guest' and scope!='personal':raise PermissionError('scope unavailable')
    if scope=='project':
        if not project_access(c,a['id'],project) or project is None:raise PermissionError('project unavailable')
    members=set(members or [])
    if len(members)>100 or any(type(x) is not int for x in members):raise ValueError('invalid members')
    rows=[]
    for r in c.execute('SELECT * FROM cal_meetings WHERE NOT deleted ORDER BY id'):
        if not project_access(c,a['id'],r['payload']['project']):continue
        for anchor,p in all_occurrences(c,r,lo,hi):
            if not visible(c,a,r,p):continue
            users=set(p['participants'])|{r['creator']}
            if scope=='personal' and a['id'] not in users:continue
            if scope=='project' and p['project']!=project:continue
            if members and not users&members:continue
            rows.append(view_row(c,a,r,anchor,p))
    rows.sort(key=lambda x:(timestamp(x['start']).timestamp(),x['id'],x['anchor']))
    if len(rows)>5000:raise ValueError('range too dense')
    notes=[]
    if scope!='project' and (not members or a['id'] in members):
        for r in c.execute('SELECT * FROM cal_notes WHERE creator=%s AND NOT deleted AND day BETWEEN %s AND %s ORDER BY day,clock,id LIMIT 5001',(a['id'],lo,hi)):
            n=note_view(r);n['editable']=a['role'] in WRITERS;notes.append(n)
        if len(notes)>5000:raise ValueError('range too dense')
    return dict(rows=rows,notes=notes,config=config(c))
def act(c,u,d):
    a=actor(c,u);op=d.get('op');now=int(time.time())
    if op in ('note_save','note_delete'):return note_action(c,a,d,now)
    if op=='business_day':
        return dict(date=business_due(config(c),date(d.get('date')),integer(d.get('days'),-3660,3660)).isoformat())
    if op=='settings':
        if a['role'] not in ('owner','admin'):raise PermissionError('settings unavailable')
        old=c.execute('SELECT * FROM cal_work_config WHERE id=1 FOR UPDATE').fetchone()
        if d.get('rev')!=old['rev']:raise ValueError('configuration changed')
        days=d.get('days')
        if not isinstance(days,list) or not days or len(set(days))!=len(days) or any(type(x) is not int or x not in range(7) for x in days):raise ValueError('invalid days')
        st=d.get('start');en=d.get('end')
        if not all(isinstance(x,str) and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',x) for x in [st,en]) or st>=en:raise ValueError('invalid work hours')
        holidays=d.get('holidays',[])
        if not isinstance(holidays,list) or len(holidays)>1000:raise ValueError('invalid holidays')
        h=[dict(date=date(x['date']).isoformat(),title=string(x.get('title',''),120)) for x in holidays]
        if len(set(x['date'] for x in h))!=len(h):raise ValueError('duplicate holidays')
        c.execute('UPDATE cal_work_config SET body=%s,rev=rev+1 WHERE id=1',(Jsonb(dict(days=sorted(days),start=st,end=en,holidays=h)),))
        return dict(ok=True,config=config(c))
    if a['role'] not in WRITERS:raise PermissionError('meeting write unavailable')
    if op not in ('save','delete'):raise ValueError('invalid operation')
    id=d.get('id')
    if not id:
        if op!='save':raise ValueError('id required')
        p=normalize(c,a,d.get('meeting'));id=uuid.uuid4().hex
        c.execute('INSERT INTO cal_meetings(id,creator,payload,created,changed) VALUES(%s,%s,%s,%s,%s)',(id,a['id'],Jsonb(p),now,now))
        import personal_notice as pn
        pn.meeting(c,a['id'],p,None,id,1,a['id'])
        return dict(ok=True,id=id,rev=1)
    r=c.execute('SELECT * FROM cal_meetings WHERE id=%s FOR UPDATE',(idstr(id),)).fetchone()
    if not r or not visible(c,a,r) or not editable(a,r):raise PermissionError('meeting unavailable')
    if type(d.get('rev')) is not int or d['rev']!=r['rev']:raise ValueError('meeting changed; refresh')
    mode=d.get('mode','all')
    if mode not in ('one','future','all'):raise ValueError('invalid series mode')
    if mode!='all':
        anchor=date(d.get('anchor'))
        if anchor not in anchors(r['payload'],r['cutoff'],anchor):raise ValueError('invalid occurrence')
    else:anchor=None
    before=r['payload']
    if mode=='one' and r['payload']['rule']:
        prior_exception=c.execute('SELECT payload,canceled FROM cal_exceptions WHERE series=%s AND anchor=%s',(id,anchor)).fetchone()
        if prior_exception:before=None if prior_exception['canceled'] else prior_exception['payload'] or before
    if before is not None:
        before=dict(before);before.setdefault('organization','');before.setdefault('external_participants',[])
    if op=='save':
        incoming=d.get('meeting')
        if not isinstance(incoming,dict):raise ValueError('invalid meeting')
        previous=r['payload']
        if mode=='one':
            e=c.execute('SELECT payload FROM cal_exceptions WHERE series=%s AND anchor=%s',(id,anchor)).fetchone()
            if e and e['payload'] is not None:previous=e['payload']
        incoming=dict(incoming)
        for k,default in [('organization',''),('external_participants',[])]:
            if k not in incoming:incoming[k]=previous.get(k,default)
        p=normalize(c,a,incoming)
        # Series scope cannot be moved; cross-scope exceptions would leak access.
        if (p['scope'],p['project'])!=(r['payload']['scope'],r['payload']['project']):raise ValueError('scope cannot change')
    if mode=='one':
        if not r['payload']['rule']:mode='all'
        else:
            if op=='save':p=dict(p,rule=None)
            c.execute('INSERT INTO cal_exceptions(series,anchor,payload,canceled) VALUES(%s,%s,%s,%s) ON CONFLICT(series,anchor) DO UPDATE SET payload=EXCLUDED.payload,canceled=EXCLUDED.canceled',(id,anchor,Jsonb(p) if op=='save' else None,op=='delete'))
    if mode=='future':
        # Split preserves earlier items and overrides. Existing future overrides transfer
        # only if their original date is still valid in the replacement schedule.
        if op=='save':
            if p['rule'] and r['payload']['rule'] and p['rule']['end_count'] and p['rule']['end_count']==r['payload']['rule']['end_count']:
                prior=sum(1 for x in anchors(r['payload'],r['cutoff'],anchor) if x<anchor)
                p['rule']=dict(p['rule'],end_count=max(1,p['rule']['end_count']-prior))
            future=list(c.execute('SELECT * FROM cal_exceptions WHERE series=%s AND anchor>=%s',(id,anchor)))
            if timestamp(p['start']).date()<anchor:raise ValueError('future series must begin on/after split')
            if future:
                allowed=set(anchors(p,None,max(x['anchor'] for x in future)))
                if any(x['anchor'] not in allowed for x in future):raise ValueError('future exceptions conflict with changed schedule')
            new=uuid.uuid4().hex
            c.execute('INSERT INTO cal_meetings(id,creator,payload,created,changed) VALUES(%s,%s,%s,%s,%s)',(new,r['creator'],Jsonb(p),now,now))
            c.execute('UPDATE cal_exceptions SET series=%s WHERE series=%s AND anchor>=%s',(new,id,anchor))
        c.execute('UPDATE cal_meetings SET cutoff=%s WHERE id=%s',(anchor,id))
    elif mode=='all':
        if op=='delete':c.execute('UPDATE cal_meetings SET deleted=true WHERE id=%s',(id,))
        else:
            overrides=list(c.execute('SELECT anchor FROM cal_exceptions WHERE series=%s',(id,)))
            if overrides:
                allowed=set(anchors(p,r['cutoff'],max(x['anchor'] for x in overrides)))
                if any(x['anchor'] not in allowed for x in overrides):raise ValueError('existing exceptions conflict with changed schedule')
            c.execute('UPDATE cal_meetings SET payload=%s WHERE id=%s',(Jsonb(p),id))
    c.execute('UPDATE cal_meetings SET rev=rev+1,changed=%s WHERE id=%s',(now,id))
    import personal_notice as pn
    ref=(new if mode=='future' and op=='save' else id)+(':'+anchor.isoformat() if mode=='one' else '')
    if op=='delete' or before!=p or mode=='future':
        pn.meeting(c,r['creator'],p if op=='save' else None,before,ref,r['rev']+1,a['id'],scope_key=id+(':'+anchor.isoformat() if anchor else ''))
    return dict(ok=True,id=new if mode=='future' and op=='save' else id,rev=1 if mode=='future' and op=='save' else r['rev']+1)
def run_due(c,publish,now=None):
    now=int(time.time()) if now is None else integer(now,0,2**63-1)
    c.execute('INSERT INTO cal_due_cursor VALUES(1,%s) ON CONFLICT DO NOTHING',(now-10,))
    start=c.execute('SELECT stamp FROM cal_due_cursor WHERE id=1 FOR UPDATE').fetchone()['stamp']
    if now<=start:return 0
    # Process bounded slices so delayed restarts catch up instead of skipping reminders.
    end=min(now,start+86400)
    lo=dt.datetime.fromtimestamp(start,TZ).date()
    hi=dt.datetime.fromtimestamp(end,TZ).date()+dt.timedelta(days=7)
    count=0
    for r in c.execute('SELECT * FROM cal_meetings WHERE NOT deleted ORDER BY id'):
        for anchor,p in all_occurrences(c,r,lo,hi):
            at=int(timestamp(p['start']).timestamp())
            if timestamp(p['end']).timestamp()<=now:continue # expired meetings do not create stale alerts
            for offset in p['reminders']:
                due=at-offset*60
                if not start<due<=end:continue
                for uid in set(p['participants'])|{r['creator']}:
                    a=person(c,uid)
                    if not a or not visible(c,a,r,p):continue
                    publish(c,uid,'meeting','meeting',r['id']+':'+anchor.isoformat(),'یادآوری جلسه: '+p['title'],f"meeting:{r['id']}:{anchor}:{uid}:{offset}")
                    count+=1
    c.execute('UPDATE cal_due_cursor SET stamp=%s WHERE id=1',(end,))
    return count
