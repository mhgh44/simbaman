"""Server-local, reversible outbound maintenance gate and explicit demo provenance."""
GATE=93512691

def allow_bale(c):
    # Shared transaction lock held until provider attempt's enclosing transaction
    # (or legacy outbound batch) finishes. Failed try never claims or retries.
    return c.execute('SELECT pg_try_advisory_xact_lock_shared(%s) AS yes',(GATE,)).fetchone()['yes']

def pause_bale(c):
    c.execute('SELECT pg_advisory_xact_lock(%s)',(GATE,))

def seed_mode(c):
    return c.execute("SELECT current_setting('simba.demo_seed',true) AS v").fetchone()['v']=='operator-demo-seed'

def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_demo_seed_batch(
      id text PRIMARY KEY,project bigint,actor bigint NOT NULL,created bigint NOT NULL,
      details jsonb NOT NULL DEFAULT '{}'::jsonb);
      CREATE TABLE IF NOT EXISTS simba_demo_seed_change(
      batch text NOT NULL REFERENCES simba_demo_seed_batch(id),kind text NOT NULL,entity text NOT NULL,
      old_values jsonb NOT NULL,new_values jsonb NOT NULL,PRIMARY KEY(batch,kind,entity));
      CREATE TABLE IF NOT EXISTS simba_demo_seed_reminder(
      batch text NOT NULL REFERENCES simba_demo_seed_batch(id),reminder bigint PRIMARY KEY,
      uid bigint NOT NULL,task text NOT NULL,consumed bigint);
    """)

def quiet_reminder(c,row):
    if not c.execute("SELECT to_regclass('simba_demo_seed_reminder') AS t").fetchone()['t']:return False
    task=row.get('task') or row.get('extra_task')
    if not task:return False
    r=c.execute('UPDATE simba_demo_seed_reminder SET consumed=extract(epoch from now())::bigint WHERE reminder=%s AND uid=%s AND task=%s RETURNING reminder',(row['id'],row['uid'],task)).fetchone()
    return bool(r)
