"""Fixed allowlist, metadata only, no deletion. Deploy via existing timer after review."""
import os,json,time,subprocess
from pathlib import Path
OUT=Path('/var/lib/simba-measure')
ROOT=Path('/opt')
APP=ROOT/'simba'
BACK=Path('/var/backups')
TOOLS=ROOT/'simba-tools'
LEGACY_BACK=TOOLS/'v5'/'snapshots'
def du(p):
    """Allocated bytes, stay on filesystem; never follow symlinks."""
    if p.is_symlink() or not p.exists(): return None
    r=subprocess.run(['/usr/bin/du','-sx','-B1','--',str(p)],capture_output=True,timeout=25,check=False)
    if r.returncode: return None
    return int(r.stdout.split()[0])
# Daily bounded checksum verification for exact release snapshot payloads.
# Never expose path, report text, hash, credentials, or raw file data.
import stat,hashlib,re,datetime
VERIFY_BUDGET=32*1024*1024
VERIFY_COUNT=10
PAYLOADS=('source.tar.gz','db.dump')
HEX=re.compile(r'^[0-9a-f]{64}$')
def _open_regular(dfd,name,max_size=None):
    if name not in (*PAYLOADS,'SHA256SUMS','RESTORE-EVIDENCE.json'):raise ValueError()
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=dfd)
    try:
        s=os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=0 or stat.S_IMODE(s.st_mode)&0o022 or (max_size is not None and s.st_size>max_size):
            raise ValueError('unsafe payload')
        return fd,s
    except Exception:os.close(fd);raise
def _small(dfd,name,max_size=4096):
    fd,s=_open_regular(dfd,name,max_size)
    with os.fdopen(fd,'rb') as f:
        data=f.read(max_size+1)
        if len(data)!=s.st_size:raise ValueError('changed file')
        return data
def verify_backup(path,budget,now):
    result=dict(validation='unknown',checked_at=None,restore_status='unknown',restored_at=None)
    used=0
    try:
        dfd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            st=os.fstat(dfd)
            if st.st_uid!=0 or stat.S_IMODE(st.st_mode)&0o022:return result,used
            entries={}
            for line in _small(dfd,'SHA256SUMS').decode('ascii').splitlines():
                parts=line.split()
                if len(parts)!=2 or not HEX.fullmatch(parts[0]) or parts[1] not in PAYLOADS or parts[1] in entries:raise ValueError()
                entries[parts[1]]=parts[0]
            if set(entries)!=set(PAYLOADS):return result,used
            sizes={}
            latest=0
            for name in PAYLOADS:
                fd,s=_open_regular(dfd,name)
                os.close(fd);sizes[name]=s.st_size;latest=max(latest,int(s.st_mtime))
            if sum(sizes.values())>budget:return result,used
            for name in PAYLOADS:
                fd,s=_open_regular(dfd,name)
                h=hashlib.sha256()
                with os.fdopen(fd,'rb') as f:
                    while True:
                        block=f.read(65536)
                        if not block:break
                        used+=len(block)
                        if used>budget:raise ValueError('budget')
                        h.update(block)
                    end=os.fstat(f.fileno())
                if (end.st_size,end.st_mtime_ns,end.st_ino)!=(s.st_size,s.st_mtime_ns,s.st_ino) or s.st_size!=sizes[name]:raise ValueError('changed file')
                if h.hexdigest()!=entries[name]:
                    result.update(validation='mismatch',checked_at=now);return result,used
            result.update(validation='verified',checked_at=now,payload_bytes=sum(sizes.values()))
            # Only structured, root-owned evidence tied to both exact verified hashes.
            try:
                ev=json.loads(_small(dfd,'RESTORE-EVIDENCE.json'))
                if set(ev)=={'version','method','success','source_sha256','db_sha256','restored_at'} and ev['version']==1 and ev['method']=='isolated_pg_restore' and ev['success'] is True and ev['source_sha256']==entries[PAYLOADS[0]] and ev['db_sha256']==entries[PAYLOADS[1]] and type(ev['restored_at']) is int and latest-2<=ev['restored_at']<=now:
                    result.update(restore_status='verified',restored_at=ev['restored_at'])
            except (OSError,ValueError,TypeError,KeyError):pass
            return result,used
        finally:os.close(dfd)
    except (OSError,ValueError,UnicodeError,TypeError):return result,used
def backup_job(now):
    result=dict(status='unknown',checked_at=now,completed_at=None)
    try:
        r=subprocess.run(['/usr/bin/systemctl','show','simba-v5-backup.service','--property=Result','--property=ExecMainStatus','--property=ExecMainExitTimestamp'],capture_output=True,timeout=3,check=True,env={**os.environ,'TZ':'UTC','LC_ALL':'C'})
        kv=dict(x.split('=',1) for x in r.stdout.decode('utf-8','replace').splitlines() if '=' in x)
        ts=kv.get('ExecMainExitTimestamp','')
        if not ts:return result
        completed=int(datetime.datetime.strptime(ts,'%a %Y-%m-%d %H:%M:%S UTC').replace(tzinfo=datetime.timezone.utc).timestamp())
        result.update(status='success' if kv.get('Result')=='success' and kv.get('ExecMainStatus')=='0' else 'failed',completed_at=completed)
    except (OSError,ValueError,subprocess.SubprocessError):pass
    return result

