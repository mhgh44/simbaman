import bridge
import android_pilot
import profile_avatar
import personal_notice as pn
import flow
import threading,phone
import sync,local_llm,ntf_engine,pwa_device,ai_tool_routes
import web_voice
import native_docs
import doc_tree,doc_knowledge,doc_collab,doc_compat,doc_exports,doc_drafts,doc_transfer
import correlation_lab
import team_ai
import workbook,object_codes
import project_hub,calendar_module
import task_runtime,task_routes,task_core,task_planning,task_filter
import relation_engine,relation_routes,relation_lifecycle
import user_access,user_routes,user_enforce,protected_assistant,impersonation,uuid
import automation_engine,automation_routes
import rpt_dashboards,rpt_routes,rpt_delivery
import automation_webhooks
import disk_metrics,disk_quota,disk_cleanup,disk_notify
import os,json,time,psycopg,secrets,hashlib,re,mimetypes,datetime,gzip
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit,parse_qs as guide_parse_qs
DB=os.getenv('SIMBA_DB','simba')
PORT=int(os.getenv('SIMBA_PORT','8765'))

# Exact public boot source groups, in the same execution and cascade order as the individual files.
BOOT_MARKER='133-task-panel'
BOOT_GROUPS={'/boot-core.js': ['assets/simba-icons-0-468-0.js', 'impersonation-ui.js', 'offline-store.js', 'device.js', 'assets/cropper-1-7-1.min.js', 'avatar-crop.js', 'assets/chart-4-4-9.umd.js', 'project-charts.js', 'assets/sortable-1-15-6.min.js', 'kanban.js', 'assets/fuse-7-1-0.min.js', 'persian-search.js'], '/boot-features.js': ['web-voice.js', 'decor3d.js', 'doc-extras.js', 'file-preview.js', 'native-docs.js', 'workbook.js', 'task-views.js', 'task-detail.js', 'task-planning-ui.js', 'task-workflow-ui.js', 'user-ui.js', 'automation-ui.js'], '/boot-extra.js': ['assets/cytoscape-3-30-4.js', 'relation-panel.js', 'calendar-ui.js', 'release-guide.js', 'notification-ui.js', 'task-filter.js', 'ai-proposal-ui.js', 'reports.js'], '/style.css': ['style.css', 'assets/cropper-1-7-1.min.css', 'avatar-crop.css', 'impersonation-ui.css', 'project-dashboard.css', 'kanban.css', 'today-ui.css', 'web-voice.css', 'quick-task.css', 'decor3d.css', 'doc-extras.css', 'doc-knowledge.css', 'correlation-lab.css', 'native-docs.css', 'file-preview.css', 'workbook.css', 'task-views.css', 'task-detail.css', 'task-planning-ui.css', 'task-workflow-ui.css', 'user-ui.css', 'automation-ui.css', 'relation-panel.css', 'calendar-ui.css', 'notification-ui.css', 'release-guide.css', 'task-filter.css', 'ai-proposal-ui.css', 'reports.css', 'disk.css']}
BOOT_CSS_MARKER='140-android-pilot'
BOOT_EXTRA_MARKER='139-guide-ack'
BOOT_APP_MARKER='140-android-pilot'
CLASSIC_BOOT_TAGS='<script defer src="/assets/simba-icons-0-468-0.js"></script>\n<link rel="stylesheet" href="/style.css?v=140-android-pilot&amp;entry=classic">\n<link rel="stylesheet" href="/assets/cropper-1-7-1.min.css">\n<link rel="stylesheet" href="/avatar-crop.css?v=87-ux1">\n<link rel="stylesheet" href="/impersonation-ui.css?v=106-ux1"><script defer src="/impersonation-ui.js?v=106-ux1"></script>\n<script defer src="/offline-store.js"></script><script defer src="/device.js?v=125-boot-board"></script>\n<script defer src="/assets/cropper-1-7-1.min.js"></script>\n<script defer src="/avatar-crop.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/project-dashboard.css?v=124-doc-transfer">\n<script defer src="/assets/chart-4-4-9.umd.js"></script>\n<script defer src="/project-charts.js?v=1"></script>\n<link rel="stylesheet" href="/kanban.css?v=125-boot-board">\n<script defer src="/assets/sortable-1-15-6.min.js"></script>\n<script defer src="/kanban.js?v=105-ux1"></script>\n<script defer src="/assets/fuse-7-1-0.min.js"></script>\n<script defer src="/persian-search.js?v=1"></script>\n<link rel="stylesheet" href="/today-ui.css?v=91-ux1">\n<link rel="stylesheet" href="/web-voice.css?v=111-ux1">\n<script defer src="/web-voice.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/quick-task.css?v=87-ux1">\n<link rel="stylesheet" href="/decor3d.css?v=137-network-resilience">\n<script defer src="/decor3d.js?v=117-ux1"></script>\n<link rel="stylesheet" href="/doc-extras.css?v=1">\n<link rel="stylesheet" href="/doc-knowledge.css?v=134-neutral-comments">\n<link rel="stylesheet" href="/correlation-lab.css?v=2">\n<script defer src="/doc-extras.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/native-docs.css?v=124-doc-transfer">\n<link rel="stylesheet" href="/file-preview.css?v=1">\n<script defer src="/file-preview.js?v=120-lucide"></script>\n<script defer src="/native-docs.js?v=125-boot-board"></script>\n<link rel="stylesheet" href="/workbook.css?v=126-theme-toolbar">\n<script defer src="/workbook.js?v=125-boot-board"></script>\n<link rel="stylesheet" href="/task-views.css?v=105-ux1">\n<link rel="stylesheet" href="/task-detail.css?v=133-task-panel">\n<script defer src="/task-views.js?v=120-lucide"></script>\n<script defer src="/task-detail.js?v=133-task-panel"></script>\n<link rel="stylesheet" href="/task-planning-ui.css?v=1">\n<link rel="stylesheet" href="/task-workflow-ui.css?v=1">\n<script defer src="/task-planning-ui.js?v=2"></script>\n<script defer src="/task-workflow-ui.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/user-ui.css?v=3">\n<script defer src="/user-ui.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/automation-ui.css?v=87-ux1">\n<script defer src="/automation-ui.js?v=87-ux1"></script>\n<link rel="stylesheet" href="/relation-panel.css?v=1">\n<script defer src="/assets/cytoscape-3-30-4.js"></script>\n<script defer src="/relation-panel.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/calendar-ui.css?v=118-layout">\n<script defer src="/calendar-ui.js?v=125-boot-board"></script>\n<link rel="stylesheet" href="/notification-ui.css?v=103-ux1">\n<link rel="stylesheet" href="/release-guide.css?v=138-guide-categories">\n<script defer src="/release-guide.js?v=139-guide-ack"></script>\n<script defer src="/notification-ui.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/task-filter.css?v=129-appearance-mobile">\n<script defer src="/task-filter.js?v=120-lucide"></script>\n<link rel="stylesheet" href="/ai-proposal-ui.css?v=1"><script defer src="/ai-proposal-ui.js?v=1"></script>\n<link rel="stylesheet" href="/reports.css?v=2">\n<script defer src="/reports.js?v=128-report-dates"></script>\n<script defer src="/app.js?v=140-android-pilot&amp;entry=classic"></script>\n<link rel="stylesheet" href="/disk.css?v=4">'
BOOT_BUNDLES={}
for _path,_files in BOOT_GROUPS.items():
    _separator=b'\n;\n' if _path.endswith('.js') else b'\n'
    BOOT_BUNDLES[_path]=_separator.join(Path(_file).read_bytes() for _file in _files)+b'\n'

BASE_FONTS=('vazir','estedad','noto','system','pinar','sahel','shabnam')
PRIVATE_FONTS={'iranyekanx':('iranyekanx-vf.woff',),'dana':('dana-medium.woff2','dana-bold.woff2'),'iransans':('iransans-ultralight.woff2','iransans-light.woff2','iransans-regular.woff2','iransans-medium.woff2','iransans-bold.woff2','iransans-black.woff2')}
FONT_ASSETS={name for names in PRIVATE_FONTS.values() for name in names}
def available_fonts():
    return BASE_FONTS+tuple(family for family,names in PRIVATE_FONTS.items() if all((Path('private-fonts')/name).is_file() for name in names))

def connect():
    return psycopg.connect(dbname=DB,connect_timeout=6,row_factory=psycopg.rows.dict_row)
