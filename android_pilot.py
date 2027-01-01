"""Authenticated distribution of the current native Android pilot; no client-supplied paths."""
import hashlib
import json
import os
import re
import stat
from pathlib import Path

# Sibling of the authenticated application checkout; independent of code deployment.
ROOT=Path(__file__).resolve().parent.parent/'simba-android-releases'
PACKAGE='ir.simbaman.android.pilot'
SIGNER='30cf5ad77931e4c74f24461350c821fd7e2a53ac870e4b48ae1c185e4d02832d'
MAX_APK=25*1024*1024
KEYS={'schema','package','version_name','version_code','size_bytes','sha256','signer_sha256'}
APK_PATH=re.compile(r'/android-pilot/app-([1-9][0-9]{0,9})[.]apk')
VERSION=re.compile(r'[0-9]{1,6}[.][0-9]{1,6}[.][0-9]{1,6}-pilot')
DIGEST=re.compile(r'[0-9a-f]{64}')

def unique_pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError('duplicate metadata field')
        result[key]=value
    return result

def trusted(st,directory=False):
    return st.st_uid==0 and not st.st_mode&0o022 and (stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode))

def read_file(root_fd,name,limit):
    # The only names passed here are latest.json and a filename constructed
    # from validated, root-owned metadata. No file or symlink traversal.
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=root_fd)
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not trusted(st) or not 1<=st.st_size<=limit:raise ValueError('invalid release file')
        data=f.read(limit+1)
        if len(data)!=st.st_size:raise ValueError('unexpected release size')
        return data

def latest():
    root_fd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        if not trusted(os.fstat(root_fd),True):raise ValueError('invalid release directory')
        d=json.loads(read_file(root_fd,'latest.json',4096),object_pairs_hook=unique_pairs)
        if not isinstance(d,dict) or set(d)!=KEYS:raise ValueError('invalid release metadata')
        if type(d['schema']) is not int or d['schema']!=1 or d['package']!=PACKAGE or d['signer_sha256']!=SIGNER:raise ValueError('invalid release identity')
        if type(d['version_code']) is not int or not 1<=d['version_code']<=2147483647:raise ValueError('invalid release code')
        if not isinstance(d['version_name'],str) or not VERSION.fullmatch(d['version_name']):raise ValueError('invalid release version')
        if type(d['size_bytes']) is not int or not 1<=d['size_bytes']<=MAX_APK:raise ValueError('invalid release length')
        if not isinstance(d['sha256'],str) or not DIGEST.fullmatch(d['sha256']):raise ValueError('invalid release digest')
        raw=read_file(root_fd,'app-'+str(d['version_code'])+'.apk',MAX_APK)
        if len(raw)!=d['size_bytes'] or raw[:4]!=bytes((80,75,3,4)) or hashlib.sha256(raw).hexdigest()!=d['sha256']:raise ValueError('release digest mismatch')
        return d,raw
    finally:
        os.close(root_fd)

def handle(handler,path):
    match=APK_PATH.fullmatch(path)
    if path!='/android-pilot/latest.json' and not match:return handler.send(None,404,cache_control='no-store')
    try:d,raw=latest()
    except (OSError,ValueError,TypeError,KeyError,UnicodeError):return handler.send(None,404,cache_control='no-store')
    if path=='/android-pilot/latest.json':return handler.send(d,cache_control='no-store')
    if match[1]!=str(d['version_code']):return handler.send(None,404,cache_control='private, no-store')
    filename='SimbaMan-Android-'+d['version_name']+'.apk'
    return handler.send(raw,200,'application/vnd.android.package-archive',extra_headers={'Content-Disposition':'attachment; filename="'+filename+'"','X-Content-Type-Options':'nosniff'},cache_control='private, no-store')


def alarm_plan(c,uid,now):
    import ntf_engine
    rows=ntf_engine.reminders(c,uid,alarm_window=(now,now+86400))
    items=[]
    for r in rows:
        if r['active'] is not True or type(r['id']) is not int or r['id']<=0 or type(r['next_ts']) is not int or not now<r['next_ts']<=now+86400:continue
        try:ntf_engine.task_for_reminder(c,uid,r['task'])
        except (ValueError,PermissionError):continue
        items.append({'id':r['id'],'when':r['next_ts']})
    visible=ntf_engine.history(c,uid,limit=100,ids_only=True)['events']
    event_ids=[e['id'] for e in visible if type(e['id']) is int and e['id']>0]
    unread=sorted(e['id'] for e in visible if type(e['id']) is int and e['id']>0 and e['read'] is False)
    return {'schema':1,'uid':str(uid),'items':items,'event_cursor':max(event_ids,default=0),'unread_ids':unread}
