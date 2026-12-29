"""RPT-10 schedules. Store references, never report output or query snapshots.
Every renderer is recipient-authenticated and checks current report revision/ACL.
No provider is called by this module; NTF owns outbox and actual dispatch.
"""
from __future__ import annotations
import copy,datetime as dt,json,logging,os,re,time,uuid
from zoneinfo import ZoneInfo
from psycopg.types.json import Jsonb
import calendar_tools as cal
TZ=ZoneInfo('Asia/Tehran')
LOCK=735126
PREFIX='rpt10:'
PLACEHOLDER='گزارش زمان‌بندی‌شده سیمبا آماده است.'
CH={'app','bale'}
MAX_RECIPIENTS=25
MAX_SCHEDULES=30
ID=re.compile(r'^[A-Za-z0-9_-]{1,128}$')
class Conflict(ValueError):pass
def now():return int(time.time())
def actor(c,u):
    uid=u.get('id') if isinstance(u,dict) else u
    if type(uid) is not int or uid<1:raise PermissionError()
    v=c.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1',(uid,)).fetchone()
    if not v:raise PermissionError()
    return dict(v)
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_rpt_schedule(
      id text PRIMARY KEY, owner bigint NOT NULL, report text NOT NULL,
      report_rev bigint NOT NULL, rev bigint NOT NULL DEFAULT 1,
      frequency text NOT NULL CHECK(frequency IN ('daily','weekly','monthly')),
      minute integer NOT NULL CHECK(minute BETWEEN 0 AND 1439),
      weekday integer CHECK(weekday BETWEEN 0 AND 6),month_day integer CHECK(month_day BETWEEN 0 AND 31),
      calendar text NOT NULL CHECK(calendar IN ('jalali','gregorian')),
      recipients jsonb NOT NULL,"window" text NOT NULL CHECK("window" IN ('saved','current','previous')),
      period_field text NOT NULL DEFAULT '',enabled boolean NOT NULL DEFAULT true,
      created bigint NOT NULL,updated bigint NOT NULL,next_due bigint,last_due bigint,
      last_error text,deleted boolean NOT NULL DEFAULT false);
      CREATE INDEX IF NOT EXISTS simba_rpt_schedule_due ON simba_rpt_schedule(next_due,id) WHERE enabled AND NOT deleted;
      CREATE INDEX IF NOT EXISTS simba_rpt_schedule_owner ON simba_rpt_schedule(owner,id);
      CREATE TABLE IF NOT EXISTS simba_rpt_delivery_run(
      schedule text NOT NULL REFERENCES simba_rpt_schedule(id),occurrence bigint NOT NULL,
      revision bigint NOT NULL,uid bigint NOT NULL,channels jsonb NOT NULL,created bigint NOT NULL,
      event bigint UNIQUE,state text NOT NULL CHECK(state IN ('queued','skipped')),
      PRIMARY KEY(schedule,occurrence,uid));
      CREATE INDEX IF NOT EXISTS simba_rpt_run_uid ON simba_rpt_delivery_run(uid,occurrence DESC)""")
def _shape(v,required=(),optional=()):
    if not isinstance(v,dict) or not set(required)<=set(v) or set(v)-set(required)-set(optional):raise ValueError('درخواست زمان‌بندی نامعتبر است.')
def _id(v):
    if not isinstance(v,str) or not ID.fullmatch(v):raise ValueError('شناسه نامعتبر است.')
    return v
def _int(v,a,b):
    if type(v) is not int or not a<=v<=b:raise ValueError('عدد نامعتبر است.')
    return v
def _minute(v):
    if not isinstance(v,str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]',v):raise ValueError('ساعت ۲۴ ساعته HH:MM لازم است.')
    h,m=map(int,v.split(':'));return h*60+m
def _recipients(data):
    if not isinstance(data,list) or not 1<=len(data)<=MAX_RECIPIENTS:raise ValueError('حداکثر ۲۵ گیرنده و حداقل یک گیرنده لازم است.')
    out=[];seen=set()
    for r in data:
        _shape(r,('uid','channels'))
        uid=_int(r['uid'],1,2**63-1);ch=r['channels']
        if uid in seen or not isinstance(ch,list) or not ch or any(not isinstance(x,str) or x not in CH for x in ch) or len(ch)!=len(set(ch)):raise ValueError('گیرنده یا کانال نامعتبر است.')
        seen.add(uid);out.append(dict(uid=uid,channels=sorted(ch)))
    return sorted(out,key=lambda x:x['uid'])
def _get_report(c,u,report,action='view'):
    import rpt_dashboards
    return rpt_dashboards.get_report(c,u,report,action=action)
def _run(c,u,spec,action='view'):
    import rpt_query
    return rpt_query.run(c,u,spec,action=action,limit=None if action=='export' else 5,offset=0)
def _validate_period(c,u,spec,action='view'):
    import rpt_query,rpt_sources
    rpt_query.checked(rpt_sources.Scope(c,u,action),spec)
def _report(c,u,report,action='view',expected=None,get_report=None):
    f=get_report or _get_report;v=f(c,u,report,action=action)
    if not isinstance(v,dict) or v.get('id')!=report or v.get('archived') or not isinstance(v.get('spec'),dict) or type(v.get('rev')) is not int:raise PermissionError()
    if expected is not None and v['rev']!=expected:raise Conflict('تعریف گزارش تغییر کرده است؛ زمان‌بندی را بازبینی کنید.')
    return v
def _at(d,minute):
    return int(dt.datetime.combine(d,dt.time(minute//60,minute%60),TZ).timestamp())
def _month_start(d,calendar):
    y,m,_=cal.parts(d,calendar)
    return cal.make_date(y,m,1,calendar)
def _shift_month(d,n,calendar):
    y,m,_=cal.parts(d,calendar);z=y*12+(m-1)+n
    return cal.make_date(z//12,z%12+1,1,calendar)
def _monthly(d,day,calendar):
    y,m,_=cal.parts(d,calendar);last=cal.month_len(y,m,calendar)
    return cal.make_date(y,m,last if day==0 else min(day,last),calendar)
def next_due(rule,after):
    """Strictly later Tehran civil time. Monthly clamp preserves intended day."""
    local=dt.datetime.fromtimestamp(after,TZ);d=local.date();m=rule['minute']
    if rule['frequency']=='daily':
        t=_at(d,m);return t if t>after else _at(d+dt.timedelta(days=1),m)
    if rule['frequency']=='weekly':
        x=d+dt.timedelta(days=(rule['weekday']-d.weekday())%7);t=_at(x,m)
        return t if t>after else _at(x+dt.timedelta(days=7),m)
    if rule['frequency']=='monthly':
        x=_monthly(d,rule['month_day'],rule['calendar']);t=_at(x,m)
        return t if t>after else _at(_monthly(_shift_month(d,1,rule['calendar']),rule['month_day'],rule['calendar']),m)
    raise ValueError('تکرار نامعتبر است.')
def _period(rule,occurrence,spec):
    if rule['window']=='saved':return copy.deepcopy(spec)
    d=dt.datetime.fromtimestamp(occurrence,TZ).date()
    prev=rule['window']=='previous';freq=rule['frequency']
    if freq=='daily':
        start=d-dt.timedelta(days=int(prev));end=start
    elif freq=='weekly':
        # Iranian week Saturday-Friday; schedule weekday itself remains Mon=0.
        start=d-dt.timedelta(days=(d.weekday()-5)%7+(7 if prev else 0));end=start+dt.timedelta(days=6)
    else:
        start=_month_start(d,rule['calendar'])
        if prev:start=_shift_month(start,-1,rule['calendar'])
        end=_shift_month(start,1,rule['calendar'])-dt.timedelta(days=1)
    out=copy.deepcopy(spec);out['period']={'field':rule['period_field'],'from':start.isoformat(),'to':end.isoformat()}
    return out
def _validate(c,a,d,ts,get_report=None):
    _shape(d,('report','frequency','time','recipients'),('weekday','month_day','calendar','enabled','window','period_field'))
    report=_id(d['report']);frequency=d['frequency'];calendar=d.get('calendar','jalali')
    if frequency not in ('daily','weekly','monthly') or calendar not in ('jalali','gregorian'):raise ValueError('تقویم یا تکرار نامعتبر است.')
    minute=_minute(d['time']);wd=md=None
    if frequency=='weekly':wd=_int(d.get('weekday'),0,6)
    elif 'weekday' in d and d['weekday'] is not None:raise ValueError('روز هفته فقط برای تکرار هفتگی است.')
    if frequency=='monthly':
        x=d.get('month_day')
        md=0 if x=='end' else _int(x,1,31)
    elif 'month_day' in d and d['month_day'] is not None:raise ValueError('روز ماه فقط برای تکرار ماهانه است.')
    recipients=_recipients(d['recipients']);enabled=d.get('enabled',True)
    if type(enabled) is not bool:raise ValueError('وضعیت نامعتبر است.')
    window=d.get('window','saved')
    if window not in ('saved','current','previous'):raise ValueError('بازه گزارش نامعتبر است.')
    r=_report(c,a,report,'share' if any(x['uid']!=a['id'] for x in recipients) else 'view',get_report=get_report)
    pf=d.get('period_field','')
    if window!='saved':
        if not pf and isinstance(r['spec'].get('period'),dict):pf=r['spec']['period'].get('field','')
        pf=_id(pf)
    elif pf:raise ValueError('ستون بازه فقط برای بازه پویا است.')
    rule=dict(report=report,report_rev=r['rev'],frequency=frequency,minute=minute,weekday=wd,month_day=md,calendar=calendar,recipients=recipients,window=window,period_field=pf,enabled=enabled)
    first=next_due(rule,ts);sample=_period(rule,first,r['spec'])
    if window!='saved':_validate_period(c,a,sample,'view')
    for x in recipients:
        try:
            u=actor(c,x['uid']);_report(c,u,report,'view',r['rev'],get_report)
            if window!='saved':_validate_period(c,u,sample,'view')
            if 'bale' in x['channels']:
                _report(c,u,report,'export',r['rev'],get_report)
                if window!='saved':_validate_period(c,u,sample,'export')
        except (PermissionError,ValueError,TypeError,KeyError):raise PermissionError('یکی از گیرندگان دسترسی یا مجوز کانال لازم را ندارد.') from None
    rule['next_due']=first if enabled else None
    return rule
def _own(c,a,i,lock=False):
    i=_id(i);r=c.execute('SELECT * FROM simba_rpt_schedule WHERE id=%s AND owner=%s AND NOT deleted'+(' FOR UPDATE' if lock else ''),(i,a['id'])).fetchone()
    if not r:raise PermissionError()
    return dict(r)
def _public(c,a,r,get_report=None):
    out={k:r[k] for k in ('id','rev','enabled','next_due','last_due','last_error')}
    try:v=_report(c,a,r['report'],'view',get_report=get_report)
    except (PermissionError,ValueError,TypeError,KeyError):
        return dict(out,state='unavailable')
    out.update(report=r['report'],report_title=v.get('title',''),report_rev=r['report_rev'],state='changed' if v['rev']!=r['report_rev'] else 'active' if r['enabled'] else 'disabled',
      frequency=r['frequency'],time=f"{r['minute']//60:02d}:{r['minute']%60:02d}",weekday=r['weekday'],month_day='end' if r['month_day']==0 else r['month_day'],calendar=r['calendar'],recipients=r['recipients'],window=r['window'],period_field=r['period_field'])
    return out
def handle(c,u,d,get_report=None,ts=None):
    a=actor(c,u);ts=now() if ts is None else _int(ts,0,2**63-1)
    op=d.get('op','list') if isinstance(d,dict) else None
    if op=='list':
        _shape(d,(),('op',))
        rows=c.execute('SELECT * FROM simba_rpt_schedule WHERE owner=%s AND NOT deleted ORDER BY updated DESC,id',(a['id'],)).fetchall()
        return dict(items=[_public(c,a,dict(r),get_report) for r in rows])
    if op not in ('create','update','disable','remove'):raise ValueError('عملیات نامعتبر است.')
    c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,));a=actor(c,a['id'])
    if op in ('disable','remove'):
        _shape(d,('op','id','rev'));r=_own(c,a,d['id'],True)
        if _int(d['rev'],1,2**63-1)!=r['rev']:raise Conflict('زمان‌بندی تغییر کرده است.')
        x=c.execute('UPDATE simba_rpt_schedule SET enabled=false,next_due=NULL,rev=rev+1,updated=%s,deleted=%s WHERE id=%s RETURNING *',(ts,op=='remove',r['id'])).fetchone()
        return dict(ok=True,id=x['id'],rev=x['rev'],enabled=False)
    _shape(d,('op','report','frequency','time','recipients')+('id','rev') if op=='update' else ('op','report','frequency','time','recipients'),('weekday','month_day','calendar','enabled','window','period_field'))
    rule=_validate(c,a,{k:v for k,v in d.items() if k not in ('op','id','rev')},ts,get_report)
    values=[rule[k] for k in ('report','report_rev','frequency','minute','weekday','month_day','calendar','recipients','window','period_field','enabled','next_due')]
    values[7]=Jsonb(values[7])
    if op=='create':
        if c.execute('SELECT count(*) n FROM simba_rpt_schedule WHERE owner=%s AND NOT deleted',(a['id'],)).fetchone()['n']>=MAX_SCHEDULES:raise ValueError('حداکثر زمان‌بندی حساب پر شده است.')
        i=uuid.uuid4().hex
        r=c.execute("""INSERT INTO simba_rpt_schedule(id,owner,report,report_rev,frequency,minute,weekday,month_day,calendar,recipients,"window",period_field,enabled,next_due,created,updated)
          VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",(i,a['id'],*values,ts,ts)).fetchone()
    else:
        old=_own(c,a,d['id'],True)
        if _int(d['rev'],1,2**63-1)!=old['rev']:raise Conflict('زمان‌بندی تغییر کرده است.')
        r=c.execute("""UPDATE simba_rpt_schedule SET report=%s,report_rev=%s,frequency=%s,minute=%s,weekday=%s,month_day=%s,calendar=%s,recipients=%s,"window"=%s,period_field=%s,enabled=%s,next_due=%s,updated=%s,rev=rev+1,last_error=NULL WHERE id=%s RETURNING *""",(*values,ts,old['id'])).fetchone()
    return _public(c,a,dict(r),get_report)
