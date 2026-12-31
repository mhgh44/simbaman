"""Owner-bound, short-lived delegated browser sessions. No target credentials."""
import hashlib,re,secrets,time,uuid
from psycopg.rows import dict_row
TTL=1200
COOKIE='simba_delegate'
CONTEXT='X-Simba-Context'
PRIMARY=1
READ={'/state','/feed','/chat-history','/product-help','/calendar-data','/calendar-meeting','/calendar-note','/project-reminders','/task-filter-meta','/task-filter-presets','/task-core','/task-discussion','/task-discussion-thread','/task-comment-history','/task-timeline','/task-mentions','/task-time','/task-active-timer','/task-recurrence','/task-fields','/task-field-defs','/task-plan','/project-planning','/task-template','/workbook','/workbook-record','/doc-tree','/native-doc','/native-doc-meta','/doc-history','/doc-versions','/doc-comments','/doc-comment-thread','/relations','/relation-types','/relation-search','/relation-graph','/relation-impact','/notification-history','/notification-event','/notification-reminders','/assignment-targets','/avatar','/rpt','/doc-mentions','/doc-storage','/doc-embed-sheets','/doc-embed-data','/doc-drafts','/document-history'}
POST={'/task-filter-query','/doc-find','/task-discussion','/task-core-action','/doc-search','/native-doc','/doc-presence','/seen','/read','/cancel','/reminder','/notification-read','/notification-viewed','/notification-snooze','/notification-reminders'}
DOC_TREE={'folder_create','document_create','rename','category','move','reorder','archive','trash','restore','favorite','recent','template_get'}
DOC_COMMENTS={'create','reply','resolve','reopen'}
WORKBOOK={'cell','cell_direction','batch','addrow','row_move','deleterow','comment','view_save','view_delete','field_preview'}
CALENDAR={'save','delete','note_save','note_delete'}
TASK_ACTION={'create','patch','delete','restore'}
DISCUSS={'create','reply','edit','delete_comment','resolve','reopen'}
CORE={'parent_set','parent_move','detach','dependency_add','dependency_remove','temporal_add','temporal_update','temporal_remove','people_set','follow','project_move','status_set','progress_set'}
def now():return int(time.time())
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def ensure(c):
 c.execute('''CREATE TABLE IF NOT EXISTS simba_delegate_anchor(singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),uid bigint NOT NULL CHECK(uid=1))''')
 # Existing installation must establish the one immutable bootstrap owner (no role-based widening).
 c.execute("""INSERT INTO simba_delegate_anchor(singleton,uid) SELECT true,1 WHERE (SELECT min(id) FROM users)=1 AND (SELECT count(*) FROM users WHERE role='owner')=1 AND EXISTS(SELECT 1 FROM users WHERE id=1 AND role='owner' AND active=1) ON CONFLICT DO NOTHING""")
 c.execute('''CREATE TABLE IF NOT EXISTS simba_delegate_session(id uuid PRIMARY KEY, token_hash text UNIQUE NOT NULL, parent_hash text NOT NULL,actor bigint NOT NULL,target bigint NOT NULL,created bigint NOT NULL,expires bigint NOT NULL,ended bigint,reason text,CHECK(actor<>target),CHECK(expires>created))''')
 c.execute('CREATE INDEX IF NOT EXISTS simba_delegate_parent ON simba_delegate_session(parent_hash,expires)')
 c.execute('CREATE INDEX IF NOT EXISTS simba_delegate_target ON simba_delegate_session(target,expires)')
 c.execute('''CREATE TABLE IF NOT EXISTS simba_delegate_audit(seq bigserial PRIMARY KEY,request_id uuid NOT NULL,delegation uuid,actor bigint NOT NULL,target bigint,ts bigint NOT NULL,action text NOT NULL,method text,path text,operation text,status int)''')
 c.execute('CREATE INDEX IF NOT EXISTS simba_delegate_audit_actor ON simba_delegate_audit(actor,seq DESC)')
 c.execute("""CREATE OR REPLACE FUNCTION simba_delegate_immutable() RETURNS trigger LANGUAGE plpgsql AS $$BEGIN RAISE EXCEPTION 'delegate history is immutable'; END$$""")
 for table in ('simba_delegate_audit','simba_delegate_anchor'):
  if not c.execute('SELECT 1 FROM pg_trigger WHERE tgname=%s',(table+'_immutable',)).fetchone():c.execute('CREATE TRIGGER '+table+'_immutable BEFORE UPDATE OR DELETE ON '+table+' FOR EACH ROW EXECUTE FUNCTION simba_delegate_immutable()')
  if not c.execute('SELECT 1 FROM pg_trigger WHERE tgname=%s',(table+'_truncate',)).fetchone():c.execute('CREATE TRIGGER '+table+'_truncate BEFORE TRUNCATE ON '+table+' FOR EACH STATEMENT EXECUTE FUNCTION simba_delegate_immutable()')
def primary(c,u):
 return bool(u and u['id']==PRIMARY and u['role']=='owner' and u['active']==1 and c.execute("SELECT 1 FROM simba_delegate_anchor a JOIN users u ON a.uid=u.id WHERE a.singleton AND u.id=1 AND u.active=1 AND u.role='owner'").fetchone())
