"""Workspace-paid AI, isolated by authenticated sender. Only current text and own recent team exchanges leave Simba."""
import datetime as dt,json,time,logging
import flow,bridge
from assistant import TZ
COMMANDS=('chat.reply','task.list','project.summary','reminder.list','task.create','task.start','task.done','reminder.create','batch.propose')
MUTATIONS=('task.create','task.start','task.done','reminder.create')
def now():return int(time.time())
def ensure(c):
    c.execute("CREATE TABLE IF NOT EXISTS simba_team_ai_pref(uid BIGINT PRIMARY KEY REFERENCES users(id), disabled BOOLEAN NOT NULL DEFAULT FALSE)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_team_ai_jobs(id BIGSERIAL PRIMARY KEY,uid BIGINT NOT NULL REFERENCES users(id), created BIGINT NOT NULL, state TEXT NOT NULL, text TEXT NOT NULL DEFAULT '', reply TEXT NOT NULL DEFAULT '', progress BIGINT, started BIGINT NOT NULL DEFAULT 0)""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_team_ai_queue_idx ON simba_team_ai_jobs(state,created,id)")
    c.execute("CREATE INDEX IF NOT EXISTS simba_team_ai_uid_idx ON simba_team_ai_jobs(uid,created DESC)")
def enabled(*args,**kwargs):return False
def dismiss(c,uid,progress):
    if progress is not None:
        c.execute("UPDATE events SET dismissed=TRUE WHERE uid=%s AND id=%s AND ephemeral",(uid,progress))
        c.execute("NOTIFY simba_delivery")
def cancel(c,uid=None):
    if uid is None:rows=c.execute("UPDATE simba_team_ai_jobs SET state='cancelled',text='',reply='' WHERE state IN ('queued','running') RETURNING uid,progress").fetchall()
    else:rows=c.execute("UPDATE simba_team_ai_jobs SET state='cancelled',text='',reply='' WHERE uid=%s AND state IN ('queued','running') RETURNING uid,progress",(uid,)).fetchall()
    for row in rows:dismiss(c,row['uid'],row['progress'])
def set_enabled(c,uid,yes):
    c.execute("INSERT INTO simba_team_ai_pref(uid,disabled) VALUES(%s,%s) ON CONFLICT(uid) DO UPDATE SET disabled=excluded.disabled",(uid,not yes))
    if not yes:
        cancel(c,uid)
        c.execute("UPDATE simba_team_ai_jobs SET text='',reply='' WHERE uid=%s AND state='done'",(uid,))
def queue(*args,**kwargs):return False
def schema():
    st={'type':'string'}
    op={'type':'object','properties':{'command':{'type':'string','enum':list(MUTATIONS)},'title':st,'due':st,'when':st},'required':['command','title','due','when'],'additionalProperties':False}
    props={'command':{'type':'string','enum':list(COMMANDS)},'text':st,'filter':st,'title':st,'due':st,'when':st,'operations':{'type':'array','items':op}}
    return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}
def interpret(*args,**kwargs):raise RuntimeError('External model service is disabled')
def validated(result):
    import command_core
    if not isinstance(result,dict) or result.get('command') not in COMMANDS:return None
    cmd=result['command']
    if cmd=='batch.propose':
        ops=result.get('operations')
        if not isinstance(ops,list) or not 1<=len(ops)<=8:return None
        normalized=[]
        for op in ops:
            if not isinstance(op,dict) or op.get('command') not in MUTATIONS:return None
            k=op['command'];normalized.append({'command':k,'arguments':{key:op.get(key) for key in command_core.COMMANDS[k][1]}})
        args={'operations':normalized}
    else:args={key:result.get(key) for key in command_core.COMMANDS[cmd][1]}
    if not command_core.validate(cmd,args):return None
    return cmd,args
def process(*args,**kwargs):return False
def worker(*args,**kwargs):return None