def is_event(e):
    return bool(isinstance(e,dict) and e.get('event_type')=='report' and isinstance(e.get('dedupe'),str) and e['dedupe'].startswith(PREFIX))
def _sender_access(c,s,get_report=None):
    a=actor(c,s['owner'])
    return _report(c,a,s['report'],'share' if any(r['uid']!=a['id'] for r in s['recipients']) else 'view',s['report_rev'],get_report)
def _recipient_access(c,s,uid,channel=None,get_report=None):
    u=actor(c,uid)
    r=_report(c,u,s['report'],'export' if channel=='bale' else 'view',s['report_rev'],get_report)
    return u,r
def _job(c,e):
    if not is_event(e):return None
    event=e.get('event_id',e.get('event',e.get('id')))
    if type(event) is not int or type(e.get('uid')) is not int:return None
    r=c.execute("""SELECT s.*,r.occurrence,r.revision,r.uid,r.channels AS selected_channels,r.event AS event_id
      FROM simba_rpt_delivery_run r JOIN simba_rpt_schedule s ON s.id=r.schedule
      WHERE r.event=%s AND r.uid=%s AND r.state='queued' AND s.enabled AND NOT s.deleted AND s.rev=r.revision""",(event,e['uid'])).fetchone()
    if not r:return None
    if e['dedupe']!=f"{PREFIX}{r['id']}:{r['revision']}:{r['occurrence']}":return None
    return dict(r)
