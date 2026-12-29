"""Opt-in raw binary quota limited to task/workbook attachments.
DB triggers cover insert/update/delete; no quota for unrelated storage.
No live file deletion. Retained logical-deleted task bodies remain counted."""
import time
MAX=10**15
DDL="""
CREATE TABLE IF NOT EXISTS simba_attachment_quota_gate(
  singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),active boolean NOT NULL DEFAULT false,revision bigint NOT NULL DEFAULT 0);
INSERT INTO simba_attachment_quota_gate(singleton) VALUES(true) ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS simba_attachment_quota(
  scope text PRIMARY KEY, soft_bytes bigint, hard_bytes bigint, used_bytes bigint NOT NULL CHECK(used_bytes>=0), revision bigint NOT NULL DEFAULT 1,
  CHECK(scope='workspace' OR scope ~ '^user:[0-9]+$'),
  CHECK(soft_bytes IS NULL OR soft_bytes>=0),CHECK(hard_bytes IS NULL OR hard_bytes>=0),
  CHECK(soft_bytes IS NULL OR hard_bytes IS NULL OR soft_bytes<=hard_bytes));
CREATE OR REPLACE FUNCTION simba_attachment_quota_delta(k text,amount bigint)
RETURNS void LANGUAGE plpgsql AS $$
DECLARE n bigint; h bigint;
BEGIN
  IF amount=0 THEN RETURN; END IF;
  SELECT used_bytes,hard_bytes INTO n,h FROM simba_attachment_quota
    WHERE scope=k AND (soft_bytes IS NOT NULL OR hard_bytes IS NOT NULL) FOR UPDATE;
  IF NOT FOUND THEN RETURN; END IF;
  IF n+amount<0 THEN RAISE EXCEPTION 'simba_attachment_quota_counter_mismatch' USING ERRCODE='P0001'; END IF;
  IF amount>0 AND h IS NOT NULL AND n+amount>h THEN
     RAISE EXCEPTION 'simba_attachment_quota_exceeded' USING ERRCODE='P0001';
  END IF;
  UPDATE simba_attachment_quota SET used_bytes=n+amount WHERE scope=k;
END $$;
CREATE OR REPLACE FUNCTION simba_attachment_quota_track()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE before_bytes bigint=0; after_bytes bigint=0; before_owner bigint; after_owner bigint; enabled boolean; rec record;
BEGIN
  IF TG_OP<>'INSERT' THEN before_bytes=octet_length(OLD.body);before_owner=OLD.owner;END IF;
  IF TG_OP<>'DELETE' THEN after_bytes=octet_length(NEW.body);after_owner=NEW.owner;END IF;
  IF before_bytes=after_bytes AND before_owner IS NOT DISTINCT FROM after_owner THEN RETURN NULL;END IF;
  -- Shared activation barrier. A stale REPEATABLE READ transaction conflicts
  -- with configuration instead of bypassing a newly active quota.
  SELECT active INTO STRICT enabled FROM simba_attachment_quota_gate WHERE singleton FOR SHARE;
  IF NOT enabled THEN RETURN NULL;END IF;
  PERFORM simba_attachment_quota_delta('workspace',after_bytes-before_bytes);
  FOR rec IN SELECT owner,sum(delta)::bigint amount FROM
    (VALUES(before_owner,-before_bytes),(after_owner,after_bytes)) v(owner,delta)
    WHERE owner IS NOT NULL GROUP BY owner ORDER BY owner LOOP
      PERFORM simba_attachment_quota_delta('user:'||rec.owner::text,rec.amount);
  END LOOP;
  RETURN NULL;
END $$;
"""
def ensure(c):
    c.execute(DDL)
    for table in ('tsk_disc_attachment','wb_attachment'):
        exists=c.execute("SELECT 1 FROM pg_trigger WHERE tgrelid=to_regclass(%s) AND tgname='simba_attachment_quota_track' AND NOT tgisinternal",(table,)).fetchone()
        if not exists:
            c.execute('CREATE TRIGGER simba_attachment_quota_track AFTER INSERT OR UPDATE OF body,owner OR DELETE ON '+table+' FOR EACH ROW EXECUTE FUNCTION simba_attachment_quota_track()')
