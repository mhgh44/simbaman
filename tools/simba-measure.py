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
    return rows,int(lines[-1].split()[0])
def collect(previous=None):
    f=os.statvfs(APP)
    now=int(time.time())
    total=f.f_blocks*f.f_frsize
    d=dict(ts=now,total=total,used=(f.f_blocks-f.f_bfree)*f.f_frsize,
      available=f.f_bavail*f.f_frsize,reserved=(f.f_bfree-f.f_bavail)*f.f_frsize,inodes=f.f_files,ifree=f.f_favail)
    prev=previous or {}
    if prev.get('total')==total and now-prev.get('inventory_ts',0)<86400:
        for k in ('app','tools','backup','copies','count','inventory_ts','diagnostics','stage_bytes'):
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
        d.update(inventory_ts=now,copies=rows[:30],count=len(rows),diagnostics=sorted(set(errors)))
    # Discard history copied from different filesystem; bounded 366d.
    history=prev.get('history',[]) if prev.get('total')==total else []
    h=[x for x in history if isinstance(x,list) and len(x)==4 and x[0]>now-366*86400 and x[0]//900!=now//900]
    h.append([now,d['used'],d['available'],d.get('backup')])
    d['history']=h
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