def delivery_channels(c,e,get_report=None):
    import ntf_engine as ntf
    try:
        s=_job(c,e)
        if not s:return []
        _sender_access(c,s,get_report)
        available=set(ntf.channels(c,s['uid'],'report'))&set(s['selected_channels'])&CH
        out=[]
        for ch in sorted(available):
            try:_recipient_access(c,s,s['uid'],ch,get_report);out.append(ch)
            except (PermissionError,ValueError,TypeError,KeyError):continue
        return out
    except (PermissionError,ValueError,TypeError,KeyError):return []
def notification_authorized(c,e,channel=None,get_report=None):
    allowed=delivery_channels(c,e,get_report)
    return bool(allowed) if channel is None else channel in allowed
def _present(x,n=120):
    if x is None:return 'نامشخص'
    if isinstance(x,bool):return 'بله' if x else 'خیر'
    if isinstance(x,(dict,list)):x=json.dumps(x,ensure_ascii=False,default=str)
    x=' '.join(str(x).split())
    return x if len(x)<=n else x[:max(1,n-1)]+'…'
def _render(result,report,occurrence):
    if not isinstance(result,dict) or not isinstance(result.get('rows'),list) or not isinstance(result.get('columns'),list) or not isinstance(result.get('metrics'),list):raise ValueError('خروجی گزارش نامعتبر است.')
    timestamp=dt.datetime.fromtimestamp(occurrence,TZ);jalali=cal.jparts(timestamp.date())
    title=_present(report.get('title','گزارش'),120)
    lines=['📊 '+title,'موعد گزارش: '+f'{jalali[0]:04d}/{jalali[1]:02d}/{jalali[2]:02d} '+timestamp.strftime('%H:%M')+' تهران','مقادیر در زمان مشاهده/ارسال با دسترسی فعلی محاسبه شده‌اند.']
    if result.get('period'):lines.append('بازه: '+_present(result['period'],150))
    if type(result.get('total')) is int:
        if result.get('groups'):lines.append('تعداد گروه‌ها: '+str(result['total']))
        elif result.get('chart')=='comparison':lines.append('تعداد دوره‌ها: '+str(result['total']))
        else:lines.append('تعداد: '+str(result['total']))
        if (result.get('groups') or result.get('chart')=='comparison') and type(result.get('filtered_total')) is int:lines.append('تعداد رکوردهای مجاز: '+str(result['filtered_total']))
    if result.get('complete') is False or type(result.get('total')) is int and result['total']>5:lines.append('پیش‌نمایش حداکثر پنج ردیف؛ گزارش کامل در سامانه.')
    for m in result['metrics'][:8]:
        if not isinstance(m,dict):continue
        label=_present(m.get('label',m.get('id','شاخص')),100);value=_present(m.get('value'),100)
        unit=_present(m.get('unit',''),24);line='• '+label+': '+value+(' '+unit if unit else '')
        cov=m.get('coverage')
        if isinstance(cov,dict) and type(cov.get('known')) is int and type(cov.get('total')) is int:line+=' | پوشش '+str(cov['known'])+'/'+str(cov['total'])
        if m.get('reason'):line+=' ('+_present(m['reason'],80)+')'
        if len('\n'.join(lines+[line]))>1150:break
        lines.append(line)
    cols=[x for x in result['columns'][:4] if isinstance(x,dict) and isinstance(x.get('id'),str)]
    for row in result['rows'][:5]:
        if not isinstance(row,dict):continue
        line='• '+' | '.join(_present(x.get('label',x['id']),50)+': '+_present(row.get(x['id']),75) for x in cols)
        if len('\n'.join(lines+[line]))>1350:break
        lines.append(line)
    lines.append('برای جزئیات کامل، گزارش را در سیمبا باز کنید.')
    return '\n'.join(lines)[:1500]