with connect() as db:
    assert db.execute("SELECT id FROM users WHERE role='owner'").fetchone()
    db.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS font_heading text NOT NULL DEFAULT '', ADD COLUMN IF NOT EXISTS font_controls text NOT NULL DEFAULT ''")
    db.execute("""CREATE TABLE IF NOT EXISTS simba_release_guide_ack(
       uid bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
       marker text NOT NULL CHECK(marker ~ '^[1-9][0-9]{0,5}(-[a-zA-Z0-9][a-zA-Z0-9-]{0,40})?$'),
       acknowledged bigint NOT NULL, PRIMARY KEY(uid,marker))""")
    db.execute("ALTER TABLE users ALTER COLUMN accent SET DEFAULT 'rose'")
    disk_metrics.ensure(db)
    web_voice.ensure(db)
    local_llm.ensure(db)
    native_docs.ensure(db)
    team_ai.ensure(db)
    workbook.ensure(db)
    project_hub.ensure(db)
    calendar_module.ensure(db)
    doc_tree.ensure(db)
    doc_knowledge.ensure(db)
    doc_collab.ensure(db)
    doc_transfer.ensure(db)
    correlation_lab.ensure(db)
    bridge.ensure(db)
    task_runtime.ensure(db)
    disk_quota.ensure(db)
    disk_cleanup.ensure(db)
    task_filter.ensure(db)
    relation_engine.ensure(db)
    relation_engine.migrate_native(db)
    user_access.ensure(db)
    impersonation.ensure(db)
    protected_assistant.ensure(db)
    pwa_device.ensure(db)
    ntf_engine.ensure(db)
    automation_engine.ensure(db)
    rpt_dashboards.ensure(db)
    rpt_delivery.ensure(db)
    automation_engine.install_capture(db)
    db.execute('CREATE TABLE IF NOT EXISTS simba_doc_imports(doc text NOT NULL,project text NOT NULL,version_id bigint,digest text NOT NULL,envelope jsonb NOT NULL,actor bigint NOT NULL,ts bigint NOT NULL,PRIMARY KEY(doc,digest))')
    workbook.optimize_projection(db)
    workbook.optimize_cell_patch(db)
    object_codes.ensure(db)
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def derive(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),s,600000)
from arc.validation import Bad,check,validstr,checkstate,with_keys
from arc import store,api as arc_api,tasks as task_service
def public(u,full):
    out={k:u[k] for k in ('id','name','role','active')}
    if full:out.update(username=u['username'],pending=u['digest'] is None,expires=u['expires'],last=u['last_login'])
    return out
