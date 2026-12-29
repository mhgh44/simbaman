"""Scoped task discussion, attachment retention, audit; no external sends."""
import base64,binascii,datetime,decimal,hashlib,io,json,re,secrets,unicodedata,zipfile
from pathlib import PurePath
from urllib.parse import quote
from psycopg.types.json import Jsonb
from PIL import Image,UnidentifiedImageError

READ={'owner','admin','manager','member','viewer'}
WRITE={'owner','admin','manager','member'}
ADMIN={'owner','admin'}
CHANNELS={'web','bale','mcp','automation','offline','assistant','system','unknown'}
ID=re.compile(r'[A-Za-z0-9_-]{1,128}\Z')
PID=re.compile(r'[1-9][0-9]{0,18}\Z')
MAX_COMMENT=5000
MAX_MENTIONS=20
MAX_FILE=10*1024*1024
MAX_USER_BYTES=100*1024*1024
MAX_TASK_BYTES=200*1024*1024
MAX_TASK_FILES=200
MAX_AUDIT_BYTES=16*1024*1024
LOCK=735126
class ConflictError(RuntimeError):pass

def ensure(db):
    db.execute("""CREATE TABLE IF NOT EXISTS tsk_disc_thread(
      id bigserial PRIMARY KEY, task text NOT NULL, project text NOT NULL DEFAULT '',
      created_by bigint NOT NULL, created timestamptz NOT NULL DEFAULT now(),
      resolved boolean NOT NULL DEFAULT false, resolved_by bigint,resolved_at timestamptz);
    CREATE INDEX IF NOT EXISTS tsk_disc_thread_task ON tsk_disc_thread(task,project,id DESC);
    CREATE TABLE IF NOT EXISTS tsk_disc_comment(
      id bigserial PRIMARY KEY, thread bigint NOT NULL REFERENCES tsk_disc_thread(id),
      actor bigint NOT NULL, body text NOT NULL, mentions jsonb NOT NULL DEFAULT '[]',
      rev integer NOT NULL DEFAULT 1 CHECK(rev>0), deleted boolean NOT NULL DEFAULT false,
      created timestamptz NOT NULL DEFAULT now(),updated timestamptz,updated_by bigint);
    CREATE INDEX IF NOT EXISTS tsk_disc_comment_thread ON tsk_disc_comment(thread,id);
    CREATE TABLE IF NOT EXISTS tsk_disc_comment_history(
      id bigserial PRIMARY KEY,comment bigint NOT NULL REFERENCES tsk_disc_comment(id),
      rev integer NOT NULL,body text NOT NULL,mentions jsonb NOT NULL,
      deleted boolean NOT NULL,replaced_by bigint NOT NULL,action text NOT NULL,
      replaced_at timestamptz NOT NULL DEFAULT now(),UNIQUE(comment,rev));
    CREATE TABLE IF NOT EXISTS tsk_disc_thread_state(
      id bigserial PRIMARY KEY,thread bigint NOT NULL REFERENCES tsk_disc_thread(id),
      actor bigint NOT NULL,action text NOT NULL CHECK(action IN ('resolve','reopen')),
      created timestamptz NOT NULL DEFAULT now());
    CREATE INDEX IF NOT EXISTS tsk_disc_thread_state_idx ON tsk_disc_thread_state(thread,id);
    CREATE TABLE IF NOT EXISTS tsk_disc_notice(
      id bigserial PRIMARY KEY,task text NOT NULL,project text NOT NULL,
      thread bigint NOT NULL REFERENCES tsk_disc_thread(id),comment bigint NOT NULL REFERENCES tsk_disc_comment(id),
      actor bigint NOT NULL,recipient bigint NOT NULL,rev integer NOT NULL,
      kind text NOT NULL DEFAULT 'mention',status text NOT NULL DEFAULT 'pending'
      CHECK(status IN ('pending','cancelled','sent')),created timestamptz NOT NULL DEFAULT now(),
      updated timestamptz,UNIQUE(comment,recipient,rev,kind));
    CREATE INDEX IF NOT EXISTS tsk_disc_notice_pending ON tsk_disc_notice(id) WHERE status='pending';
    CREATE TABLE IF NOT EXISTS tsk_disc_attachment(
      id text PRIMARY KEY,task text NOT NULL,project text NOT NULL,owner bigint NOT NULL,
      name text NOT NULL,mime text NOT NULL,body bytea NOT NULL,byte_count bigint NOT NULL CHECK(byte_count>0),
      sha256 text NOT NULL,created timestamptz NOT NULL DEFAULT now(),deleted boolean NOT NULL DEFAULT false,
      deleted_by bigint,deleted_at timestamptz,CHECK(octet_length(body)=byte_count));
    CREATE INDEX IF NOT EXISTS tsk_disc_attachment_task ON tsk_disc_attachment(task,project,created DESC,id);
    CREATE INDEX IF NOT EXISTS tsk_disc_attachment_owner ON tsk_disc_attachment(owner);
    CREATE TABLE IF NOT EXISTS tsk_disc_audit(
      id bigserial PRIMARY KEY,task text NOT NULL,project_before text,project_after text,
      actor bigint,channel text NOT NULL,kind text NOT NULL,changes jsonb NOT NULL,
      created timestamptz NOT NULL DEFAULT now());
    CREATE INDEX IF NOT EXISTS tsk_disc_audit_task ON tsk_disc_audit(task,id DESC);
    """)