def render_notification(c,e,channel='app',get_report=None,query=None):
    # No cached aggregate or row content, even across a single occurrence.
    if channel not in CH:return None
    try:
        s=_job(c,e)
        if not s or not notification_authorized(c,e,channel,get_report):return None
        u,r=_recipient_access(c,s,s['uid'],channel,get_report)
        spec=_period(s,s['occurrence'],r['spec'])
        # Savepoint keeps transient query/statement timeout errors from poisoning
        # NTF transaction. Fail closed; never deliver partial unauthorized output.
        with c.transaction():
            out=(query or _run)(c,u,spec,action='export' if channel=='bale' else 'view')
            if not notification_authorized(c,e,channel,get_report):return None
            return _render(out,r,s['occurrence'])
    except (PermissionError,ValueError,TypeError,KeyError,OverflowError):return None
    except Exception:
        logging.warning('scheduled report unavailable')
        return None
def refresh_job(c,job,get_report=None,query=None):
    """Call after global workspace lock, before provider. Revalidate exact link."""
    if not is_event(job) or job.get('channel')!='bale':return None
    if not c.execute('SELECT 1 FROM links WHERE uid=%s AND chat=%s',(job['uid'],job['target'])).fetchone():return None
    text=render_notification(c,job,'bale',get_report,query)
    return dict(job,text=text) if text else None