def usage(c,key):
    if key=='workspace':sql='';args=()
    elif key.startswith('user:'):
        sql=' WHERE owner=%s';args=(int(key[5:]),int(key[5:]))
    else:raise ValueError()
    return int(c.execute('SELECT coalesce(sum(n),0)::bigint n FROM (SELECT sum(octet_length(body)) n FROM tsk_disc_attachment'+sql+' UNION ALL SELECT sum(octet_length(body)) n FROM wb_attachment'+sql+') t',args).fetchone()['n'])
def scope(c,key):
    if key=='workspace':return key
    if isinstance(key,str) and key.startswith('user:') and key[5:].isascii() and key[5:].isdigit() and len(key)<=25:
        uid=int(key[5:])
        if uid>0 and c.execute('SELECT 1 FROM users WHERE id=%s',(uid,)).fetchone():return 'user:'+str(uid)
    raise ValueError('scope')
def read(c,u):
    if u['role']!='owner':raise PermissionError()
    rows=c.execute('SELECT * FROM simba_attachment_quota ORDER BY scope').fetchall()
    for r in rows:
        if r['soft_bytes'] is None and r['hard_bytes'] is None:r['used_bytes']=usage(c,r['scope'])
        r['warning']=r['soft_bytes'] is not None and r['used_bytes']>=r['soft_bytes']
    by_user=c.execute("""SELECT owner,sum(n)::bigint bytes FROM (
      SELECT owner,sum(octet_length(body)) n FROM tsk_disc_attachment GROUP BY owner
      UNION ALL SELECT owner,sum(octet_length(body)) n FROM wb_attachment GROUP BY owner
      ) a GROUP BY owner""").fetchall()
    return dict(coverage='task_and_workbook_raw_binary_only',workspace_used=usage(c,'workspace'),policies=rows,usage_by_user=by_user)
def configure(c,u,data):
    if u['role']!='owner':raise PermissionError()
    if set(data)!={'scope','soft_bytes','hard_bytes','expected_rev','confirmed'} or data['confirmed'] is not True:raise ValueError()
    key=scope(c,data['scope']);soft=data['soft_bytes'];hard=data['hard_bytes']
    if any(v is not None and (type(v) is not int or not 0<=v<=MAX) for v in (soft,hard)):raise ValueError()
    if soft is not None and hard is not None and soft>hard:raise ValueError()
    if type(data['expected_rev']) is not int or data['expected_rev']<0:raise ValueError()
    c.execute('SELECT revision FROM simba_attachment_quota_gate WHERE singleton FOR UPDATE').fetchone()
    old=c.execute('SELECT * FROM simba_attachment_quota WHERE scope=%s FOR UPDATE',(key,)).fetchone()
    if (old['revision'] if old else 0)!=data['expected_rev']:raise Conflict()
    actual=usage(c,key);rev=data['expected_rev']+1
    c.execute("""INSERT INTO simba_attachment_quota(scope,soft_bytes,hard_bytes,used_bytes,revision)
      VALUES(%s,%s,%s,%s,%s) ON CONFLICT(scope) DO UPDATE SET soft_bytes=excluded.soft_bytes,
      hard_bytes=excluded.hard_bytes,used_bytes=excluded.used_bytes,revision=excluded.revision""",(key,soft,hard,actual,rev))
    c.execute("""UPDATE simba_attachment_quota_gate SET revision=revision+1,active=EXISTS(
      SELECT 1 FROM simba_attachment_quota WHERE soft_bytes IS NOT NULL OR hard_bytes IS NOT NULL) WHERE singleton""")
    c.execute("INSERT INTO simba_disk_operation(actor,ts,action,target,result) VALUES(%s,%s,'quota.configure',%s,'ok')",(u['id'],int(time.time()),key))
    return dict(ok=True,revision=rev,used_bytes=actual)
class Conflict(Exception):pass