def ident(v):
    if type(v) is not str or not ID.fullmatch(v):raise ValueError('invalid identifier')
    return v
def number(v,what='id'):
    if type(v) is int:n=v
    elif type(v) is str and PID.fullmatch(v):n=int(v)
    else:raise ValueError('invalid '+what)
    if not 0<n<=9223372036854775807:raise ValueError('invalid '+what)
    return n
def project_id(v):
    if v is None or v=='':return ''
    s=str(v)
    if not PID.fullmatch(s) or int(s)>9223372036854775807:raise ValueError('invalid project')
    return s
def task_project(task):return project_id(task.get('project'))
def auth_user(db,u,lock=False):
    uid=number(u['id'] if isinstance(u,dict) else u,'user')
    row=db.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1'+(' FOR SHARE' if lock else ''),(uid,)).fetchone()
    if not row or row['role'] not in READ:raise PermissionError('task discussion unavailable')
    return dict(row)
def project_allowed(db,user,pid,lock=False):
    if not pid:return True
    p=db.execute('SELECT id,restricted FROM projects WHERE id=%s'+(' FOR SHARE' if lock else ''),(number(pid,'project'),)).fetchone()
    if not p:return False
    if not p['restricted'] or user['role'] in ADMIN:return True
    return bool(db.execute('SELECT 1 FROM project_members WHERE project=%s AND uid=%s'+(' FOR SHARE' if lock else ''),(p['id'],user['id'])).fetchone())
def visible_projects(db,user):
    rows=db.execute("""SELECT p.id FROM projects p WHERE NOT p.restricted OR %s IN ('owner','admin')
       OR EXISTS(SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=%s)""",(user['role'],user['id']))
    return ['']+[str(r['id']) for r in rows]
def scope(db,u,task_id,write=False,lock=False):
    tid=ident(task_id);user=auth_user(db,u,lock)
    if write and user['role'] not in WRITE:raise PermissionError('read only')
    row=db.execute("SELECT id,payload FROM entities WHERE kind='tasks' AND id=%s"+(' FOR SHARE' if lock else ''),(tid,)).fetchone()
    if not row or not isinstance(row['payload'],dict):raise PermissionError('task unavailable')
    task=row['payload'];pid=task_project(task)
    if not project_allowed(db,user,pid,lock):raise PermissionError('task unavailable')
    return dict(task=task,project=pid,user=user,id=tid)
def original_scope(db,sc,pid,lock=False):
    # Check current and original projects, preventing private -> public leaks.
    if not project_allowed(db,sc['user'],pid,lock):raise PermissionError('record unavailable')
def _normalize(s):
    if not isinstance(s,str):raise ValueError('query')
    return ' '.join(s.translate(str.maketrans('يك\u200c۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک 01234567890123456789')).casefold().split())