def run_due(c,ts=None,limit=20,get_report=None,publish=None):
    """One bounded catch-up per schedule after outage; durable per-user dedupe."""
    import ntf_engine as ntf
    ts=now() if ts is None else _int(ts,0,2**63-1);limit=_int(limit,1,100)
    c.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
    rows=c.execute("""SELECT * FROM simba_rpt_schedule WHERE enabled AND NOT deleted AND next_due<=%s
      ORDER BY next_due,id FOR UPDATE SKIP LOCKED LIMIT %s""",(ts,limit)).fetchall()
    queued=skipped=0
    for s in rows:
        occurrence=s['next_due'];err=None
        try:_sender_access(c,s,get_report)
        except (PermissionError,ValueError,TypeError,KeyError):err='گزارش یا مجوز زمان‌بندی تغییر کرده است.'
        for x in s['recipients']:
            uid=x['uid'];channels=[]
            if not err:
                for ch in x['channels']:
                    try:_recipient_access(c,s,uid,ch,get_report);channels.append(ch)
                    except (PermissionError,ValueError,TypeError,KeyError):continue
            state='queued' if channels else 'skipped'
            row=c.execute("""INSERT INTO simba_rpt_delivery_run(schedule,occurrence,revision,uid,channels,created,state)
              VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(schedule,occurrence,uid) DO NOTHING RETURNING uid""",(s['id'],occurrence,s['rev'],uid,Jsonb(channels),ts,state)).fetchone()
            if not row:continue
            if state=='skipped':skipped+=1;continue
            event=(publish or ntf.publish)(c,uid,'report','personal','',PLACEHOLDER,f"{PREFIX}{s['id']}:{s['rev']}:{occurrence}",defer=True,source_project='')
            if event is None:
                c.execute("UPDATE simba_rpt_delivery_run SET state='skipped' WHERE schedule=%s AND occurrence=%s AND uid=%s",(s['id'],occurrence,uid));skipped+=1
            else:
                c.execute('UPDATE simba_rpt_delivery_run SET event=%s WHERE schedule=%s AND occurrence=%s AND uid=%s',(event,s['id'],occurrence,uid));queued+=1
        c.execute('UPDATE simba_rpt_schedule SET next_due=%s,last_due=%s,last_error=%s WHERE id=%s',(next_due(s,ts),occurrence,err,s['id']))
    return dict(schedules=len(rows),queued=queued,skipped=skipped)
def worker(connect):
    # Deliberate opt-in; callers may instead integrate run_due in existing NTF scheduler.
    if os.getenv('SIMBA_RPT_DELIVERY')!='1':return
    while True:
        try:
            with connect() as c:run_due(c)
        except Exception:logging.warning('scheduled report scheduler unavailable')
        time.sleep(30)
