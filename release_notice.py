"""Operator-only release publication. No startup hook or public HTTP endpoint."""
import argparse, os, re, json, subprocess, sys
from pathlib import Path
import ntf_engine as ntf
ROOT=Path('/opt/simba')
REMOTE='https://github.com/mhgh44/simbaman.git'
BRANCH='refs/heads/main'
VERSION=re.compile(r'([1-9][0-9]{0,5})(?:-ux([1-9][0-9]{0,5}))?\Z')
COMMIT=re.compile(r'[0-9a-f]{40}\Z')
KEY='action:release:'

def version_parts(v):
    m=VERSION.fullmatch(v)
    if not m or int(m[1])<89:raise ValueError('release version must be 89 or newer')
    return int(m[1]),int(m[2] or 0)

def build_text(version,notes):
    version_parts(version)
    if not isinstance(notes,list) or not 1<=len(notes)<=5:raise ValueError('1-5 reviewed public release notes required')
    normalized=[]
    for note in notes:
        if not isinstance(note,str) or not 1<=len(note.strip())<=180 or any(ord(x)<32 for x in note):raise ValueError('invalid release note')
        if re.search(r'https?://|\b(?:password|token|secret|api[_ -]?key)\s*[:=]|(?:رمز عبور|کلید محرمانه)\s*[:=]',note,re.I):raise ValueError('no links or credentials in release notes')
        normalized.append(note.strip())
    return 'سیمبا به نسخه '+version+' به‌روزرسانی شد.\n'+'\n'.join('• '+n for n in normalized)

def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_release_notice(
       version text PRIMARY KEY, major int NOT NULL, revision int NOT NULL,
       commit_sha text NOT NULL UNIQUE, text text NOT NULL, published bigint NOT NULL,
       recipients int NOT NULL DEFAULT 0, UNIQUE(major,revision))""")

def event_authorized(c,e):
    if not ntf.actor(c,e['uid']) or e['entity_id']!='' or e['source_project']!='' or not e['dedupe'].startswith(KEY):return False
    if not c.execute("SELECT to_regclass('simba_release_notice') AS t").fetchone()['t']:return False
    version=e['dedupe'][len(KEY):]
    row=c.execute('SELECT text FROM simba_release_notice WHERE version=%s',(version,)).fetchone()
    return bool(row and row['text']==e['text'])

def publish_verified(c,version,commit,notes):
    """Call only after external health/Git checks. All recipients committed atomically."""
    major,revision=version_parts(version)
    if not COMMIT.fullmatch(commit):raise ValueError('invalid SHA')
    text=build_text(version,notes)
    c.execute('SELECT pg_advisory_xact_lock(87900189)')
    ensure(c)
    old=c.execute('SELECT * FROM simba_release_notice WHERE version=%s',(version,)).fetchone()
    if old:
        if old['commit_sha']!=commit or old['text']!=text:raise ValueError('release already published with different content')
        return dict(version=version,recipients=old['recipients'],already_published=True)
    latest=c.execute('SELECT major,revision FROM simba_release_notice ORDER BY major DESC,revision DESC LIMIT 1').fetchone()
    if latest and (major,revision)<=(latest['major'],latest['revision']):raise ValueError('rollback or stale version; no publication')
    c.execute('INSERT INTO simba_release_notice(version,major,revision,commit_sha,text,published) VALUES(%s,%s,%s,%s,%s,%s)',(version,major,revision,commit,text,ntf.now()))
    users=c.execute('SELECT id FROM users WHERE active=1 ORDER BY id FOR SHARE').fetchall()
    recipients=0
    for u in users:
        if ntf.publish(c,u['id'],'release','release','',text,KEY+version,defer=True):recipients+=1
    c.execute('UPDATE simba_release_notice SET recipients=%s WHERE version=%s',(recipients,version))
    return dict(version=version,recipients=recipients,already_published=False)

def cmd(*args):
    return subprocess.check_output(args,timeout=45)

def verify_deployment(version,commit,repo):
    version_parts(version)
    if os.geteuid()!=0 or Path(__file__).resolve().parent!=ROOT:raise ValueError('production root deployment operator only')
    if not COMMIT.fullmatch(commit):raise ValueError('invalid SHA')
    if cmd('git','-C',repo,'rev-parse','HEAD').decode().strip()!=commit:raise ValueError('checkout mismatch')
    remote=cmd('git','ls-remote',REMOTE,BRANCH).decode().strip().split()
    if remote!=[commit,BRANCH]:raise ValueError('remote push not verified')
    host=os.environ.get('SIMBA_RELEASE_HOST','')
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?\.[a-z]{2,63}',host) or '..' in host or host=='simba.example.invalid':
        raise ValueError('explicit HTTPS release host required')
    # Public repository uses a reviewed single hostname placeholder; compare every
    # deployed changed file after that exact transformation and nothing else.
    for f in ('index.html','release_notice.py','ntf_engine.py','notification-ui.js','user_enforce.py','calendar-ui.js','calendar-ui.css','sw.js'):
        expected=(ROOT/f).read_bytes().replace(host.encode('ascii'),b'simba.example.invalid')
        if cmd('git','-C',repo,'show',commit+':'+f)!=expected:raise ValueError('deployed source mismatch: '+f)
    for service in ('simba.service','simba-qwen-local.service'):
        if cmd('systemctl','is-active',service).strip()!=b'active':raise ValueError('service unhealthy')
    marker=('/style.css?v='+version+'"').encode()
    if marker not in (ROOT/'index.html').read_bytes():raise ValueError('local version mismatch')
    served=cmd('curl','--fail','--silent','--show-error','--max-time','15','--resolve',host+':443:127.0.0.1','https://'+host+'/')
    if marker not in served:raise ValueError('live HTTPS version mismatch')

def main():
    if len(sys.argv)==2 and sys.argv[1]=='--local-peer-commit':
        import pwd, psycopg
        if os.geteuid()!=pwd.getpwnam('simba').pw_uid or Path(__file__).resolve().parent!=ROOT:raise ValueError('local service only')
        d=json.load(sys.stdin)
        with psycopg.connect(dbname='simba',row_factory=psycopg.rows.dict_row) as c:
            result=publish_verified(c,d['version'],d['commit'],d['notes'])
        print(json.dumps(result,ensure_ascii=False));return
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--version',required=True);p.add_argument('--commit',required=True)
    p.add_argument('--repo',required=True);p.add_argument('--note',action='append',required=True)
    a=p.parse_args()
    build_text(a.version,a.note)
    verify_deployment(a.version,a.commit,a.repo)
    payload=json.dumps(dict(version=a.version,commit=a.commit,notes=a.note),ensure_ascii=False).encode()
    subprocess.run(['runuser','-u','simba','--','/usr/bin/python3','-B',str(ROOT/'release_notice.py'),'--local-peer-commit'],input=payload,check=True,timeout=60)
if __name__=='__main__':main()
