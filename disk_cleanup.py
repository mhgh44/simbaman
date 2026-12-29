"""Reversible quarantine only for explicitly registered managed synthetic artifacts.
No path from callers; no operational/user files, no permanent deletion."""
import os,re,stat,hashlib,time,secrets,ctypes
from pathlib import Path
from contextlib import contextmanager
LIMIT=10*1024*1024
ID=re.compile(r'^[a-f0-9]{32}$')
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_managed_temp(
      id text PRIMARY KEY,kind text NOT NULL CHECK(kind='synthetic_test'),size_bytes bigint NOT NULL CHECK(size_bytes BETWEEN 1 AND 10485760),
      sha256 text NOT NULL,device bigint NOT NULL,inode bigint NOT NULL,created bigint NOT NULL,refs bigint NOT NULL DEFAULT 0 CHECK(refs>=0),
      state text NOT NULL DEFAULT 'active' CHECK(state IN ('active','quarantine')),revision bigint NOT NULL DEFAULT 1);
      CREATE TABLE IF NOT EXISTS simba_managed_temp_plan(
      id text PRIMARY KEY,item text NOT NULL REFERENCES simba_managed_temp(id),actor bigint NOT NULL,operation text NOT NULL CHECK(operation IN ('quarantine','restore')),
      revision bigint NOT NULL,size_bytes bigint NOT NULL,sha256 text NOT NULL,created bigint NOT NULL,expires bigint NOT NULL,
      state text NOT NULL CHECK(state IN ('planned','executing','done','failed')));
      CREATE UNIQUE INDEX IF NOT EXISTS simba_managed_temp_one_exec ON simba_managed_temp_plan(item) WHERE state='executing';""")
def ident(v):
    if not isinstance(v,str) or not ID.fullmatch(v):raise ValueError('id')
    return v
def root(c):
    parent=Path(__file__).resolve().parent
    if c.info.dbname.startswith('simba_dsk_quota_') and parent.name.startswith('simba-dsk-quota-stage-'):
        return parent/'dsk-managed-temp-lab'
    return Path('/var/lib/simba-managed-temp')
@contextmanager
def directories(c):
    """Fixed root, no symlink at root or child, private UID-owned dirs."""
    p=root(c);flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    fds=[]
    try:
        r=os.open(p,flags);fds.append(r)
        for fd in [r]:
            st=os.fstat(fd)
            if st.st_uid!=os.geteuid() or stat.S_IMODE(st.st_mode)&0o077:raise PermissionError('private root required')
        for child in ('source','quarantine'):
            fd=os.open(child,flags,dir_fd=r);fds.append(fd);st=os.fstat(fd)
            if st.st_uid!=os.geteuid() or stat.S_IMODE(st.st_mode)&0o077 or st.st_dev!=os.fstat(r).st_dev:raise PermissionError('private root required')
        yield fds[1],fds[2]
    finally:
        for fd in reversed(fds):os.close(fd)
def inspect(fd,item,missing=False):
    key=ident(item['id'])
    try:f=os.open(key,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    except FileNotFoundError:
        if missing:return None
        raise
    try:
        st=os.fstat(f)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.geteuid() or st.st_size!=item['size_bytes'] or st.st_size>LIMIT or st.st_dev!=item['device'] or st.st_ino!=item['inode']:raise PermissionError('file changed')
        digest=hashlib.sha256()
        while True:
            chunk=os.read(f,65536)
            if not chunk:break
            digest.update(chunk)
        final=os.fstat(f)
        if final.st_size!=st.st_size or final.st_mtime_ns!=st.st_mtime_ns or digest.hexdigest()!=item['sha256']:raise PermissionError('file changed')
        return st
    finally:os.close(f)
def rename_noreplace(src,dest,key):
    # Linux renameat2 with RENAME_NOREPLACE: never overwrite even if a destination
    # unexpectedly appears after checking. If unavailable, fail closed.
    ident(key);lib=ctypes.CDLL(None,use_errno=True)
    fn=getattr(lib,'renameat2',None)
    if fn is None:raise OSError('atomic no-replace unavailable')
    fn.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
    fn.restype=ctypes.c_int
    if fn(src,key.encode(),dest,key.encode(),1)!=0:raise OSError(ctypes.get_errno(),'managed rename failed')
def require_owner(u):
    if u['role']!='owner':raise PermissionError()
def read(c,u):
    require_owner(u)
    try:
        with directories(c):pass
    except (OSError,PermissionError):return dict(enabled=False,rows=[],scope='registered_synthetic_test_only')
    rows=c.execute("""SELECT t.id,t.kind,t.size_bytes,t.created,t.refs,t.state,t.revision,p.id pending_plan,p.operation pending_operation
      FROM simba_managed_temp t LEFT JOIN simba_managed_temp_plan p ON p.item=t.id AND p.state='executing' AND p.actor=%s
      ORDER BY t.created DESC LIMIT 100""",(u['id'],)).fetchall()
    return dict(enabled=True,rows=rows,scope='registered_synthetic_test_only')
def plan(c,u,data):
    require_owner(u)
    if set(data)!={'op','item','operation','expected_rev'}:raise ValueError()
    item=c.execute('SELECT * FROM simba_managed_temp WHERE id=%s FOR UPDATE',(ident(data['item']),)).fetchone()
    operation=data['operation'];expected='active' if operation=='quarantine' else 'quarantine' if operation=='restore' else None
    if not item or not expected or item['state']!=expected or item['refs']!=0 or type(data['expected_rev']) is not int or data['expected_rev']!=item['revision']:raise Conflict()
    with directories(c) as (source,quarantine):
        src,dest=(source,quarantine) if operation=='quarantine' else (quarantine,source)
        inspect(src,item)
        if inspect(dest,item,missing=True) is not None:raise Conflict()
    pid=secrets.token_hex(16);now=int(time.time())
    c.execute("""INSERT INTO simba_managed_temp_plan(id,item,actor,operation,revision,size_bytes,sha256,created,expires,state)
      VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,'planned')""",(pid,item['id'],u['id'],operation,item['revision'],item['size_bytes'],item['sha256'],now,now+600))
    return dict(plan=pid,item=item['id'],operation=operation,bytes=item['size_bytes'],refs=0,expires=now+600,reversible=True)
class Conflict(Exception):pass
def confirm(c,u,data):
    require_owner(u)
    if set(data)!={'op','plan','confirmed'} or data['confirmed'] is not True:raise ValueError()
    token=ident(data['plan'])
    p=c.execute('SELECT * FROM simba_managed_temp_plan WHERE id=%s FOR UPDATE',(token,)).fetchone()
    if not p or p['actor']!=u['id'] or p['state'] not in ('planned','executing','done'):raise Conflict()
    if p['state']=='done':return dict(ok=True,operation=p['operation'],bytes=p['size_bytes'],already=True)
    item=c.execute('SELECT * FROM simba_managed_temp WHERE id=%s FOR UPDATE',(p['item'],)).fetchone()
    expected='active' if p['operation']=='quarantine' else 'quarantine'
    if not item or item['revision']!=p['revision'] or item['refs']!=0 or item['state']!=expected or item['sha256']!=p['sha256'] or item['size_bytes']!=p['size_bytes']:raise Conflict()
    if p['state']=='planned':
        if p['expires']<int(time.time()):raise Conflict()
        c.execute("UPDATE simba_managed_temp_plan SET state='executing' WHERE id=%s",(token,))
        # Durable intent precedes filesystem rename. A retry of the SAME confirmed plan
        # can reconcile an exact renamed inode after a crash; never infer or move other IDs.
        c.commit()
    # Reacquire plan then item in same order. No other plan can be executing for this ID.
    if not c.execute("SELECT 1 FROM users WHERE id=%s AND role='owner' AND active=1",(u['id'],)).fetchone():raise PermissionError()
    p=c.execute('SELECT * FROM simba_managed_temp_plan WHERE id=%s FOR UPDATE',(token,)).fetchone()
    if p['state']=='done':return dict(ok=True,operation=p['operation'],bytes=p['size_bytes'],already=True)
    item=c.execute('SELECT * FROM simba_managed_temp WHERE id=%s FOR UPDATE',(p['item'],)).fetchone()
    if p['state']!='executing' or item['revision']!=p['revision'] or item['refs']!=0 or item['state']!=expected:raise Conflict()
    with directories(c) as (source,quarantine):
        src,dest=(source,quarantine) if p['operation']=='quarantine' else (quarantine,source)
        a=inspect(src,item,missing=True);b=inspect(dest,item,missing=True)
        if a is not None and b is None:
            current=os.stat(item['id'],dir_fd=src,follow_symlinks=False)
            if (current.st_dev,current.st_ino,current.st_size)!=(a.st_dev,a.st_ino,a.st_size):raise Conflict()
            # Private app-owned dirs, no untrusted writers; never overwrite existing destination.
            rename_noreplace(src,dest,item['id'])
            os.fsync(src);os.fsync(dest)
            inspect(dest,item)
        elif a is None and b is not None:
            # Exact inode already moved by this durable executing plan.
            pass
        else:raise Conflict()
        state='quarantine' if p['operation']=='quarantine' else 'active'
        c.execute('UPDATE simba_managed_temp SET state=%s,revision=revision+1 WHERE id=%s',(state,item['id']))
        c.execute("UPDATE simba_managed_temp_plan SET state='done' WHERE id=%s",(token,))
        c.execute("INSERT INTO simba_disk_operation(actor,ts,action,target,result) VALUES(%s,%s,%s,%s,'ok')",(u['id'],int(time.time()),'managed_temp.'+p['operation'],item['id']))
    return dict(ok=True,operation=p['operation'],bytes=item['size_bytes'],release_bytes=0)
# Test-only fixture writer; no HTTP path and cannot operate against production DB.
def register_fixture(c,raw):
    if not c.info.dbname.startswith('simba_dsk_quota_') or not 1<=len(raw)<=LIMIT:raise PermissionError()
    key=secrets.token_hex(16)
    with directories(c) as (source,quarantine):
        fd=os.open(key,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=source)
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno());st=os.fstat(f.fileno())
        os.fsync(source)
    c.execute("""INSERT INTO simba_managed_temp(id,kind,size_bytes,sha256,device,inode,created)
      VALUES(%s,'synthetic_test',%s,%s,%s,%s,%s)""",(key,len(raw),hashlib.sha256(raw).hexdigest(),st.st_dev,st.st_ino,int(time.time())))
    return key