def eligible_mentions(db,sc,source_project,ids=None,q=None,limit=20):
    current=sc['project'];source=source_project
    where="""v.active=1 AND v.role IN ('owner','admin','manager','member','viewer')
    AND (%s='' OR EXISTS(SELECT 1 FROM projects p WHERE p.id::text=%s AND
      (NOT p.restricted OR v.role IN ('owner','admin') OR EXISTS(SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=v.id))))
    AND (%s='' OR EXISTS(SELECT 1 FROM projects p WHERE p.id::text=%s AND
      (NOT p.restricted OR v.role IN ('owner','admin') OR EXISTS(SELECT 1 FROM project_members m WHERE m.project=p.id AND m.uid=v.id))))"""
    params=[current,current,source,source]
    if ids is not None:
        if not ids:return []
        where+=' AND v.id=ANY(%s)';params.append(list(ids));limit=min(len(ids),2000)
    if q is not None:
        where+=" AND strpos(lower(translate(v.name,'يك','یک')),%s)>0";params.append(q)
    params.append(limit)
    return [dict(id=str(r['id']),label=r['name']) for r in db.execute('SELECT v.id,v.name FROM users v WHERE '+where+' ORDER BY v.name,v.id LIMIT %s',tuple(params))]
def mention_candidates(db,u,task_id,q='',limit=20):
    sc=scope(db,u,task_id,write=True);query=_normalize(q)
    if len(query)>100 or type(limit) is not int or not 1<=limit<=50:raise ValueError('query')
    return dict(items=eligible_mentions(db,sc,sc['project'],q=query,limit=limit))
def _mention_ids(db,sc,source_project,raw):
    if raw is None:return []
    if not isinstance(raw,list) or len(raw)>MAX_MENTIONS:raise ValueError('mentions')
    ids=list(dict.fromkeys(number(x,'mention') for x in raw))
    found=eligible_mentions(db,sc,source_project,ids=ids)
    if {int(r['id']) for r in found}!=set(ids):raise PermissionError('mention unavailable')
    return ids
def _body(d):
    body=d.get('text')
    if not isinstance(body,str) or not body.strip() or len(body)>MAX_COMMENT or '\x00' in body:raise ValueError('comment length')
    return body.strip()
def _json_value(v):
    if isinstance(v,(datetime.date,datetime.datetime,datetime.time)):return v.isoformat()
    if isinstance(v,decimal.Decimal):return str(v)
    raise TypeError('audit value is not JSON')
def audit_event(db,task_id,project_before,project_after,actor,channel,kind,changes):
    """Same transaction; no commit. None scope=nonexistent, empty=public."""
    tid=ident(task_id);before=None if project_before is None else project_id(project_before);after=None if project_after is None else project_id(project_after)
    if before is None and after is None:raise ValueError('audit scope')
    if actor is not None:actor=number(actor,'actor')
    if channel not in CHANNELS or type(kind) is not str or not re.fullmatch(r'[A-Za-z0-9._-]{1,80}',kind) or not isinstance(changes,dict):raise ValueError('audit event')
    raw=json.dumps(changes,ensure_ascii=False,separators=(',',':'),default=_json_value,allow_nan=False)
    if len(raw.encode('utf-8'))>MAX_AUDIT_BYTES:raise ValueError('audit size')
    if not changes:return None
    return db.execute('INSERT INTO tsk_disc_audit(task,project_before,project_after,actor,channel,kind,changes) VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id',
        (tid,before,after,actor,channel,kind,Jsonb(json.loads(raw)))).fetchone()['id']
def audit_changes(db,old,new,actor,channel='unknown'):
    """Call after promotion rules before canonical workspace update."""
    prior={x['id']:x for x in old.get('tasks',[])};current={x['id']:x for x in new.get('tasks',[])};n=0
    for tid in sorted(set(prior)|set(current)):
        a=prior.get(tid);b=current.get(tid)
        if a==b:continue
        changes={};pa=a or {};pb=b or {}
        for key in sorted((set(pa)|set(pb))-{'id'}):
            if key not in pa or key not in pb or pa[key]!=pb[key]:
                changes[key]=dict(before=pa.get(key),after=pb.get(key),before_present=key in pa,after_present=key in pb)
        kind='task.create' if a is None else 'task.delete' if b is None else 'task.update'
        if not changes:changes={'id':dict(before=tid if a else None,after=tid if b else None)}
        audit_event(db,tid,task_project(a) if a is not None else None,task_project(b) if b is not None else None,actor,channel,kind,changes);n+=1
    return n
def _audit_local(db,sc,source,channel,kind,changes):
    return audit_event(db,sc['id'],source,sc['project'],sc['user']['id'],channel,kind,changes)