def backups():
    paths=[]
    for parent in (BACK,LEGACY_BACK):
        if not parent.is_dir() or parent.is_symlink(): continue
        for p in parent.iterdir():
            if p.is_symlink() or not p.name.startswith('simba-'):continue
            if (p.is_dir() and parent==BACK) or (p.is_file() and p.suffix in ('.dump','.gz','.sql','.zip')): paths.append(p)
    paths=sorted(paths,key=lambda p:p.stat().st_mtime,reverse=True)
    if len(paths)>500: raise ValueError('inventory_limit')
    if not paths:return [],0
    # One bounded du call; hard-linked blocks are counted once across backup sets.
    r=subprocess.run(['/usr/bin/du','-scx','-B1','--']+[str(p) for p in paths],capture_output=True,timeout=25,check=True)
    lines=r.stdout.splitlines()
    if len(lines)!=len(paths)+1:raise ValueError('inventory_incomplete')
    rows=[dict(time=int(p.stat().st_mtime),bytes=int(line.split()[0]),kind='set' if p.is_dir() else 'file',validated=None) for p,line in zip(paths,lines)]
    remaining=VERIFY_BUDGET;checked=0;now=int(time.time())
    for path,row in zip(paths,rows):
        if path.is_dir() and checked<VERIFY_COUNT and remaining>0:
            metadata,used=verify_backup(path,remaining,now);remaining=max(0,remaining-used);checked+=1;row.update(metadata)
        else:row.update(validation='unknown',restore_status='unknown',checked_at=None,restored_at=None)
    return rows,int(lines[-1].split()[0])
def collect(previous=None):
    f=os.statvfs(APP)
    now=int(time.time())
    total=f.f_blocks*f.f_frsize
    d=dict(ts=now,total=total,used=(f.f_blocks-f.f_bfree)*f.f_frsize,
      available=f.f_bavail*f.f_frsize,reserved=(f.f_bfree-f.f_bavail)*f.f_frsize,inodes=f.f_files,ifree=f.f_favail)
    prev=previous or {}
    if prev.get('total')==total and prev.get('inventory_schema')==2 and now-prev.get('inventory_ts',0)<86400:
        for k in ('app','tools','backup','copies','count','inventory_ts','diagnostics','stage_bytes','inventory_schema'):
            if k in prev: d[k]=prev[k]
    else:
        errors=[]
        def safe(p,label):
            try: value=du(p)
            except (OSError,ValueError,subprocess.TimeoutExpired): value=None
            if value is None: errors.append(label)
            return value
        d['app']=safe(APP,'app')
        d['tools']=safe(TOOLS,'tools')
        d['stage_bytes']=None # avoid scanning all /opt production and test trees
        errors.append('stage_not_measured')
        try: rows,backup=backups()
        except (OSError,ValueError,subprocess.SubprocessError): rows=[];backup=None;errors.append('backup_inventory')
        d['backup']=backup
        try: legacy_exists=LEGACY_BACK.exists() and not LEGACY_BACK.is_symlink()
        except OSError:legacy_exists=False;errors.append('legacy_backup')
        if legacy_exists:
            legacy=safe(LEGACY_BACK,'legacy_backup')
            if legacy is not None and d['tools'] is not None:d['tools']=max(0,d['tools']-legacy)
        d.update(inventory_schema=2,inventory_ts=now,copies=rows[:30],count=len(rows),diagnostics=sorted(set(errors)))
    # Discard history copied from different filesystem; bounded 366d.
    history=prev.get('history',[]) if prev.get('total')==total else []
    h=[x for x in history if isinstance(x,list) and len(x)==4 and x[0]>now-366*86400 and x[0]//900!=now//900]
    h.append([now,d['used'],d['available'],d.get('backup')])
    d['history']=h
    d['backup_service']=backup_job(now)
    return d
def main():
    file=OUT/'status.json'
    try: prev=json.loads(file.read_text())
    except (OSError,ValueError): prev=None
    d=collect(prev)
    # Existing root-owned directory, file readable only by group; never write arbitrary paths.
    import grp,tempfile
    fd,p=tempfile.mkstemp(prefix='sample-',dir=OUT)
    try:
        os.fchmod(fd,0o640)
        os.fchown(fd,0,grp.getgrnam('simba').gr_gid)
        with os.fdopen(fd,'w') as stream:
            json.dump(d,stream);stream.flush();os.fsync(stream.fileno())
        os.replace(p,file)
    finally:
        if os.path.exists(p): os.unlink(p)
if __name__=='__main__': main()
