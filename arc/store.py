"""Repository. The caller owns the transaction. No network activity here."""
from psycopg.types.json import Jsonb
import hashlib,json,re
class Conflict(Exception):
    def __init__(self,current=None,reason='version_conflict'):
        self.details={'error':reason,'current_version':current,'retry':'reload'}
def actor(c,uid):
    c.execute("SELECT set_config('simba.actor',%s,true)",(str(uid),))
def bump(c):
    return c.execute('UPDATE workspace SET rev=rev+1 WHERE id=1 RETURNING rev').fetchone()['rev']
def version(c,k,x,s=''):
    r=c.execute("SELECT version,deleted_at,archived FROM arc.objects WHERE kind=%s AND scope=%s AND id=%s",(k,s,x)).fetchone()
    return r
def key(raw):
    if not isinstance(raw,str) or not re.fullmatch('[a-zA-Z0-9_-]{12,96}',raw):raise ValueError()
    return raw
def once(c,u,path,d,fn):
    token=key(d.get('key'))
    digest=hashlib.sha256(json.dumps([path,d],sort_keys=True,allow_nan=False).encode()).hexdigest()
    if not c.execute('INSERT INTO arc.receipts(actor,key,fingerprint) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING',(u['id'],token,digest)).rowcount:
        prior=c.execute('SELECT result,fingerprint FROM arc.receipts WHERE actor=%s AND key=%s',(u['id'],token)).fetchone()
        if prior['fingerprint']!=digest:raise Conflict(None,'key_reused')
        return dict(prior['result'],replayed=True)
    result=fn()
    if result.get('error'):raise Conflict(None,'cell_conflict')
    # Never cache personal data or protected field values in a retry receipt.
    receipt={k:result[k] for k in ('ok','rev','version','id','action') if k in result}
    c.execute('UPDATE arc.receipts SET result=%s WHERE actor=%s AND key=%s',(Jsonb(receipt),u['id'],token))
    return result
def one(c,k,x):
    r=c.execute('SELECT payload FROM arc.live WHERE kind=%s AND id=%s',(k,x)).fetchone()
    return r and r['payload']
def write(c,k,x,pos=None):
    if pos is None:
        pos=c.execute('SELECT coalesce(max(position),0)+1 n FROM entities WHERE kind=%s',(k,)).fetchone()['n']
    if k=='sheets':
        # A full sheet import can deliberately revert recent independent cell edits
        # even when the submitted envelope equals its last structural snapshot.
        r=c.execute("SELECT payload=%s same FROM entities WHERE kind='sheets' AND id=%s",(Jsonb(x),x['id'])).fetchone()
        if r and r['same']:c.execute('SELECT sync_simba_sheet(%s,%s)',(x['id'],Jsonb(x)))
    c.execute("""INSERT INTO entities(kind,id,title,position,payload) VALUES(%s,%s,%s,%s,%s)
        ON CONFLICT(kind,id) DO UPDATE SET title=excluded.title,payload=excluded.payload,position=excluded.position
        WHERE (entities.payload,entities.position) IS DISTINCT FROM (excluded.payload,excluded.position)""",(k,x['id'],x['title'],pos,Jsonb(x)))
def save_one(c,k,x):
    a=c.execute("SELECT position FROM entities WHERE kind=%s AND id=%s",(k,x['id'])).fetchone()
    write(c,k,x,a and a['position'])
    return bump(c)
def apply(c,old,new):
    for k in ('docs','sheets','tasks'):
        before={x['id']:(i,x) for i,x in enumerate(old[k],1)}
        reordered=[x['id'] for x in new[k]]!=list(before)
        for i,x in enumerate(new[k],1):
            previous=before.pop(x['id'],None)
            if reordered or previous!=(i,x):
                if not previous:
                    prior=version(c,k,x['id'])
                    if prior and prior['deleted_at']:raise Conflict(prior['version'],'reserved_id')
                if reordered:write(c,k,x,i)
                else:
                    pos=c.execute('SELECT position FROM entities WHERE kind=%s AND id=%s',(k,x['id'])).fetchone()
                    write(c,k,x,pos['position'])
        for x in before:
            c.execute('DELETE FROM entities WHERE kind=%s AND id=%s',(k,x))
            if k=='sheets':
                c.execute("UPDATE arc.objects SET archived=%s WHERE kind='sheets' AND scope='' AND id=%s",(Jsonb(before[x][1]),x))
    return bump(c)
def dispatch(c):
    # Local projection signal only. Offline clients reconcile by workspace.rev.
    rows=c.execute("""WITH q AS (SELECT seq FROM arc.outbox WHERE delivered_at IS NULL ORDER BY seq LIMIT 200 FOR UPDATE SKIP LOCKED)
    UPDATE arc.outbox o SET delivered_at=now(),attempts=attempts+1 FROM q WHERE o.seq=q.seq RETURNING o.seq""").fetchall()
    if rows:c.execute("SELECT pg_notify('simba_changes',%s)",(str(max(x['seq'] for x in rows)),))
    return len(rows)
def relay(connect):
    import time,logging
    while True:
        try:
            with connect() as c:n=dispatch(c)
            time.sleep(.5 if n==200 else 4)
        except Exception:
            logging.exception('change relay');time.sleep(10)