def _thread(db,sc,value,lock=True):
    tid=number(value,'thread')
    row=db.execute('SELECT id,task,project,created_by,resolved FROM tsk_disc_thread WHERE id=%s AND task=%s'+(' FOR UPDATE' if lock else ''),(tid,sc['id'])).fetchone()
    if not row:raise PermissionError('thread unavailable')
    original_scope(db,sc,row['project'],lock)
    return row
def _comment(db,sc,thread,value,lock=True):
    cid=number(value,'comment')
    row=db.execute('SELECT id,actor,body,mentions,rev,deleted FROM tsk_disc_comment WHERE id=%s AND thread=%s'+(' FOR UPDATE' if lock else ''),(cid,thread['id'])).fetchone()
    if not row:raise PermissionError('comment unavailable')
    return row
def _intent(db,sc,thread,comment,rev,ids,prior=()):
    added=set(ids)-set(prior)-{sc['user']['id']};removed=set(prior)-set(ids)
    if removed:db.execute("UPDATE tsk_disc_notice SET status='cancelled',updated=now() WHERE comment=%s AND recipient=ANY(%s) AND status='pending'",(comment,list(removed)))
    for uid in sorted(added):
        db.execute("""INSERT INTO tsk_disc_notice(task,project,thread,comment,actor,recipient,rev) VALUES(%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT(comment,recipient,rev,kind) DO NOTHING""",(sc['id'],thread['project'],thread['id'],comment,sc['user']['id'],uid,rev))
def _comment_add(db,sc,thread,text,ids,channel,kind):
    row=db.execute('INSERT INTO tsk_disc_comment(thread,actor,body,mentions) VALUES(%s,%s,%s,%s) RETURNING id,rev',(thread['id'],sc['user']['id'],text,Jsonb(ids))).fetchone()
    _intent(db,sc,thread,row['id'],row['rev'],ids)
    _audit_local(db,sc,thread['project'],channel,kind,{'comment':{'before':None,'after':dict(id=row['id'],thread=thread['id'],rev=row['rev'])}})
    return dict(ok=True,id=row['id'],thread=thread['id'],comment=row['id'],rev=row['rev'])
def _archive_comment(db,row,actor,action):
    db.execute('INSERT INTO tsk_disc_comment_history(comment,rev,body,mentions,deleted,replaced_by,action) VALUES(%s,%s,%s,%s,%s,%s,%s)',
        (row['id'],row['rev'],row['body'],Jsonb(row['mentions']),row['deleted'],actor,action))

def _file_name(value):
    if not isinstance(value,str):raise ValueError('file name')
    name=unicodedata.normalize('NFC',value.strip())
    if not name or len(name)>240 or name in ('.','..') or any(c in name for c in ('/','\\','\x00','\r','\n')) or any(unicodedata.category(c) in ('Cc','Cf') and c not in ('\u200c','\u200d') for c in name):raise ValueError('file name')
    return name
MIMES={
 '.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.gif':'image/gif','.webp':'image/webp',
 '.pdf':'application/pdf','.txt':'text/plain','.md':'text/markdown','.csv':'text/csv','.json':'application/json','.zip':'application/zip',
 '.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
 '.xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
 '.pptx':'application/vnd.openxmlformats-officedocument.presentationml.presentation'}