def lookup(c,parent,raw):
 if not isinstance(raw,str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',raw):return None
 return c.execute('SELECT * FROM simba_delegate_session WHERE token_hash=%s AND parent_hash=%s FOR SHARE',(digest(raw),parent)).fetchone()
def effective(c,owner,row):
 if not row or row['ended'] is not None or row['expires']<=now() or not primary(c,owner) or row['actor']!=owner['id']:return None
 # Locks serialize revocation/role change against a delegated business request.
 return c.execute("SELECT id,username,name,role,active,theme,accent,size,font,font_heading,font_controls,last_login FROM users WHERE id=%s AND active=1 AND digest IS NOT NULL AND role<>'owner' FOR SHARE",(row['target'],)).fetchone()
def append(c,req,action,actor,target=None,delegation=None,method=None,path=None,op=None,status=None):
 c.execute('INSERT INTO simba_delegate_audit(request_id,delegation,actor,target,ts,action,method,path,operation,status) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(req,delegation,actor,target,now(),action,method,path,op,status))
def record(connect,req,action,actor,target=None,delegation=None,method=None,path=None,op=None,status=None):
 with connect() as c:append(c,req,action,actor,target,delegation,method,path,op,status)
def operation(d):
 x=d.get('op',d.get('action')) if isinstance(d,dict) else None
 return x if isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,60}',x) else None
def expire(c,parent):
 rows=c.execute("UPDATE simba_delegate_session SET ended=%s,reason='expired' WHERE parent_hash=%s AND ended IS NULL AND expires<=%s RETURNING id,actor,target",(now(),parent,now())).fetchall()
 for r in rows:append(c,uuid.uuid4(),'expired',r['actor'],r['target'],r['id'],status=200)
def start(c,owner,parent,target,req):
 if not primary(c,owner) or type(target) is not int or target==owner['id']:raise PermissionError()
 if not c.execute('SELECT 1 FROM sessions WHERE token=%s AND uid=%s AND expires>%s FOR UPDATE',(parent,owner['id'],now())).fetchone():raise PermissionError()
 expire(c,parent)
 if c.execute('SELECT 1 FROM simba_delegate_session WHERE parent_hash=%s AND ended IS NULL AND expires>%s',(parent,now())).fetchone():raise PermissionError()
 t=c.execute("SELECT id,role,active FROM users WHERE id=%s AND active=1 AND digest IS NOT NULL AND role<>'owner' FOR SHARE",(target,)).fetchone()
 if not t:raise PermissionError()
 raw=secrets.token_urlsafe(32); sid=uuid.uuid4(); expires=now()+TTL
 c.execute('INSERT INTO simba_delegate_session(id,token_hash,parent_hash,actor,target,created,expires) VALUES(%s,%s,%s,%s,%s,%s,%s)',(sid,digest(raw),parent,owner['id'],target,now(),expires));append(c,req,'start',owner['id'],target,sid,status=200)
 return raw,str(sid),expires
def stop(c,owner,row,req,reason='return'):
 if row and row['actor']==owner['id']:
  c.execute('UPDATE simba_delegate_session SET ended=%s,reason=%s WHERE id=%s AND ended IS NULL',(now(),reason,row['id']));append(c,req,reason,owner['id'],row['target'],row['id'],status=200)
def revoke(c,uid,reason='revoked'):
 rows=c.execute('UPDATE simba_delegate_session SET ended=%s,reason=%s WHERE (target=%s OR actor=%s) AND ended IS NULL RETURNING id,actor,target',(now(),reason,uid,uid)).fetchall()
 for r in rows:append(c,uuid.uuid4(),reason,r['actor'],r['target'],r['id'],status=200)
def allowed(path,method,d):
 if method=='GET':return path in READ or bool(re.fullmatch(r'/api/v1/(?:tasks|sheets)/[A-Za-z0-9_-]{1,64}',path)) or bool(re.fullmatch(r'/font-assets/[a-z0-9.-]+',path))
 if method!='POST':return False
 if re.fullmatch(r'/api/v1/tasks/[A-Za-z0-9_-]{1,64}',path):return d.get('action') in TASK_ACTION
 if path=='/task-discussion':return d.get('op') in DISCUSS
 if path=='/task-core-action':return d.get('op') in CORE
 if path=='/doc-tree-action':return d.get('op') in DOC_TREE
 if path=='/doc-comment-action':return d.get('op') in DOC_COMMENTS
 if path=='/doc-version-action':return d.get('op') in ('compare','view','name','restore')
 if path=='/workbook-action':return d.get('action') in WORKBOOK and not (d.get('action')=='view_save' and d.get('shared'))
 if re.fullmatch(r'/api/v1/cells/[A-Za-z0-9_-]{1,64}/[A-Za-z0-9_-]{1,64}/[A-Za-z0-9_-]{1,64}',path):return True
 if re.fullmatch(r'/api/v1/records/[A-Za-z0-9_-]{1,64}(?:/[A-Za-z0-9_-]{1,64})?',path):return True
 if path=='/calendar-action':return d.get('op') in CALENDAR
 if path=='/project-reminders':return d.get('action') in ('create','cancel')
 if path=='/rpt':return d.get('op') in ('run','drill','field_impact')
 return path in POST
