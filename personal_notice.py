"""Committed personal notification hooks (no network, no raw profile/meeting secrets)."""
import ntf_engine as ntf

def ready(c):
    return bool(c.execute("SELECT to_regclass('simba_ntf_event') AS t").fetchone()['t'])

def tx(c):return c.execute('SELECT txid_current() AS n').fetchone()['n']

def emit(c,uid,event,kind,eid,text,key,actor=None,channel='web',project=None):
    if not uid or not ready(c):return None
    # A same-channel successful assistant confirmation already states the outcome.
    # Keep in-app visibility and all other opted-in channels; no duplicate Bale.
    ack='bale' if uid==actor and channel=='bale' else ''
    return ntf.publish(c,uid,event,kind,str(eid or ''),text,key,defer=True,source_project=project,ack_channel=ack)

def task(c,uid,t,event,text,actor,channel):
    return emit(c,uid,event,'task',t['id'],text,f"action:task:{t['id']}:{event}:{tx(c)}",actor,channel,str(t.get('project') or ''))

def reminder(c,uid,rid,actor=None,channel='web',project=None,task_id=None,edited=False,modern=False):
    kind,eid=('task',task_id) if task_id else ('project',project) if project else ('personal','')
    key=f"action:reminder:{'task' if modern else 'legacy'}:{rid}:"+('edit:'+str(tx(c)) if edited else 'create')
    return emit(c,uid,'reminder',kind,eid,'یادآوری شما به‌روز شد.' if edited else 'یادآوری جدید برای شما ثبت شد.',key,actor,channel,str(project) if project is not None else None)

def account(c,uid):
    # Never include name, role, password, avatar, contact information or old values.
    return emit(c,uid,'account','account','','اطلاعات حساب کاربری شما به‌روز شد.',f'action:account:{uid}:{tx(c)}')

def meeting(c,creator,payload,old,eid,revision,actor=None,scope_key=None):
    """Only internal named participants/creator, not all project members/external attendees."""
    recipients={creator}|set(payload.get('participants',[])) if payload else set()
    former={creator}|set(old.get('participants',[])) if old else set()
    action='updated' if old else 'created'
    for uid in recipients:
        text='جلسه‌ای در برنامه شما به‌روز شد.' if old and uid in former else 'جلسه جدیدی برای شما ثبت شد.'
        emit(c,uid,'meeting','meeting',eid,text,f'action:meeting:{eid}:{revision}:{action}',actor,project=str(payload.get('project') or ''))
    # A removal/cancellation must not link or reveal a now-inaccessible meeting.
    for uid in former-recipients:
        emit(c,uid,'meeting','personal','','یکی از جلسه‌های برنامه شما حذف یا لغو شد.',f'action:meeting-removal:{scope_key or eid}:{revision}',actor)

def meeting_recipient(c,uid,eid):
    import calendar_module as cal
    try:
        row=cal.get_meeting(c,{'id':uid},eid)
        return uid==row.get('creator') or uid in row.get('participants',[])
    except (ValueError,TypeError,PermissionError):return False