IMAGES={'image/png':'PNG','image/jpeg':'JPEG','image/gif':'GIF','image/webp':'WEBP'}
OFFICE={MIMES['.docx']:'word/document.xml',MIMES['.xlsx']:'xl/workbook.xml',MIMES['.pptx']:'ppt/presentation.xml'}
def _file_data(d):
    name=_file_name(d.get('name'));mime=MIMES.get(PurePath(name.lower()).suffix)
    if not mime:raise ValueError('unsupported file type')
    requested=d.get('mime') or 'application/octet-stream'
    if not isinstance(requested,str):raise ValueError('file MIME')
    requested=requested.lower().split(';',1)[0].strip()
    if requested not in (mime,'application/octet-stream') and not (mime in ('text/plain','text/markdown','text/csv','application/json') and requested=='text/plain'):raise ValueError('file MIME mismatch')
    raw=d.get('data')
    if not isinstance(raw,str) or len(raw)>((MAX_FILE+2)//3)*4:raise ValueError('file size')
    try:blob=base64.b64decode(raw,validate=True)
    except (binascii.Error,ValueError):raise ValueError('file encoding')
    if not 0<len(blob)<=MAX_FILE:raise ValueError('file size')
    if mime in IMAGES:
        try:
            with Image.open(io.BytesIO(blob)) as img:
                if img.format!=IMAGES[mime] or img.width>10000 or img.height>10000 or img.width*img.height>25000000:raise ValueError('invalid image')
                img.verify()
        except (UnidentifiedImageError,OSError,Image.DecompressionBombError):raise ValueError('invalid image')
    elif mime=='application/pdf':
        if not blob.startswith(b'%PDF-'):raise ValueError('invalid PDF')
    elif mime=='application/zip' or mime in OFFICE:
        try:
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                infos=z.infolist()
                if len(infos)>10000 or sum(i.file_size for i in infos)>500*1024*1024:raise ValueError('archive exceeds limit')
                names={i.filename for i in infos}
                if mime in OFFICE and ('[Content_Types].xml' not in names or OFFICE[mime] not in names or any('vbaproject.bin' in i.lower() for i in names)):raise ValueError('invalid office file')
        except (zipfile.BadZipFile,OSError):raise ValueError('invalid archive')
    else:
        try:text=blob.decode('utf-8-sig')
        except UnicodeDecodeError:raise ValueError('invalid text encoding')
        if '\x00' in text:raise ValueError('invalid text')
        if mime=='application/json':
            try:json.loads(text)
            except (ValueError,RecursionError):raise ValueError('invalid JSON')
    return name,mime,blob
def _upload(db,sc,d,channel):
    name,mime,blob=_file_data(d);uid=sc['user']['id']
    used=db.execute('SELECT coalesce(sum(byte_count),0) AS n FROM tsk_disc_attachment WHERE owner=%s',(uid,)).fetchone()['n']
    stats=db.execute('SELECT coalesce(sum(byte_count),0) AS n,count(*) AS cnt FROM tsk_disc_attachment WHERE task=%s',(sc['id'],)).fetchone()
    # Quotas include archived bytes; deletion cannot bypass retention.
    if used+len(blob)>MAX_USER_BYTES or stats['n']+len(blob)>MAX_TASK_BYTES or stats['cnt']>=MAX_TASK_FILES:raise ValueError('attachment quota')
    fid=secrets.token_hex(16);sha=hashlib.sha256(blob).hexdigest()
    db.execute('INSERT INTO tsk_disc_attachment(id,task,project,owner,name,mime,body,byte_count,sha256) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)',(fid,sc['id'],sc['project'],uid,name,mime,blob,len(blob),sha))
    info=dict(id=fid,name=name,mime=mime,size=len(blob),sha256=sha,owner=uid)
    _audit_local(db,sc,sc['project'],channel,'attachment.add',{'attachment':{'before':None,'after':info}})
    return dict(ok=True,id=fid,file=info)
def action(db,u,d,channel='web'):
    if not isinstance(d,dict):raise ValueError('action')
    op=d.get('op')
    allowed={
      'create':{'task','op','text','mentions'},
      'reply':{'task','op','thread','text','mentions'},
      'edit':{'task','op','thread','comment','rev','text','mentions'},
      'delete_comment':{'task','op','thread','comment','rev'},
      'resolve':{'task','op','thread'},
      'reopen':{'task','op','thread'},
      'upload':{'task','op','name','mime','data'},
      'delete_attachment':{'task','op','file'}}
    if type(op) is not str or op not in allowed or set(d)-allowed[op]:raise ValueError('action')
    if channel not in CHANNELS:raise ValueError('channel')
    # Serialize quota, membership changes and task moves using Simba's existing
    # write lock; in addition lock canonical rows/threads for precise ACL/revs.
    db.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
    sc=scope(db,u,d.get('task'),write=True,lock=True);uid=sc['user']['id'];role=sc['user']['role']
    if op=='create':
        text=_body(d);ids=_mention_ids(db,sc,sc['project'],d.get('mentions'))
        thread=db.execute('INSERT INTO tsk_disc_thread(task,project,created_by) VALUES(%s,%s,%s) RETURNING id,project,resolved',(sc['id'],sc['project'],uid)).fetchone()
        return _comment_add(db,sc,thread,text,ids,channel,'comment.create')
    if op=='upload':return _upload(db,sc,d,channel)
    if op=='delete_attachment':
        fid=ident(d.get('file'))
        row=db.execute('SELECT id,project,owner,name,mime,byte_count,sha256,deleted FROM tsk_disc_attachment WHERE id=%s AND task=%s FOR UPDATE',(fid,sc['id'])).fetchone()
        if not row:raise PermissionError('attachment unavailable')
        original_scope(db,sc,row['project'],True)
        if row['owner']!=uid and role not in ADMIN:raise PermissionError('attachment owner only')
        if row['deleted']:return dict(ok=True,id=fid,already_deleted=True)
        db.execute('UPDATE tsk_disc_attachment SET deleted=true,deleted_by=%s,deleted_at=now() WHERE id=%s',(uid,fid))
        _audit_local(db,sc,row['project'],channel,'attachment.delete',{'attachment':{'before':dict(id=fid,name=row['name'],mime=row['mime'],size=row['byte_count'],sha256=row['sha256']),'after':None}})
        return dict(ok=True,id=fid)
    thread=_thread(db,sc,d.get('thread'))
    if op=='reply':
        if thread['resolved']:raise ConflictError('thread resolved')
        text=_body(d);ids=_mention_ids(db,sc,thread['project'],d.get('mentions'))
        return _comment_add(db,sc,thread,text,ids,channel,'comment.reply')
    if op in ('resolve','reopen'):
        if role not in ADMIN|{'manager'} and uid not in (thread['created_by'],sc['task'].get('uid')):raise PermissionError('thread moderation')
        resolved=op=='resolve'
        if thread['resolved']==resolved:return dict(ok=True,id=thread['id'],thread=thread['id'],resolved=resolved)
        db.execute('UPDATE tsk_disc_thread SET resolved=%s,resolved_by=%s,resolved_at=CASE WHEN %s THEN now() ELSE NULL END WHERE id=%s',(resolved,uid,resolved,thread['id']))
        db.execute('INSERT INTO tsk_disc_thread_state(thread,actor,action) VALUES(%s,%s,%s)',(thread['id'],uid,op))
        _audit_local(db,sc,thread['project'],channel,'thread.'+op,{'thread':{'before':{'id':thread['id'],'resolved':thread['resolved']},'after':{'id':thread['id'],'resolved':resolved}}})
        return dict(ok=True,id=thread['id'],thread=thread['id'],resolved=resolved)
    row=_comment(db,sc,thread,d.get('comment'))
    if type(d.get('rev')) is not int or d['rev']!=row['rev']:raise ConflictError('comment revision')
    if row['deleted']:raise ConflictError('comment deleted')
    if op=='edit':
        if row['actor']!=uid:raise PermissionError('author only')
        text=_body(d);ids=_mention_ids(db,sc,thread['project'],d.get('mentions'))
        if text==row['body'] and ids==row['mentions']:return dict(ok=True,id=row['id'],thread=thread['id'],comment=row['id'],rev=row['rev'])
        _archive_comment(db,row,uid,'edit');rev=row['rev']+1
        db.execute('UPDATE tsk_disc_comment SET body=%s,mentions=%s,rev=%s,updated=now(),updated_by=%s WHERE id=%s',(text,Jsonb(ids),rev,uid,row['id']))
        _intent(db,sc,thread,row['id'],rev,ids,row['mentions'])
        _audit_local(db,sc,thread['project'],channel,'comment.edit',{'comment':{'before':{'id':row['id'],'rev':row['rev']},'after':{'id':row['id'],'rev':rev}}})
        return dict(ok=True,id=row['id'],thread=thread['id'],comment=row['id'],rev=rev)
    if row['actor']!=uid and role not in ADMIN:raise PermissionError('author or admin only')
    _archive_comment(db,row,uid,'delete');rev=row['rev']+1
    db.execute("UPDATE tsk_disc_comment SET body='',mentions='[]',deleted=true,rev=%s,updated=now(),updated_by=%s WHERE id=%s",(rev,uid,row['id']))
    db.execute("UPDATE tsk_disc_notice SET status='cancelled',updated=now() WHERE comment=%s AND status='pending'",(row['id'],))
    _audit_local(db,sc,thread['project'],channel,'comment.delete',{'comment':{'before':{'id':row['id'],'rev':row['rev']},'after':{'id':row['id'],'rev':rev,'deleted':True}}})
    return dict(ok=True,id=row['id'],thread=thread['id'],comment=row['id'],rev=rev,deleted=True)

def _cursor(v,default):
    return default if v is None or v=='' else number(v,'cursor')
def _labels(db,sc,source,rows):
    all_ids={uid for row in rows for uid in row.get('mentions',[]) if type(uid) is int and uid>0}
    labels={int(x['id']):x for x in eligible_mentions(db,sc,source,ids=all_ids)}
    for row in rows:
        row['mentions']=[labels[x] for x in row.get('mentions',[]) if x in labels]
    return rows
def _items(db,sc,thread,after=None,limit=50):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError('limit')
    rows=[dict(r) for r in db.execute("""SELECT c.id,c.actor,u.name,c.body,c.mentions,c.rev,c.deleted,c.created::text AS created,
      c.updated::text AS updated,c.updated_by FROM tsk_disc_comment c LEFT JOIN users u ON u.id=c.actor
      WHERE c.thread=%s AND c.id>%s ORDER BY c.id LIMIT %s""",(thread['id'],_cursor(after,0),limit+1))]
    more=len(rows)>limit;rows=rows[:limit]
    for row in rows:
        if row['deleted']:row.update(body='',mentions=[])
        row['can_edit']=not row['deleted'] and row['actor']==sc['user']['id'] and sc['user']['role'] in WRITE
        row['can_delete']=not row['deleted'] and sc['user']['role'] in WRITE and (row['actor']==sc['user']['id'] or sc['user']['role'] in ADMIN)
    return dict(items=_labels(db,sc,thread['project'],rows),has_more_items=more)
def thread_page(db,u,task_id,thread,after=None,limit=50):
    sc=scope(db,u,task_id);t=_thread(db,sc,thread,False)
    return _items(db,sc,t,after,limit)
def comment_history(db,u,task_id,thread,comment):
    sc=scope(db,u,task_id);t=_thread(db,sc,thread,False);row=_comment(db,sc,t,comment,False)
    if row['actor']!=sc['user']['id'] and sc['user']['role'] not in ADMIN:raise PermissionError('history unavailable')
    versions=[dict(r) for r in db.execute("""SELECT rev,body,mentions,deleted,replaced_by,action,replaced_at::text AS replaced_at
      FROM tsk_disc_comment_history WHERE comment=%s ORDER BY rev DESC LIMIT 100""",(row['id'],))]
    return dict(versions=_labels(db,sc,t['project'],versions))
def audit_timeline(db,u,task_id,before=None,limit=50,deleted=False):
    if type(limit) is not int or not 1<=limit<=100:raise ValueError('limit')
    tid=ident(task_id)
    try:sc=scope(db,u,tid)
    except PermissionError:
        # Deleted tasks remain retained but only elevated roles may request
        # their timeline explicitly; recheck every historical project scope.
        user=auth_user(db,u)
        if not deleted or user['role'] not in ADMIN:raise
        latest=db.execute('SELECT kind FROM tsk_disc_audit WHERE task=%s ORDER BY id DESC LIMIT 1',(tid,)).fetchone()
        if not latest or latest['kind']!='task.delete':raise PermissionError('timeline unavailable')
        sc=dict(id=tid,user=user,project='')
    allowed=visible_projects(db,sc['user'])
    rows=[dict(r) for r in db.execute("""SELECT a.id,a.actor,u.name,a.channel,a.kind,a.changes,a.created::text AS created
        FROM tsk_disc_audit a LEFT JOIN users u ON u.id=a.actor WHERE a.task=%s AND a.id<%s
        AND (a.project_before IS NULL OR a.project_before=ANY(%s))
        AND (a.project_after IS NULL OR a.project_after=ANY(%s))
        ORDER BY a.id DESC LIMIT %s""",(tid,_cursor(before,9223372036854775807),allowed,allowed,limit+1))]
    return dict(timeline=rows[:limit],has_more_timeline=len(rows)>limit)
def get(db,u,task_id,before_thread=None,before_event=None):
    sc=scope(db,u,task_id);allowed=visible_projects(db,sc['user']);uid=sc['user']['id'];role=sc['user']['role']
    rows=[dict(r) for r in db.execute("""SELECT t.id,t.project,t.created_by,u.name AS creator_name,t.created::text AS created,t.resolved,
        t.resolved_by,t.resolved_at::text AS resolved_at FROM tsk_disc_thread t LEFT JOIN users u ON u.id=t.created_by
        WHERE t.task=%s AND t.project=ANY(%s) AND t.id<%s ORDER BY t.id DESC LIMIT 31""",(sc['id'],allowed,_cursor(before_thread,9223372036854775807)))]
    more=len(rows)>30;threads=rows[:30]
    for t in threads:
        t.update(_items(db,sc,t))
        t['can_resolve']=role in WRITE and (role in ADMIN|{'manager'} or uid in (t['created_by'],sc['task'].get('uid')))
    files=[dict(r) for r in db.execute("""SELECT f.id,f.name,f.mime,f.byte_count AS size,f.sha256,f.owner,u.name AS owner_name,f.created::text AS created
        FROM tsk_disc_attachment f LEFT JOIN users u ON u.id=f.owner WHERE f.task=%s AND f.project=ANY(%s) AND NOT f.deleted
        ORDER BY f.created DESC,f.id LIMIT 200""",(sc['id'],allowed))]
    for f in files:
        f['inline']=f['mime'] in IMAGES
        f['can_delete']=role in WRITE and (uid==f['owner'] or role in ADMIN)
    used=db.execute('SELECT coalesce(sum(byte_count),0) AS n FROM tsk_disc_attachment WHERE owner=%s',(uid,)).fetchone()['n']
    return dict(threads=threads,has_more_threads=more,attachments=files,quota=dict(used=int(used),limit=MAX_USER_BYTES,max_file=MAX_FILE),
                can_write=role in WRITE,**audit_timeline(db,u,sc['id'],before_event))
def file(db,u,task_id,file_id,inline=False):
    # Hold user, project membership, canonical task and attachment shared locks
    # through authorization/read; no bytes returned for revoked/private/deleted.
    sc=scope(db,u,task_id,lock=True);fid=ident(file_id)
    row=db.execute('SELECT project,name,mime,byte_count,sha256,deleted FROM tsk_disc_attachment WHERE id=%s AND task=%s FOR SHARE',(fid,sc['id'])).fetchone()
    if not row or row['deleted']:raise PermissionError('file unavailable')
    original_scope(db,sc,row['project'],True)
    is_inline=inline is True and row['mime'] in IMAGES
    blob=db.execute('SELECT body FROM tsk_disc_attachment WHERE id=%s AND task=%s',(fid,sc['id'])).fetchone()['body']
    return dict(body=bytes(blob),name=row['name'],mime=row['mime'],size=row['byte_count'],sha256=row['sha256'],
       content_type=row['mime'] if is_inline else 'application/octet-stream',
       headers={'Content-Disposition':('inline' if is_inline else 'attachment')+"; filename*=UTF-8''"+quote(row['name'],safe=''),
                'X-Content-Type-Options':'nosniff','Cache-Control':'private, no-store'})

def notice_intents(db,limit=50):
    """Intent records only. Caller must reauthorize immediately before delivery.
    Lock ordering matches mutations; mark invalid/revoked recipients cancelled.
    """
    if type(limit) is not int or not 1<=limit<=100:raise ValueError('limit')
    db.execute('SELECT pg_advisory_xact_lock(%s)',(LOCK,))
    out=[]
    rows=db.execute("SELECT id,task,project,thread,comment,actor,recipient,rev,kind FROM tsk_disc_notice WHERE status='pending' ORDER BY id LIMIT %s FOR UPDATE SKIP LOCKED",(limit,)).fetchall()
    for r in rows:
        try:
            sc=scope(db,{'id':r['recipient']},r['task'],lock=True);original_scope(db,sc,r['project'],True)
            comment=db.execute('SELECT mentions,deleted FROM tsk_disc_comment WHERE id=%s AND thread=%s',(r['comment'],r['thread'])).fetchone()
            if not comment or comment['deleted'] or r['recipient'] not in comment['mentions']:raise PermissionError('mention revoked')
        except (PermissionError,ValueError):
            db.execute("UPDATE tsk_disc_notice SET status='cancelled',updated=now() WHERE id=%s",(r['id'],));continue
        out.append(dict(r))
    return out
def mark_notice(db,intent_id,status):
    if status not in ('sent','cancelled'):raise ValueError('notice status')
    return bool(db.execute("UPDATE tsk_disc_notice SET status=%s,updated=now() WHERE id=%s AND status='pending'",(status,number(intent_id,'intent'))).rowcount)