class App(BaseHTTPRequestHandler):
    def send(self,data=None,status=200,kind='application/json',cookie=None,extra_headers=None,cache_control=None):
        if getattr(self,'delegate_audit',None):
            a=self.delegate_audit;self.delegate_audit=None
            try:impersonation.record(connect,a['req'],'result_error' if isinstance(data,dict) and (data.get('error') or data.get('ok') is False) else 'result',a['actor'],a['target'],a['id'],self.command,a['path'],a['op'],status)
            except Exception:
                data={'error':'delegated audit unavailable'};status=503;kind='application/json'
        raw=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control',cache_control or ('no-store' if not self.path.startswith('/assets/') else 'private,max-age=86400'))
        # Exact inline boot script hashes for the root HTML only; no unsafe-inline scripts.
        allowed="; script-src 'self' 'sha256-pKN6aexz+D/qbNXd4j+K0fOxfNTpG6xIBkZhiwnYHTA=' 'sha256-oJNxfL+j2ezq7df4nM5KNSZMIGQHoyIEXcy7YJc28iQ='" if kind.startswith('text/html') and urlsplit(self.path).path=='/' else ''
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"+allowed+"; object-src 'none'")
        if status!=304:self.send_header('Content-Length',str(len(raw)))
        if extra_headers:
            for k,v in extra_headers.items():self.send_header(k,v)
        if cookie is not None:self.send_header('Set-Cookie','simba='+cookie+'; Path=/; HttpOnly; SameSite=Strict; Max-Age='+('28800' if cookie else '0')+('; Secure' if self.external else ''))
        self.end_headers()
        if status!=304:self.wfile.write(raw)
    def serve_static(self,path):
        if self.command=='GET' and (path in ('/boot-core.js','/boot-features.js','/boot-extra.js','/','/assets/simba-icons-0-468-0.js','/impersonation-ui.js','/impersonation-ui.css','/calendar-ui.js','/calendar-ui.css','/app.js','/task-filter.js','/task-filter.css','/task-views.js','/task-views.css','/task-detail.js','/task-detail.css','/relation-panel.js','/relation-panel.css','/assets/cytoscape-3-30-4.js','/task-planning-ui.js','/task-planning-ui.css','/task-workflow-ui.js','/task-workflow-ui.css','/user-ui.js','/user-ui.css','/automation-ui.js','/automation-ui.css','/reports.js','/reports.css','/workbook.js','/workbook.css','/disk.css','/style.css','/manifest.webmanifest','/sw.js','/offline.html','/offline.js','/offline-store.js','/notification-ui.js','/notification-ui.css','/release-guide.js','/release-guide.css','/release-guides.json','/ai-proposal-ui.js','/ai-proposal-ui.css','/device.js','/modern.css','/avatar-crop.js','/avatar-crop.css','/assets/cropper-1-7-1.min.js','/assets/cropper-1-7-1.min.css','/assets/chart-4-4-9.umd.js','/project-charts.js','/project-dashboard.css','/assets/sortable-1-15-6.min.js','/kanban.js','/kanban.css','/assets/fuse-7-1-0.min.js','/persian-search.js','/today-ui.css','/web-voice.js','/web-voice.css','/quick-task.css','/decor3d.js','/decor3d.css','/assets/three.module.js','/assets/three.core.js','/assets/simba-boot-hourglass-136.js','/assets/rounded-box-geometry.js','/file-preview.js','/file-preview.css','/assets/preview-pdf-6.5.438.mjs','/assets/preview-pdf-worker-6.5.438.mjs','/assets/preview-mammoth-1.13.1.js','/assets/preview-marked-18.4.5.js','/assets/preview-purify-3.5.2.js','/native-docs.js','/native-docs.css','/doc-knowledge.css','/correlation-lab.css','/doc-extras.js','/doc-extras.css','/assets/editor-checklist-1.6.0.js','/assets/editor-code-2.9.4.js','/assets/editor-delimiter-1.4.2.js','/assets/editor-editorjs-2.31.7.js','/assets/editor-header-2.8.9.js','/assets/editor-list-2.0.9.js','/assets/editor-quote-2.7.6.js','/assets/editor-table-2.4.6.js','/assets/code-beautify-1.15.4.js','/assets/code-beautify-css-1.15.4.js','/assets/code-beautify-html-1.15.4.js','/assets/code-acorn-8.15.0.js','/assets/code-sql-formatter-15.6.10.js','/assets/code-csstree-3.1.0.js') or re.fullmatch('/assets/[a-z0-9-]+[.](woff2|svg|png)',path)):
            f=Path(path[1:] or 'index.html')
            exact=urlsplit(self.path).query=='v='+BOOT_MARKER
            legacy=urlsplit(self.path).query in ('v=131-fast-entry','v=132-compatible-entry','v=134-neutral-comments','v=135-current-guide','v=136-hourglass')
            css_exact=path=='/style.css' and urlsplit(self.path).query=='v='+BOOT_CSS_MARKER
            extra_exact=path=='/boot-extra.js' and urlsplit(self.path).query=='v='+BOOT_EXTRA_MARKER
            bundled=(exact and path in BOOT_BUNDLES) or (legacy and path in BOOT_BUNDLES) or css_exact or extra_exact
            check(bundled or f.is_file(),404)
            raw=BOOT_BUNDLES[path] if bundled else f.read_bytes();kind=mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
            if path=='/' and urlsplit(self.path).query=='entry=classic':
                html=raw.decode('utf-8');start=html.index('<link rel="stylesheet" media="print" data-simba-style href="/style.css?');end=html.index('</head>',start)
                raw=(html[:start]+CLASSIC_BOOT_TAGS+html[end:]).encode('utf-8')
            compressible=len(raw)>1024 and (kind.startswith('text/') or kind in ('application/javascript','application/json','application/manifest+json'))
            enc={}
            for item in self.headers.get('Accept-Encoding','').lower().split(','):
                fields=item.strip().split(';');q=1.0
                for field in fields[1:]:
                    if field.strip().startswith('q='):
                        try:q=float(field.strip()[2:])
                        except ValueError:q=0.0
                enc[fields[0].strip()]=q
            use_gzip=compressible and enc.get('gzip',enc.get('*',0))>0
            etag='"'+hashlib.sha256(raw).hexdigest()+('-gzip' if use_gzip else '-identity')+'"'
            cache='no-store' if path=='/' else 'private,max-age=86400' if path.startswith('/assets/') else 'private,max-age=300,must-revalidate' if path.endswith(('.css','.js')) and path!='/sw.js' and urlsplit(self.path).query.startswith('v=') else 'private,no-cache'
            app_exact=path=='/app.js' and urlsplit(self.path).query=='v='+BOOT_APP_MARKER
            if css_exact or extra_exact or app_exact or (exact and bundled):
                cache='private,max-age=31536000,immutable'
            headers={'Vary':'Accept-Encoding'} if compressible else {}
            if path!='/':
                headers['ETag']=etag
                if etag in [x.strip() for x in self.headers.get('If-None-Match','').split(',')]:
                    self.send(b'',304,kind,extra_headers=headers,cache_control=cache);return True
            if use_gzip:
                raw=gzip.compress(raw,compresslevel=5,mtime=0);headers['Content-Encoding']='gzip'
            self.send(raw,200,kind,extra_headers=headers,cache_control=cache);return True
        return False
    def log_request(self,code='-',size='-'):
        if urlsplit(self.path).path.startswith('/automation-webhook/'):
            print('automation webhook http=%s'%code,flush=True);return
        if urlsplit(self.path).path=='/mcp':
            print('MCP rpc=%s mode=%s http=%s result=%s target=%s'%(getattr(self,'rpc_method','invalid'),getattr(self,'rpc_mode','unknown'),code,getattr(self,'rpc_result','-'),getattr(self,'rpc_target','unknown')),flush=True)
        else:super().log_request(code,size)
    def handle_api(self):
        try:
            self.external=self.headers.get('X-Simba-External') in ('yes','simba-ir')
            host=self.headers.get('Host')
            check(host in ('127.0.0.1:'+str(PORT),'localhost:'+str(PORT)),403)
            path=urlsplit(self.path).path
            if path.startswith('/automation-webhook/'):
                if 'simba_delegate' in SimpleCookie(self.headers.get('Cookie','')):return self.send(None,403)
                return automation_webhooks.route_http(self,connect,path)
            if path in ('/register','/authorize','/token','/mcp','/connection-status','/disconnect','/ai-key','/quick-assist','/quick-assist-result','/correlation-lab','/correlation-lab-member','/correlation-lab-mode') or path.startswith('/.well-known/'):
                return self.send(None,404)
            if self.serve_static(path):return
            data={}
            if self.command!='GET':
                check(self.headers.get('Origin')==('https://simba.example.invalid' if self.external else 'http://'+host),403)
                if path.startswith('/api/v1/') or path in ('/web-voice','/quick-transcribe','/web-image-ocr','/native-doc','/editor-state','/state','/workbook-action','/doc-import','/doc-draft-action') or path in task_routes.WRITES or path in relation_routes.WRITES or path in ai_tool_routes.WRITES:
                    check(self.command==('PUT' if path=='/state' else 'POST'),404)
                    jar=SimpleCookie(self.headers.get('Cookie',''))
                    token=sha(jar['simba'].value if 'simba' in jar else '')
                    with connect() as db:
                        check(db.execute('SELECT 1 FROM sessions s JOIN users u ON u.id=s.uid WHERE s.token=%s AND s.expires>%s AND u.active=1',(token,int(time.time()))).fetchone(),401)
                    if path=='/editor-state':return self.send(None,409)
                n=int(self.headers.get('Content-Length','0'))
                check(0<=n<=(256*1024 if path.startswith('/api/v1/') else 65536 if path in rpt_routes.ROUTES else 50 * 1024 * 1024 if path in ('/editor-state','/native-doc','/doc-import','/doc-draft-action') else 24*1024*1024 if path=='/workbook-action' else 14*1024*1024 if path=='/task-discussion' else 2*1024*1024 if path in task_routes.WRITES else 180000 if path in ai_tool_routes.WRITES else 1024*1024 if path in ('/doc-tree-action','/doc-comment-action','/calendar-action') else int(os.getenv('SIMBA_WRITE_LIMIT','8388608')) if path == '/state' else 710000 if path == '/avatar' else 28000000 if path in ('/web-voice','/quick-transcribe') else 3400000 if path=='/web-image-ocr' else 8192),413)
                data=json.loads(self.rfile.read(n) or b'{}')
                check(isinstance(data,dict))
            with connect() as db:
                if path=='/task-filter-query':db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
                elif self.command!='GET' and path not in ('/web-voice','/quick-transcribe','/web-image-ocr','/doc-find'):arc_api.lock(db,path,data)
                if self.command=='GET' and (path=='/state' or path.startswith('/api/v1/')):db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
                self.route(db,data)
        except store.Conflict as e:self.send(e.details,409)
        except (psycopg.errors.DeadlockDetected,psycopg.errors.SerializationFailure):self.send({'error':'retry_transaction'},409)
        except Bad as e:self.send(None,e.args[0])
        except task_core.TaskError as e:self.send({'error':e.message},e.status)
        except task_planning.ConflictError:self.send({'error':'پروژه آرشیو است یا داده تغییر کرده است.'},409)
        except PermissionError:self.send({'error':'دسترسی ندارید یا جابه‌جایی پروژه مجاز نیست.'},403)
        except disk_notify.Conflict:self.send({'error':'تنظیمات هشدار تغییر کرده؛ دوباره بارگذاری کنید.'},409)
        except disk_quota.Conflict:self.send({'error':'سهمیه تغییر کرده؛ دوباره بارگذاری کنید.'},409)
        except disk_cleanup.Conflict:self.send({'error':'وضعیت یا وابستگی فایل آزمایشی تغییر کرده است.'},409)
        except psycopg.errors.RaiseException as e:
            if e.diag.message_primary=='simba_attachment_quota_exceeded':
                self.send({'error':'سقف سهمیه پیوست کار و کاربرگ پر شده است.'},413)
            elif e.diag.message_primary=='simba_attachment_quota_counter_mismatch':
                self.send({'error':'شمارنده سهمیه نیازمند بررسی است.'},409)
            else:raise
        except psycopg.IntegrityError:self.send(None,409)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):self.send(None,400)
    do_GET=do_POST=do_PUT=handle_api
    def route(self,db,d):
        now=int(time.time())
        path=urlsplit(self.path).path
        jar=SimpleCookie(self.headers.get('Cookie',''))
        token=sha(jar['simba'].value if 'simba' in jar else '')
        delegated_raw=jar['simba_delegate'].value if 'simba_delegate' in jar else ''
        context=self.headers.get(impersonation.CONTEXT,'')
        def delegate_cookie(value=''):
            return 'simba_delegate='+value+'; Path=/; HttpOnly; SameSite=Strict; Max-Age='+str(impersonation.TTL if value else 0)+('; Secure' if self.external else '')
        if self.command=='POST' and path=='/logout':
            normal=db.execute('SELECT users.* FROM users JOIN sessions ON uid=id WHERE token=%s AND sessions.expires>%s AND active=1',(token,now)).fetchone()
            if normal and delegated_raw:
                current=impersonation.lookup(db,token,delegated_raw)
                if current and current['ended'] is None and current['expires']>now and context!=str(current['id']):
                    impersonation.record(connect,uuid.uuid4(),'stale_context_denied',normal['id'],current['target'],current['id'],self.command,path,status=409)
                    return self.send({'error':'account context changed'},409,extra_headers={'X-Simba-Context-Mismatch':'1'})
                impersonation.stop(db,normal,current,uuid.uuid4(),'logout')
            elif normal and context not in ('','normal'):
                impersonation.record(connect,uuid.uuid4(),'stale_context_denied',normal['id'],method=self.command,path=path,status=409)
                return self.send({'error':'account context changed'},409,extra_headers={'X-Simba-Context-Mismatch':'1'})
            db.execute('DELETE FROM sessions WHERE token=%s',(token,))
            db.commit()
            return self.send({},cookie='',extra_headers={'Set-Cookie':delegate_cookie()})
        if self.command=='POST' and path in ('/login','/accept'):
            if delegated_raw and db.execute('SELECT 1 FROM sessions WHERE token=%s AND expires>%s',(token,now)).fetchone():return self.send({'error':'delegation active'},409,extra_headers={'X-Simba-Context-Mismatch':'1'})
            p=d['password']
            check(isinstance(p,str) and 12<=len(p)<=128)
            if path=='/accept':
                u=db.execute('SELECT * FROM users WHERE invite=%s AND expires>%s AND active=1 FOR UPDATE',(sha(d['key']),now)).fetchone()
                check(u,410)
                salt=secrets.token_bytes(16)
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(u['id'],))
                db.execute('DELETE FROM grants WHERE uid=%s',(u['id'],))
                db.execute('UPDATE users SET salt=%s,digest=%s,invite=NULL,expires=NULL WHERE id=%s',(salt,derive(p,salt),u['id']))
            else:
                u=db.execute('SELECT * FROM users WHERE username=%s AND active=1 AND digest IS NOT NULL FOR UPDATE',(d['username'].lower().strip(),)).fetchone()
                digest=derive(p,u['salt'] if u else bytes(16))
                check(u and secrets.compare_digest(u['digest'],digest),401)
            if path=='/accept':db.execute('DELETE FROM sessions WHERE uid=%s',(u['id'],))
            key=secrets.token_urlsafe(32)
            db.execute('DELETE FROM sessions WHERE expires<=%s',(now,))
            db.execute('INSERT INTO sessions VALUES(%s,%s,%s)',(sha(key),u['id'],now+28800))
            db.execute('UPDATE users SET last_login=%s WHERE id=%s',(now,u['id']))
            user_access.session_seen(db,u,sha(key),self.headers.get('User-Agent',''),login=True)
            user_access.audit(db,u['id'],'session.login','session','self')
            db.commit()
            return self.send({'username':u['username']},cookie=key,extra_headers={'Set-Cookie':delegate_cookie()} if delegated_raw else None)
        u=db.execute('SELECT users.* FROM users JOIN sessions ON uid=id WHERE token=%s AND sessions.expires>%s AND active=1 FOR SHARE OF users',(token,now)).fetchone()
        if not u and delegated_raw:return self.send(None,401,extra_headers={'Set-Cookie':delegate_cookie()})
        check(u,401)
        normal=u; req=uuid.uuid4(); row=impersonation.lookup(db,token,delegated_raw) if delegated_raw else None
        effective=impersonation.effective(db,normal,row) if delegated_raw else None
        def decline(code=403,target=None,action='denied'):
            impersonation.record(connect,req,action,normal['id'],row['target'] if row else target,row['id'] if row else None,self.command,path,impersonation.operation(d),code)
            return self.send({'error':'delegation denied' if code==403 else 'account context changed'},code,extra_headers={'X-Simba-Context-Mismatch':'1'} if code==409 else None)
        if path=='/impersonation/status' and self.command=='GET':
            if not delegated_raw and impersonation.primary(db,normal):impersonation.expire(db,token);db.commit()
            if delegated_raw and not effective:
                if row and row['ended'] is None:impersonation.stop(db,normal,row,req,'expired_or_revoked');db.commit()
                return self.send({'active':False,'expired':True,'context':'invalid','can_start':False})
            return self.send({'active':bool(effective),'context':str(row['id']) if effective else 'normal','can_start':not delegated_raw and impersonation.primary(db,normal),'target':{'id':effective['id'],'name':effective['name'],'role':effective['role']} if effective else None,'expires':row['expires'] if effective else None})
        if path=='/impersonation/stop' and self.command=='POST':
            if not delegated_raw or (effective and context!=str(row['id'])):return decline(409)
            impersonation.stop(db,normal,row,req);db.commit();return self.send({'ok':True},extra_headers={'Set-Cookie':delegate_cookie()})
        if path=='/impersonation/start' and self.command=='POST':
            target=d.get('target');target=target if type(target) is int and 0<target<2**63 else None
            if delegated_raw or context!='normal' or set(d)!={'target'} or target is None:return decline(403,target,'start_denied')
            try:raw,sid,expires=impersonation.start(db,normal,token,target,req)
            except PermissionError:return decline(403,target,'start_denied')
            db.commit();return self.send({'ok':True,'context':sid,'expires':expires},extra_headers={'Set-Cookie':delegate_cookie(raw)})
        if path=='/impersonation/audit' and self.command=='GET':
            if delegated_raw or context!='normal' or not impersonation.primary(db,normal):return decline(403,action='audit_denied')
            rows=db.execute('SELECT seq,request_id::text,delegation::text,actor,target,ts,action,method,path,operation,status FROM simba_delegate_audit ORDER BY seq DESC LIMIT 200').fetchall()
            return self.send({'rows':rows})
        if path.startswith('/android-pilot/'):
            check(not delegated_raw and context in ('','normal'),403)
            check(self.command=='GET' and not urlsplit(self.path).query,404)
            if path=='/android-pilot/alarm-plan':
                return self.send(android_pilot.alarm_plan(db,normal['id'],now),cache_control='no-store')
            check(normal['role']=='owner',403)
            return android_pilot.handle(self,path)
        if path=='/release-guide-state':
            check(not delegated_raw and context in ('','normal'),403)
            marker=BOOT_CSS_MARKER
            if self.command=='GET':
                q=guide_parse_qs(urlsplit(self.path).query,keep_blank_values=True)
                check(q=={'marker':[marker]},409)
            elif self.command=='POST':
                check(not urlsplit(self.path).query and set(d)=={'marker','uid'},400)
                check(d['marker']==marker,409)
                check(type(d['uid']) is str and d['uid']==str(normal['id']),409)
                db.execute('INSERT INTO simba_release_guide_ack(uid,marker,acknowledged) VALUES(%s,%s,%s) ON CONFLICT(uid,marker) DO NOTHING',(normal['id'],marker,now))
                db.commit()
            else:return self.send(None,404)
            acknowledged=db.execute('SELECT 1 FROM simba_release_guide_ack WHERE uid=%s AND marker=%s',(normal['id'],marker)).fetchone()
            return self.send({'marker':marker,'uid':str(normal['id']),'acknowledged':bool(acknowledged)})
        if delegated_raw:
            media=self.command=='GET' and (path.startswith('/font-assets/') or path=='/avatar')
            if not effective or (context!=str(row['id']) and not media):return decline(409,action='context_denied')
            if not impersonation.allowed(path,self.command,d):return decline(403)
            op=impersonation.operation(d);impersonation.record(connect,req,'attempt',normal['id'],effective['id'],row['id'],self.command,path,op)
            self.delegate_audit=dict(req=req,actor=normal['id'],target=effective['id'],id=row['id'],path=path,op=op)
            u=effective
        elif context not in ('','normal'):
            return decline(409,action='stale_context_denied')
        if path.startswith('/font-assets/'):
            name=path.removeprefix('/font-assets/')
            check(self.command=='GET' and name in FONT_ASSETS,404)
            f=Path('private-fonts')/name
            check(f.is_file(),404)
            return self.send(f.read_bytes(),200,'font/woff2' if name.endswith('.woff2') else 'font/woff')
        role=u['role']
        user_access.session_seen(db,normal,token,self.headers.get('User-Agent',''))
        if self.command!='GET':store.actor(db,u['id'])
        # Serialize document access with cross-project transfer before checking scope.
        if path.startswith('/doc-') or path in ('/native-doc','/native-doc-meta','/editor.html','/editor-state','/document-history'):
            db.execute('SELECT pg_advisory_xact_lock_shared(735126)' if self.command=='GET' else 'SELECT pg_advisory_xact_lock(735126)')
        user_enforce.route_gate(db,u,path,self.command,self.path,d)
        if path in rpt_routes.ROUTES:return rpt_routes.handle(self,db,u,path,d)
        if path in automation_routes.ROUTES:return automation_routes.handle(self,db,u,path,d)
        if path=='/product-help' and self.command=='GET':
            import product_capabilities as pc
            try:return self.send(pc.guide_catalog(db,u['id']))
            except PermissionError:return self.send({'error':'راهنما در محدوده مجاز حساب در دسترس نیست.'},403)
            except (ValueError,OSError,TypeError,KeyError):return self.send({'error':'راهنمای این نسخه موقتاً در دسترس نیست.'},503)
        if path=='/feed' and self.command=='GET' and user_enforce.engaged(db,u):return self.send(user_enforce.safe_feed(db,u))
        if path in user_routes.ROUTES:return user_routes.handle(self,db,u,path,d,token)
        if path.startswith('/api/v1/'):return arc_api.route(self,db,u,path,d)
        if path in task_routes.ROUTES:return task_routes.handle(self,db,u,path,d)
        if path in relation_routes.ROUTES:return relation_routes.handle(self,db,u,path,d)
        if path in ai_tool_routes.ROUTES:return ai_tool_routes.handle(self,db,u,path,d)
        if path in ('/workbook','/workbook-action','/workbook-record','/workbook-export','/workbook-file'):
            return workbook.handle(self,db,u,path,d)
        if path in ('/notification-settings','/notification-history','/notification-event','/notification-read','/notification-viewed','/notification-retry','/notification-reminders','/notification-snooze','/notification-groups','/notification-group-send'):
            from urllib.parse import parse_qs
            args={k: vals[-1] for k,vals in parse_qs(urlsplit(self.path).query).items()} if self.command=='GET' else d
            try:
                result=ntf_engine.handle(db,u,path,self.command,args)
                db.commit()
                return self.send(result)
            except PermissionError:
                db.rollback();return self.send(None,403)
            except (ValueError,TypeError,KeyError,OverflowError):
                db.rollback();return self.send(None,400)
        if path in ('/calendar-data','/calendar-meeting','/calendar-note','/calendar-action'):
            from urllib.parse import parse_qs
            q=parse_qs(urlsplit(self.path).query)
            try:
                if path=='/calendar-data' and self.command=='GET':
                    lo=q.get('from',[''])[0];hi=q.get('to',[''])[0]
                    project=q.get('project',[None])[0];members=q.get('members',[''])[0]
                    result=calendar_module.get(db,u,lo,hi,q.get('scope',['personal'])[0],int(project) if project else None,[int(x) for x in members.split(',')] if members else [])
                elif path=='/calendar-meeting' and self.command=='GET':
                    result=calendar_module.get_meeting(db,u,q.get('id',[''])[0])
                elif path=='/calendar-note' and self.command=='GET':
                    result=calendar_module.get_note(db,u,q.get('id',[''])[0])
                elif path=='/calendar-action' and self.command=='POST':
                    result=calendar_module.act(db,u,d);db.commit()
                else:return self.send(None,404)
                return self.send(result)
            except PermissionError:
                db.rollback();return self.send({'error':'calendar access denied'},403)
            except (ValueError,TypeError,KeyError,OverflowError) as exc:
                db.rollback();return self.send({'error':str(exc)},400)
        if path=='/project-reminders':
            try:
                if self.command=='GET':
                    from urllib.parse import parse_qs
                    result=project_hub.get(db,u,parse_qs(urlsplit(self.path).query).get('id',[''])[0])
                elif self.command=='POST':
                    result=project_hub.act(db,u,d)
                    db.commit()
                else:return self.send(None,404)
                return self.send(result)
            except PermissionError:
                db.rollback();return self.send(None,403)
            except (ValueError,TypeError,KeyError,OverflowError):
                db.rollback();return self.send(None,400)

        if path=='/doc-find':
            check(self.command=='POST' and role!='guest',403)
            q=d.get('q');check(validstr(q,120))
            allowed={str(p['id']) for p in sync.project_list(db,u)}|{''}
            db.execute("SET LOCAL statement_timeout='2s'")
            rows=db.execute('''SELECT e.id AS doc FROM entities e
               LEFT JOIN document_search s ON s.doc=e.id
               LEFT JOIN native_doc_blocks n ON n.doc=e.id LEFT JOIN editor_documents l ON l.doc=e.id
               WHERE e.kind='docs' AND coalesce(e.payload->>'project','')=ANY(%s)
               AND strpos(lower(translate(CASE WHEN ((n.rev=s.rev AND s.source='native') OR (n.doc IS NULL AND l.rev=s.rev AND s.source='legacy'))
                   AND left(s.content,50000)=coalesce(e.payload->>'body','') THEN s.content ELSE coalesce(e.payload->>'body','') END,'يك','یک')),
                   lower(translate(%s,'يك','یک')))>0 ORDER BY e.position LIMIT 15''',(list(allowed),q.strip())).fetchall()
            return self.send(dict(ids=[x['doc'] for x in rows]))
        if path=='/rule-history':
            check(self.command=='POST' and role in ('owner','admin','manager'),403)
            pid=int(d['pid'])
            check(any(p['id']==pid and (role!='manager' or p['created_by']==u['id']) for p in sync.project_list(db,u)),403)
            rows=db.execute('SELECT kind,ts,actor,task,detail FROM project_rule_runs WHERE project=%s ORDER BY id DESC LIMIT 30',(pid,)).fetchall()
            return self.send(dict(runs=rows))
        if path=='/public-web-settings':
            import public_web as pw
            try:
                if self.command=='GET':return self.send(pw.settings(db,u['id']))
                check(self.command=='POST',405)
                out=pw.update_settings(db,u['id'],d);db.commit();return self.send(out)
            except PermissionError:return self.send(None,403)
            except (TypeError,ValueError,KeyError):return self.send(None,400)
        if path=='/assistant-memory':
            if self.command=='GET':return self.send(bridge.context_settings(db,u['id']))
            check(self.command=='POST' and set(d)=={'depth','seconds','reset'})
            depth,seconds=d['depth'],d['seconds']
            check(type(depth)==type(seconds)==int and type(d['reset'])==bool and 0<=depth<=16 and 0<=seconds<=86400)
            cutoff=int(time.time()) if d['reset'] or depth==0 or seconds==0 else 0
            db.execute('''INSERT INTO simba_context_settings(uid,depth,seconds,since_ts) VALUES(%s,%s,%s,%s)
                ON CONFLICT(uid) DO UPDATE SET depth=excluded.depth,seconds=excluded.seconds,
                since_ts=greatest(simba_context_settings.since_ts,excluded.since_ts)''',(u['id'],depth,seconds,cutoff))
            if cutoff:local_llm.local_memory.reset(db,u['id'])
            db.commit()
            return self.send(dict(ok=True))
        if path=='/disk-notify':
            check(role=='owner',403)
            if self.command=='GET':return self.send(disk_notify.read(db,u))
            check(self.command=='POST',405)
            out=disk_notify.configure(db,u,d)
            db.commit()
            return self.send(out)
        if path=='/disk-cleanup':
            check(role=='owner',403)
            if self.command=='GET':return self.send(disk_cleanup.read(db,u))
            check(self.command=='POST',405)
            try:
                if d.get('op')=='plan':out=disk_cleanup.plan(db,u,d)
                elif d.get('op')=='confirm':out=disk_cleanup.confirm(db,u,d)
                else:raise ValueError()
            except OSError:return self.send({'error':'فایل آزمایشی یا وضعیت قرنطینه نیازمند بررسی است.'},409)
            db.commit()
            return self.send(out)
        if path=='/disk-quota':
            check(role=='owner',403)
            if self.command=='GET':return self.send(disk_quota.read(db,u))
            check(self.command=='POST',405)
            out=disk_quota.configure(db,u,d)
            db.commit()
            return self.send(out)
        if path in ('/disk-summary','/disk-files','/disk-alert','/disk-review'):
            check(role=='owner',403)
            if path=='/disk-summary':
                check(self.command=='GET',405)
                return self.send(disk_metrics.read(db))
            if path=='/disk-review':
                check(self.command=='GET',405)
                return self.send(disk_metrics.review(db))
            if path=='/disk-files':
                from urllib.parse import parse_qs
                check(self.command=='GET',405)
                return self.send(disk_metrics.files(db,{k:v[0] for k,v in parse_qs(urlsplit(self.path).query).items()}))
            check(self.command=='POST',405)
            out=disk_metrics.alert_action(db,u,d)
            db.commit()
            return self.send(out)
        if path=='/remove-member':
            check(role in ('owner','admin','manager') and self.command=='POST',403)
            pid=int(d['project']);member=int(d['uid'])
            p=db.execute('SELECT * FROM projects WHERE id=%s AND restricted FOR UPDATE',(pid,)).fetchone()
            check(p and (role in ('owner','admin') or p['created_by']==u['id']) and p['created_by']!=member,403)
            check(not db.execute("SELECT id FROM task_index WHERE project=%s AND assignee=%s LIMIT 1",(pid,member)).fetchone(),409)
            check(db.execute('DELETE FROM project_members WHERE project=%s AND uid=%s',(pid,member)).rowcount,404)
            db.execute("INSERT INTO simba_project_audit(project,actor,member,event,ts) VALUES(%s,%s,%s,'removed',%s)",(pid,u['id'],member,int(time.time())))
            user_access.revoke_all(db,member)
            user_access.audit(db,u['id'],'project.member_remove','project',pid,changes={'member':member})
            db.execute('UPDATE workspace SET rev=rev+1 WHERE id=1')
            db.commit()
            return self.send(dict(ok=True))
        if path=='/quick-transcribe':
            check(self.command=='POST',404)
            result,status=web_voice.transcribe_only(db,u,d)
            db.commit()
            return self.send(result,status)
        if path=='/voice-media':
            check(self.command=='GET',404)
            from urllib.parse import parse_qs
            eid=parse_qs(urlsplit(self.path).query).get('id',[''])[0]
            check(re.fullmatch('[0-9]{1,18}',eid),404)
            a=web_voice.get(db,u['id'],int(eid));check(a,404)
            raw=bytes(a['body']);headers={'Accept-Ranges':'bytes','X-Content-Type-Options':'nosniff'}
            rng=self.headers.get('Range','')
            if rng:
                m=re.fullmatch(r'bytes=(\d*)-(\d*)',rng)
                if not m or not any(m.groups()):return self.send(b'',416,a['mime'],extra_headers={'Content-Range':f'bytes */{len(raw)}'})
                lo=int(m[1]) if m[1] else max(0,len(raw)-int(m[2]));hi=min(len(raw)-1,int(m[2])) if m[1] and m[2] else len(raw)-1
                if lo>hi or lo>=len(raw):return self.send(b'',416,a['mime'],extra_headers={'Content-Range':f'bytes */{len(raw)}'})
                headers['Content-Range']=f'bytes {lo}-{hi}/{len(raw)}';return self.send(raw[lo:hi+1],206,a['mime'],extra_headers=headers)
            return self.send(raw,200,a['mime'],extra_headers=headers)
        if path=='/web-image-ocr':
            import image_ocr
            check(self.command=='POST',404)
            result,status=image_ocr.handle(db,u,d)
            db.commit()
            return self.send(result,status)
        if path=='/web-voice':
            check(self.command=='POST',404)
            result,status=web_voice.handle(db,u,d)
            db.commit()
            return self.send(result,status)
        if path=='/avatar':
            if self.command=='GET':
                from urllib.parse import parse_qs
                uid=int(parse_qs(urlsplit(self.path).query).get('id',[u['id']])[0])
                photo=profile_avatar.get(db,u,uid)
                check(photo,404)
                return self.send(photo,200,'image/jpeg')
            check(self.command=='POST',404)
            out=profile_avatar.save(db,u,d)
            db.commit()
            return self.send(out)
        if path in ('/doc-tree','/doc-tree-action','/doc-comments','/doc-comment-action','/doc-mentions','/doc-search','/doc-storage','/doc-embed-sheets','/doc-embed-data','/doc-versions','/doc-version-action','/doc-presence','/doc-export','/doc-import','/doc-drafts','/doc-draft-action'):
            from urllib.parse import parse_qs
            q=parse_qs(urlsplit(self.path).query,keep_blank_values=True)
            arg=lambda k,default='':q.get(k,[default])[0]
            is_get=path in ('/doc-tree','/doc-comments','/doc-mentions','/doc-storage','/doc-embed-sheets','/doc-embed-data','/doc-versions','/doc-export','/doc-drafts')
            check(self.command==('GET' if is_get else 'POST'),404)
            check(role!='guest',403)
            try:
                if path=='/doc-tree':out=doc_tree.get(db,u,arg('project',None))
                elif path=='/doc-tree-action' and d.get('op') in doc_transfer.OPS:out=doc_transfer.action(db,u,d)
                elif path=='/doc-tree-action':
                    renamed=None
                    if d.get('op')=='rename' and db.execute("SELECT 1 FROM entities WHERE kind='docs' AND id=%s",(d.get('id'),)).fetchone():
                        renamed=doc_knowledge.scope(db,u,d['id'],write=True,active=True)
                        doc_collab._capture(db,renamed,native_docs.get(db,renamed,False))
                    out=doc_tree.action(db,u,d)
                    if renamed:
                        changed=doc_knowledge.scope(db,u,d['id'])
                        doc_collab._capture(db,changed,native_docs.get(db,changed,False),u['id'])
                elif path=='/doc-comments':out=doc_knowledge.get_comments(db,u,arg('id'))
                elif path=='/doc-comment-action':out=doc_knowledge.comment_action(db,u,d)
                elif path=='/doc-mentions':out=doc_knowledge.mention_search(db,u,arg('id'),arg('q'))
                elif path=='/doc-search':out=doc_knowledge.search_docs(db,u,d.get('q',''),d.get('project'))
                elif path=='/doc-storage':out=doc_knowledge.storage(db,u,arg('id'))
                elif path=='/doc-embed-sheets':out=doc_knowledge.embed_sheets(db,u,arg('id'))
                elif path=='/doc-embed-data':
                    did=arg('doc');sid=arg('id');view=arg('view');doc=doc_knowledge.scope(db,u,did)
                    check(sid in {x['id'] for x in doc_knowledge.embed_sheets(db,u,did)['sheets']},403)
                    check(not view or view in {v['id'] for v in workbook.view_list(db,u,sid) if v['shared']},403)
                    limit=int(arg('limit','20'));check(1<=limit<=100 and len(arg('q'))<=200)
                    out=workbook.data_page(db,u,dict(id=sid,view=view,limit=str(limit),q=arg('q')))
                    out['views']=[v for v in out['views'] if v['shared']]
                    out['canWrite']=out['canWrite'] and doc_tree.is_active(db,did)
                elif path=='/doc-versions':out=doc_collab.get_versions(db,u,arg('id'))
                elif path=='/doc-version-action':
                    did=d['doc'];op=d['op']
                    if op=='compare':out=doc_collab.compare_versions(db,u,did,d['left_id'],d['right_id'])
                    elif op=='view':out=doc_collab.view_version(db,u,did,d['version_id'])
                    elif op=='name':out=doc_collab.name_version(db,u,did,d['version_id'],d['name'])
                    elif op=='restore':
                        doc_knowledge.scope(db,u,did,write=True,active=True)
                        out=doc_collab.restore(db,u,did,d,check)
                        if out.get('blocks') is not None:doc_knowledge.check_embeds(db,u,doc_knowledge.scope(db,u,did),out['blocks'])
                    else:raise ValueError('version operation')
                elif path=='/doc-drafts':out=doc_drafts.list_drafts(db,u,arg('id'))
                elif path=='/doc-draft-action':out=doc_drafts.action(db,u,d)
                elif path=='/doc-presence':
                    doc_knowledge.scope(db,u,d['doc'],active=True)
                    out=doc_collab.presence(db,u,d['doc'],d.get('editing',False))
                elif path=='/doc-export':
                    doc=doc_knowledge.scope(db,u,arg('id'));st=native_docs.get(db,doc,False)
                    blocks=st['blocks'] if st['source']=='native' else st['legacy'] if st['source']=='legacy' else []
                    metadata={'conflict':bool(st['conflict']),'revision':st['rev'],'legacyRevision':st['legacy_rev']}
                    idx=db.execute('SELECT content FROM document_search WHERE doc=%s AND source=%s AND rev=%s',(doc['id'],st['source'],st['rev'] if st['source']=='native' else st['legacy_rev'])).fetchone()
                    if idx and idx['content'][:50000]==st['body']:body=idx['content']
                    else:body=st['body']
                    envelope=doc_compat.pack(st['title'],st['source'],blocks,body,metadata)
                    # JSON stays portable; readable export needs top-level conflict to warn against stale blocks.
                    kind=doc_exports.normalize_kind(arg('kind','json'))
                    if kind!='json':envelope['conflict']=bool(st['conflict'])
                    raw=doc_exports.export_document(envelope,kind,arg('source',None))
                    return self.send(raw,200,doc_exports.CONTENT_TYPES[kind],extra_headers={'Content-Disposition':doc_exports.content_disposition(st['title'],kind),'X-Content-Type-Options':'nosniff'})
                elif path=='/doc-import':
                    check(role in ('owner','admin','manager','member'),403)
                    env=doc_compat.unpack(d['data'])
                    if env.get('metadata',{}).get('conflict'):raise ValueError('سند دارای تعارض ذخیره است؛ ابتدا نسخه موردنظر را مشخص کنید.')
                    title=env['title'] or 'سند واردشده'
                    if env['source']=='legacy':blocks=doc_compat.to_native(env['blocks'])
                    elif env['source']=='native':blocks=env['blocks']
                    else:
                        import html
                        blocks=[{'id':secrets.token_hex(8),'type':'paragraph','data':{'text':html.escape(x)}} for x in env['body'].split('\n')] if env['body'] else []
                    check(native_docs.validate(blocks))
                    warnings=[]
                    if any(b['type']=='legacyReference' for b in blocks):warnings.append('بلوک‌های قالب‌بندی‌شدهٔ قدیمی با دادهٔ اصلی، در بلوک آرشیوی محافظت می‌شوند؛ ویرایش آن‌ها نیاز به تبدیل صریح دارد.')
                    if env['source']=='legacy':warnings.append('دادهٔ اصلی تمام بلوک‌های قدیمی محفوظ است. تبدیل قابلیت ویرایش برای انواع ناسازگار خودکار نیست.')
                    plain=env['body']
                    if not plain and blocks:
                        try:plain=doc_compat.plain_native(blocks)
                        except (doc_compat.CompatError,doc_collab.MergeError):plain='\n'.join(doc_knowledge.block_text(b) for b in blocks)
                    check(len(plain)<=2000000)
                    did=d.get('doc')
                    if did:
                        doc=doc_knowledge.scope(db,u,did,write=True,active=True);st=native_docs.get(db,doc,False)
                        check(not st['conflict'],409)
                        # Legacy original must remain archived, not overwritten implicitly.
                        check(st['source']!='legacy',409)
                        doc_knowledge.check_embeds(db,u,doc,blocks)
                    else:
                        doc={'project':str(d.get('project') or '')}
                        check(doc['project'] in doc_knowledge.visible_ids(db,u),403)
                        doc_knowledge.check_embeds(db,u,doc,blocks)
                    totals={'blocks':len(blocks),'rows':sum(len(b['data'].get('content',[])) for b in blocks if b['type']=='table'),'files':sum(b['type']=='attachment' for b in blocks),'legacy_references':sum(b['type']=='legacyReference' for b in blocks)}
                    if d.get('preview') is True:
                        return self.send(dict(title=title,compatible=True,totals=totals,warnings=warnings,errors=[],**({k:st[k] for k in ('rev','legacy_rev','base','body_sha')} if did else {})))
                    check(d.get('preview') is False)
                    if did:
                        check(all(d.get(k)==st[k] for k in ('rev','legacy_rev','base','body_sha')),409)
                    else:
                        result=doc_tree.action(db,u,dict(op='document_create',title=title,project=doc['project'],parent=d.get('parent')))
                        did=result['id'];doc=doc_knowledge.scope(db,u,did,write=True,active=True);st=native_docs.get(db,doc,False)
                    payload={k:st[k] for k in ('rev','legacy_rev','base','body_sha')}
                    payload.update(title=title,plain=plain,blocks=blocks)
                    out=doc_collab.save(db,doc,u,payload,check)
                    if not out.get('merge_conflict'):
                        from psycopg.types.json import Jsonb
                        db.execute("INSERT INTO simba_doc_imports(doc,project,version_id,digest,envelope,actor,ts) VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(doc,digest) DO NOTHING",(did,str(doc.get('project') or ''),out.get('version_id'),hashlib.sha256(json.dumps(d['data'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),Jsonb(d['data']),u['id'],int(time.time())))
                    out.update(id=did,warnings=warnings,totals=totals)
                status=409 if isinstance(out,dict) and out.get('merge_conflict') else 200
                db.commit()
                return self.send(out,status)
            except doc_tree.DocTreeError as exc:
                db.rollback();return self.send({'error':exc.message},exc.status)
            except PermissionError:
                db.rollback();return self.send({'error':'دسترسی ندارید.'},403)
            except (doc_compat.CompatError,doc_exports.DocumentExportError,doc_collab.MergeError) as exc:
                db.rollback();return self.send({'error':str(exc)},400)

        if path in ('/editor.html','/editor-state','/native-doc','/native-doc-meta','/document-history'):
            from urllib.parse import parse_qs
            doc_id=parse_qs(urlsplit(self.path).query).get('id',[''])[0]
            check(role!='guest',403)
            row=db.execute("SELECT payload FROM entities WHERE kind='docs' AND id=%s",(doc_id,)).fetchone()
            check(row,404)
            doc=row['payload']
            check(sync.visible({'docs':[doc]},sync.project_list(db,u))['docs'],403)
            if path=='/document-history':
                check(self.command=='GET' and role in ('owner','admin'),403)
                rows=db.execute('''SELECT id,title,source,rev,ts,replaced_by,left(content,500) AS preview,
                        coalesce(jsonb_array_length(blocks),0) AS block_count FROM simba_document_history
                        WHERE doc=%s AND project=%s ORDER BY id DESC LIMIT 25''',(doc_id,doc.get('project',''))).fetchall()
                return self.send(dict(rows=rows))
            if path=='/native-doc-meta':
                check(self.command=='GET' and doc_tree.is_active(db,doc_id),403)
                return self.send(native_docs.get(db,doc,False,metadata_only=True))
            if path=='/native-doc':
                if self.command=='GET':return self.send(native_docs.get(db,doc))
                check(self.command=='POST' and role in ('member','manager','owner','admin'),403)
                check(doc_tree.is_active(db,doc_id),403)
                try:
                    doc_knowledge.check_embeds(db,u,doc,d.get('blocks'))
                    out=doc_collab.save(db,doc,u,d,check)
                except PermissionError:
                    db.rollback();return self.send({'error':'دسترسی ندارید.'},403)
                db.commit();return self.send(out,409 if out.get('merge_conflict') else 200)
            if path=='/editor.html':
                check(self.command=='GET' and role in ('member','manager','owner','admin'),403)
                return self.send(b'',303,'text/plain',extra_headers={'Location':'/#document='+doc_id})
            # The legacy blocks remain available to native migration, but no old tab
            # can overwrite the canonical document after the one-editor switch.
            check(self.command=='GET',409)
            current=db.execute('SELECT rev,blocks FROM editor_documents WHERE doc=%s',(doc_id,)).fetchone()
            rev=current['rev'] if current else 0
            return self.send(dict(appearance={k:u[k] for k in ('font','size','accent','theme')},rev=rev,blocks=current['blocks'] if current else None,title=doc['title'],body=doc['body'],readOnly=True))

        if self.command=='POST' and path=='/offline-change':
            import pwa_offline
            try:out=pwa_offline.apply(db,u,d)
            except store.Conflict as e:db.rollback();return self.send(e.details,409)
            db.commit()
            return self.send(out)
        if (path=='/push-devices' and self.command=='GET') or (self.command=='POST' and path in ('/push-enable','/push-disable','/push-options','/push-test')):
            import pwa_device
            out=pwa_device.handle(db,u,path,d,check,publish=ntf_engine.publish)
            db.commit()
            return self.send(out)
        if (path=='/push-key' and self.command=='GET') or (self.command=='POST' and path in ('/push-enable','/push-disable','/offline-create')):
            out=phone.handle(db,u,path,d,check)
            db.commit()
            return self.send(out)
        manage=role in ('owner','admin')
        if self.command=='GET' and path=='/chat-history':
            from urllib.parse import parse_qs
            before=parse_qs(urlsplit(self.path).query).get('before',[''])[0]
            check(re.fullmatch('[0-9]{1,18}',before) and int(before)>0,400)
            return self.send(sync.chat_page(db,u['id'],int(before)))
        if (self.command=='GET' and path=='/feed') or (self.command=='POST' and path in ('/seen','/retry','/pair','/unlink','/cancel','/read','/message','/bot','/reminder')):
            out=sync.handle(db,u,path,d,check)
            db.commit()
            return self.send(out)
        if self.command=='GET' and path=='/state':
            compact_mode=urlsplit(self.path).query=='compact=1'
            if compact_mode:rev=db.execute('SELECT rev FROM workspace WHERE id=1').fetchone()['rev']
            else:rev,body=db.execute('SELECT rev,value::text AS body FROM workspace CROSS JOIN normalized_workspace WHERE id=1').fetchone().values()
            protected=user_enforce.engaged(db,u)
            projects=[] if role=='guest' else task_planning.decorate_projects(db,u,sync.project_list(db,u))
            if protected:
                projects=user_enforce.filter_projects(db,u,projects)
                # Aggregated planning details may count a denied task.
                projects=[{k:p[k] for k in ('id','title','restricted','promote','notify_done','created_by') if k in p} for p in projects]
                manage=False
            for project in projects:
                if project['restricted'] and (manage or project['created_by']==u['id']):
                    project['members']=[row['uid'] for row in db.execute('SELECT uid FROM project_members WHERE project=%s',(project['id'],))]
            versions={}
            obj=workbook.compact_workspace(db,u,projects,versions) if compact_mode else workbook.filter_visible_records(db,u,with_keys(sync.visible(json.loads(body),projects)))
            if protected:obj=user_enforce.filter_workspace(db,u,obj,compact_mode)
            if role=='guest':
                obj=dict(tasks=[dict(t,sheet='',doc='',project='') for t in obj['tasks'] if t.get('uid')==u['id']],docs=[],sheets=[])
            people=[public(x,manage) for x in db.execute('SELECT * FROM users ORDER BY id') if manage or (x['active'] and role!='guest') or x['id']==u['id']]
            me={k:u[k] for k in ('id','username','name','role','theme','accent','size','font','font_heading','font_controls')}
            me['available_fonts']=available_fonts()
            profile_avatar.add_versions(db,me,people)
            if not compact_mode:versions={r['id']:r['version'] for r in db.execute("SELECT id,version FROM arc.objects WHERE kind='tasks' AND scope='' AND id=ANY(%s)",([t['id'] for t in obj['tasks']],))}
            project_codes,entity_codes=object_codes.state_maps(db,projects,obj)
            return self.send(dict(me=me,people=people,rev=rev,value=obj,taskVersions=[versions[t['id']] for t in obj['tasks']],projects=[] if role=='guest' else projects,projectCodes=project_codes,entityCodes=entity_codes))
        if self.command=='PUT' and path=='/state':
            check(role in ('owner','admin','manager','member'),403)
            rev,old=db.execute('SELECT rev,body FROM arc_workspace WHERE id=1 FOR UPDATE').fetchone().values()
            check(rev==int(self.headers['If-Match']),409)
            if d.pop('compact',False):d=workbook.hydrate(with_keys(json.loads(old)),d)
            if set(d)=={'changes'}:
                current=with_keys(sync.visible(json.loads(old),sync.project_list(db,u)))
                check(isinstance(d['changes'],list) and 1<=len(d['changes'])<=500)
                lookup={k:{x['id']:x for x in rows} for k,rows in current.items()}
                for item in d['changes']:
                    check(isinstance(item,dict) and isinstance(item['id'],str) and item['kind'] in current)
                    row=lookup[item['kind']].get(item['id'])
                    check(row is not None,409)
                    if 'cells' in item:
                        check(item['kind']=='sheets' and isinstance(item['cells'],list))
                        for y,x,v in item['cells']:
                            check(type(y)==type(x)==int and 0<=y<len(row['rows']) and 0<=x<len(row['cols']) and isinstance(v,str))
                            row['rows'][y][x]=v
                    else:
                        check(isinstance(item['value'],dict) and item['value']['id']==row['id'])
                        row.clear();row.update(item['value'])
                d=current
            check(sync.merge_visible(db,u,json.loads(old),d),403)
            previous_docs={x['id']:x for x in json.loads(old)['docs']}
            next_docs={x['id']:x for x in d['docs']}
            check(set(previous_docs)<=set(next_docs),409)
            check(all(x==next_docs[i] or (doc_tree.is_active(db,i) and x.get('project','')==next_docs[i].get('project','')) for i,x in previous_docs.items()),409)
            workbook.guard_legacy(db,u,json.loads(old),d)
            changed_docs=[x for i,x in next_docs.items() if i not in previous_docs or x!=previous_docs[i]]
            for x in changed_docs:
                prev=previous_docs.get(x['id'])
                if prev:doc_collab._capture(db,prev,native_docs.get(db,prev,False))
            task_guard=task_service.effects(db,u['id'],json.loads(old),d,role)
            workbook.legacy_record_meta(db,u,json.loads(old),d)
            store.apply(db,json.loads(old),d)
            for x in changed_docs:doc_collab._capture(db,x,native_docs.get(db,x,False),u['id'])
            final_rev=task_runtime.after_write(db,json.loads(old),d)
            db.commit()
            return self.send(dict(rev=final_rev,warnings=task_guard.get('warnings',[])))
        check(self.command=='POST',404)
        if path=='/rules':
            check(role in ('owner','admin','manager'),403)
            project=db.execute('SELECT created_by,restricted FROM projects WHERE id=%s FOR UPDATE',(int(d['pid']),)).fetchone()
            check(project and (manage or project['created_by']==u['id']),403)
            db.execute('UPDATE projects SET notify_done=%s,promote=%s WHERE id=%s',(d['notify']=='yes',d['promote']=='yes',int(d['pid'])))
            sync.log_rule(db,d['pid'],'config',u['id'],'اعلان سازنده '+('فعال' if d['notify']=='yes' else 'غیرفعال')+' · ارتقای اولویت '+('فعال' if d['promote']=='yes' else 'غیرفعال'))
            if project['restricted']:
                for key in d:
                    if key.startswith('pm_'):
                        uid=int(key[3:])
                        check(db.execute("SELECT id FROM users WHERE id=%s AND active=1 AND role!='guest'",(uid,)).fetchone())
                        db.execute('INSERT INTO project_members VALUES(%s,%s) ON CONFLICT DO NOTHING',(int(d['pid']),uid))
            relation_lifecycle.refresh(db)
            db.commit()
            return self.send({})
        if path=='/project':
            check(role in ('owner','admin','manager'),403)
            title=d['title'].strip()
            check(validstr(title,100) and title)
            row=db.execute('INSERT INTO projects(title,created_by,notify_done) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id',(title,u['id'],d.get('notify')=='yes')).fetchone()
            check(row,409)
            private=d.get('privacy')=='private'
            db.execute('UPDATE projects SET restricted=%s,promote=%s WHERE id=%s',(private,d.get('promote')=='yes',row['id']))
            if private:
                for uid in {u['id']}|{int(k[3:]) for k in d if k.startswith('pm_')}:
                    check(db.execute("SELECT id FROM users WHERE id=%s AND active=1 AND role!='guest'",(uid,)).fetchone())
                    db.execute('INSERT INTO project_members VALUES(%s,%s)',(row['id'],uid))
            relation_lifecycle.refresh(db)
            db.commit()
            return self.send(row)
        if path=='/prefs':
            check(self.command=='POST',404)
            if set(d)=={'font','font_heading','font_controls'}:
                fonts=available_fonts()
                check(isinstance(d['font'],str) and d['font'] in fonts and all(isinstance(d[k],str) and d[k] in ('',)+fonts for k in ('font_heading','font_controls')))
                db.execute('UPDATE users SET font=%s,font_heading=%s,font_controls=%s WHERE id=%s',(d['font'],d['font_heading'],d['font_controls'],u['id']))
            else:
                check(set(d) in ({'theme','size','accent'},{'theme','font','size','accent'}))
                check(d['theme'] in ('light','dark','system') and d['accent'] in ('iris','sea','rose','blue','teal','amber') and type(d['size'])==int and 13<=d['size']<=21)
                if 'font' in d:
                    check(isinstance(d['font'],str) and d['font'] in available_fonts())
                    db.execute('UPDATE users SET theme=%s,font=%s,size=%s,accent=%s WHERE id=%s',(d['theme'],d['font'],d['size'],d['accent'],u['id']))
                else:
                    db.execute('UPDATE users SET theme=%s,size=%s,accent=%s WHERE id=%s',(d['theme'],d['size'],d['accent'],u['id']))
            db.commit()
            return self.send({})
        if path=='/profile':
            check(validstr(d['name'],60))
            profile_before=db.execute('SELECT name,salt,digest FROM users WHERE id=%s FOR UPDATE',(u['id'],)).fetchone()
            db.execute('UPDATE users SET name=%s WHERE id=%s',(d['name'].strip(),u['id']))
            if d.get('password'):
                check(12<=len(d['password'])<=128 and secrets.compare_digest(derive(d['old'],profile_before['salt']),profile_before['digest']),403)
                salt=secrets.token_bytes(16)
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(u['id'],))
                db.execute('DELETE FROM grants WHERE uid=%s',(u['id'],))
                db.execute('UPDATE users SET salt=%s,digest=%s,invite=NULL,expires=NULL WHERE id=%s',(salt,derive(d['password'],salt),u['id']))
                db.execute('DELETE FROM sessions WHERE uid=%s AND token!=%s',(u['id'],token))
                impersonation.revoke(db,u['id'],'password_changed')
            if profile_before['name']!=d['name'].strip() or d.get('password'):pn.account(db,u['id'])
            db.commit()
            return self.send({})
        check(manage and path=='/team',403)
        roles=['manager','member','viewer','guest']+(['admin'] if role=='owner' else [])
        op=d['op']
        if op=='create':
            name=d['name'].strip()
            username=d['username'].strip().lower()
            check(re.fullmatch('[a-z0-9][a-z0-9._-]{2,31}',username) and validstr(name,60))
            check(d['role'] in roles,403)
            uid=db.execute('INSERT INTO users(username,name,role,theme,accent) VALUES(%s,%s,%s,%s,%s) RETURNING id',(username,name,d['role'],'light','rose')).fetchone()['id']
        else:
            uid=d['id']
            t=db.execute('SELECT * FROM users WHERE id=%s FOR UPDATE',(uid,)).fetchone()
            check(t and t['role'] in roles,403)
            if op=='edit':
                check(d['role'] in roles and validstr(d['name'],60),403)
                if d['role']!=t['role'] and d['role'] not in ('admin','owner'):
                    check(not db.execute("SELECT t.id FROM task_index t JOIN projects p ON p.id=t.project WHERE t.assignee=%s AND p.restricted AND (%s='guest' OR NOT EXISTS(SELECT FROM project_members WHERE uid=%s AND project=p.id))",(uid,d['role'],uid)).fetchone(),409)
                    if d['role']=='guest':db.execute('DELETE FROM project_members WHERE uid=%s',(uid,))
                db.execute('UPDATE users SET role=%s,name=%s WHERE id=%s',(d['role'],d['name'].strip(),uid))
                if d['role']!=t['role']:
                    user_access.revoke_all(db,uid)
                    db.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
                    db.execute('DELETE FROM grants WHERE uid=%s',(uid,))
                    db.execute('DELETE FROM sessions WHERE uid=%s',(uid,))
                    db.execute("UPDATE events SET status='local' WHERE uid=%s AND task IS NOT NULL AND status='queued'",(uid,))
                if d['role']!=t['role'] or d['name'].strip()!=t['name']:pn.account(db,uid)
            elif op=='signout':
                impersonation.revoke(db,uid,'signout')
                db.execute('DELETE FROM sessions WHERE uid=%s',(uid,))
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
                db.execute('DELETE FROM grants WHERE uid=%s',(uid,))
            elif op=='disable':
                user_access.revoke_all(db,uid)
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
                db.execute('DELETE FROM grants WHERE uid=%s',(uid,))
                db.execute('DELETE FROM phone_subs WHERE uid=%s',(uid,))
                sync.unlink(db,uid,disconnect_ai=True)
                db.execute('UPDATE users SET active=0,invite=NULL,expires=NULL WHERE id=%s',(uid,))
                db.execute('DELETE FROM sessions WHERE uid=%s',(uid,))
            elif op=='enable':
                db.execute('UPDATE users SET active=1 WHERE id=%s',(uid,))
                if not t['active']:pn.account(db,uid)
            elif op=='revoke':
                db.execute('UPDATE users SET invite=NULL,expires=NULL WHERE id=%s',(uid,))
            else:check(op=='invite' and t['active'],400)
        out={}
        if op in ('invite','create'):
            if path=='/accept':db.execute('DELETE FROM sessions WHERE uid=%s',(u['id'],))
            key=secrets.token_urlsafe(32)
            db.execute('UPDATE users SET invite=%s,expires=%s WHERE id=%s',(sha(key),now+86400,uid))
            out={'key':key}
        user_access.audit(db,u['id'],'user.'+op,'user',uid,changes={'role':{'before':t['role'] if op!='create' else None,'after':d.get('role')}})
        db.commit()
        self.send(out)
if not os.getenv('SIMBA_DB'):threading.Thread(target=disk_metrics.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB') and os.getenv('SIMBA_RPT_DELIVERY')=='1':threading.Thread(target=rpt_delivery.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=ntf_engine.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=local_llm.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=sync.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=phone.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=task_runtime.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=store.relay,args=(connect,),daemon=True).start()
# Explicit deployment flag; leave worker disabled until integrated acceptance tests.
if not os.getenv('SIMBA_DB') and os.getenv('SIMBA_AUTOMATION_WORKER')=='1':threading.Thread(target=automation_engine.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB') and os.getenv('SIMBA_AUTOMATION_WORKER')=='1' and os.getenv('SIMBA_AUT_WEBHOOK_IO')=='1':threading.Thread(target=automation_webhooks.worker,args=(connect,),daemon=True).start()
class SimbaHTTPServer(ThreadingHTTPServer):
    # Bounded pending accept queue for short LAN bursts; ACL/handlers unchanged.
    request_queue_size=32
SimbaHTTPServer(('127.0.0.1',PORT),App).serve_forever()
