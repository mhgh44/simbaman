import bridge
import profile_avatar
import flow
import threading,phone
import connector
import sync
import web_voice
import native_docs
import quick_assist
import team_ai
import workbook
import project_hub
import os,json,time,psycopg,secrets,hashlib,re,mimetypes,datetime
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit
DB=os.getenv('SIMBA_DB','simba')
PORT=int(os.getenv('SIMBA_PORT','8765'))
def connect():
    return psycopg.connect(dbname=DB,connect_timeout=6,row_factory=psycopg.rows.dict_row)
with connect() as db:
    assert db.execute("SELECT id FROM users WHERE role='owner'").fetchone()
    web_voice.ensure(db)
    native_docs.ensure(db)
    team_ai.ensure(db)
    workbook.ensure(db)
    project_hub.ensure(db)
    workbook.optimize_projection(db)
    workbook.optimize_cell_patch(db)
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def derive(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),s,600000)
class Bad(Exception):pass
def check(ok,status=400):
    if not ok: raise Bad(status)
def validstr(x,n):return isinstance(x,str) and 0<len(x.strip())<=n
def with_keys(obj):
    for sheet in obj['sheets']:
        for k,axis in [('rowIds','rows'),('colIds','cols')]:
            if k not in sheet:sheet[k]=[axis[0]+str(i) for i in range(len(sheet[axis]))]
    return obj

def checkstate(obj,old,role,db):
    previous={v['id']:v for v in old['sheets']}
    check(isinstance(obj,dict) and set(obj)=={'tasks','docs','sheets'})
    ids={}
    for kind,items in obj.items():
        check(isinstance(items,list))
        ids[kind]=set()
        for x in items:
            check(isinstance(x,dict) and re.fullmatch('[a-zA-Z0-9_-]{1,64}',x['id']) and validstr(x['title'],300))
            ids[kind].add(x['id'])
            if kind=='sheets':
                check(isinstance(x['cols'],list) and x['cols'] and all(validstr(c,120) for c in x['cols']))
                check(isinstance(x['rows'],list) and all(isinstance(r,list) and len(r)==len(x['cols']) and all(isinstance(v,str) for v in r) for r in x['rows']))
                for key,axis in [('rowIds','rows'),('colIds','cols')]:
                    prior_sheet=previous.get(x['id'],{})
                    if key not in x:
                        check(key not in prior_sheet,409)
                        continue
                    keys=x[key]
                    check(isinstance(keys,list) and len(keys)==len(x[axis]) and all(isinstance(z,str) and re.fullmatch('[a-zA-Z0-9_-]{1,64}',z) for z in keys) and len(set(keys))==len(keys))
                    if role=='member' and prior_sheet:
                        prior_keys=prior_sheet.get(key,[axis[0]+str(i) for i in range(len(prior_sheet[axis]))])
                        check(set(prior_keys)<=set(keys),403)
                types=x.get('formats',[])
                check(isinstance(types,list) and len(types)<=len(x['cols']) and all(t in ('number','text','url') for t in types))
                for r in x['rows']:
                    for t,v in zip(types,r):
                        if v and t=='number':check(re.fullmatch(r'[+-]?\d+(?:[.]\d+)?',v))
                        if v and t=='url':check(re.fullmatch(r'https?://[^\s]+',v))
            else:check(isinstance(x['body'],str))
        check(len(ids[kind])==len(items))
        if role=='member':
            for x in old[kind]:
                check(x['id'] in ids[kind],403)
                if kind=='sheets':
                    new=next(y for y in items if y['id']==x['id'])
                    check(len(new['rows'])>=len(x['rows']) and len(new['cols'])>=len(x['cols']),403)
    prior={x['id']:x.get('uid') for x in old['tasks']}
    for x in obj['tasks']:
        check(isinstance(x.get('steps',''),str) and len(x.get('steps',''))<=5000)
        check(isinstance(x.get('tags',''),str) and len(x.get('tags',''))<=200)
        check(x.get('project','')=='' or db.execute('SELECT id FROM projects WHERE id::text=%s',(str(x['project']),)).fetchone())
        check(x['state'] in (0,1,2) and x['level'] in (0,1,2) and isinstance(x['owner'],str))
        check(x['doc'] in ids['docs']|{''} and x['sheet'] in ids['sheets']|{''})
        if x['due']:check(datetime.date.fromisoformat(x['due']).isoformat()==x['due'])
        uid=x.get('uid')
        if uid is not None:
            check(type(uid)==int and (uid==prior.get(x['id']) or db.execute('SELECT id FROM users WHERE id=%s AND active=1',(uid,)).fetchone()))
def public(u,full):
    out={k:u[k] for k in ('id','name','role','active')}
    if full:out.update(username=u['username'],pending=u['digest'] is None,expires=u['expires'],last=u['last_login'])
    return out
class App(BaseHTTPRequestHandler):
    def send(self,data=None,status=200,kind='application/json',cookie=None,extra_headers=None):
        raw=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store' if not self.path.startswith('/assets/') else 'private,max-age=86400')
        callback=getattr(self,'oauth_callback','')
        allowed=' '+callback if callback and connector.redirect_ok(callback) else ''
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"+allowed+"; object-src 'none'")
        self.send_header('Content-Length',str(len(raw)))
        if extra_headers:
            for k,v in extra_headers.items():self.send_header(k,v)
        if cookie is not None:self.send_header('Set-Cookie','simba='+cookie+'; Path=/; HttpOnly; SameSite=Strict; Max-Age='+('28800' if cookie else '0')+('; Secure' if self.external else ''))
        self.end_headers()
        self.wfile.write(raw)
    def log_request(self,code='-',size='-'):
        if urlsplit(self.path).path=='/mcp':
            print('MCP rpc=%s mode=%s http=%s result=%s target=%s'%(getattr(self,'rpc_method','invalid'),getattr(self,'rpc_mode','unknown'),code,getattr(self,'rpc_result','-'),getattr(self,'rpc_target','unknown')),flush=True)
        else:super().log_request(code,size)
    def handle_api(self):
        try:
            self.external=self.headers.get('X-Simba-External') in ('yes','simba-ir')
            host=self.headers.get('Host')
            check(host in ('127.0.0.1:'+str(PORT),'localhost:'+str(PORT)),403)
            path=urlsplit(self.path).path
            if path in ('/register','/authorize','/token','/mcp') or path.startswith('/.well-known/'):
                with connect() as db:return connector.handle(self,db,check,derive,checkstate)
            data={}
            if self.command!='GET':
                check(self.headers.get('Origin')==('https://simba.example.invalid' if self.external else 'http://'+host),403)
                if path in ('/web-voice','/quick-transcribe','/native-doc','/editor-state','/state','/workbook-action'):
                    check(self.command==('PUT' if path=='/state' else 'POST'),404)
                    jar=SimpleCookie(self.headers.get('Cookie',''))
                    token=sha(jar['simba'].value if 'simba' in jar else '')
                    with connect() as db:
                        check(db.execute('SELECT 1 FROM sessions s JOIN users u ON u.id=s.uid WHERE s.token=%s AND s.expires>%s AND u.active=1',(token,int(time.time()))).fetchone(),401)
                    if path=='/editor-state':return self.send(None,409)
                n=int(self.headers.get('Content-Length','0'))
                check(0<=n<=(50 * 1024 * 1024 if path in ('/editor-state','/native-doc') else 24*1024*1024 if path=='/workbook-action' else int(os.getenv('SIMBA_WRITE_LIMIT','8388608')) if path == '/state' else 710000 if path == '/avatar' else 28000000 if path in ('/web-voice','/quick-transcribe') else 8192),413)
                data=json.loads(self.rfile.read(n) or b'{}')
                check(isinstance(data,dict))
            with connect() as db:
                if self.command!='GET' and path not in ('/web-voice','/quick-transcribe','/doc-find'): db.execute('SELECT pg_advisory_xact_lock(735126)')
                self.route(db,data)
        except Bad as e:self.send(None,e.args[0])
        except psycopg.IntegrityError:self.send(None,409)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):self.send(None,400)
    do_GET=do_POST=do_PUT=handle_api
    def route(self,db,d):
        now=int(time.time())
        path=urlsplit(self.path).path
        if self.command=='GET' and (path in ('/','/app.js','/workbook.js','/workbook.css','/disk.css','/style.css','/manifest.webmanifest','/sw.js','/offline.html','/offline.js','/device.js','/modern.css','/avatar-crop.js','/avatar-crop.css','/assets/cropper-1-7-1.min.js','/assets/cropper-1-7-1.min.css','/assets/chart-4-4-9.umd.js','/project-charts.js','/project-dashboard.css','/assets/sortable-1-15-6.min.js','/kanban.js','/kanban.css','/assets/fuse-7-1-0.min.js','/persian-search.js','/today-ui.css','/web-voice.js','/web-voice.css','/quick-task.css','/decor3d.js','/decor3d.css','/assets/three.module.js','/assets/three.core.js','/assets/rounded-box-geometry.js','/native-docs.js','/native-docs.css','/assets/editor-checklist-1.6.0.js','/assets/editor-code-2.9.4.js','/assets/editor-delimiter-1.4.2.js','/assets/editor-editorjs-2.31.7.js','/assets/editor-header-2.8.9.js','/assets/editor-list-2.0.9.js','/assets/editor-quote-2.7.6.js','/assets/editor-table-2.4.6.js') or re.fullmatch('/assets/[a-z0-9-]+[.](woff2|svg|png)',path)):
            f=Path(path[1:] or 'index.html')
            check(f.is_file(),404)
            return self.send(f.read_bytes(),200,mimetypes.guess_type(f.name)[0] or 'application/octet-stream')
        jar=SimpleCookie(self.headers.get('Cookie',''))
        token=sha(jar['simba'].value if 'simba' in jar else '')
        if self.command=='POST' and path=='/logout':
            db.execute('DELETE FROM sessions WHERE token=%s',(token,))
            return self.send({},cookie='')
        if self.command=='POST' and path in ('/login','/accept'):
            p=d['password']
            check(isinstance(p,str) and 12<=len(p)<=128)
            if path=='/accept':
                u=db.execute('SELECT * FROM users WHERE invite=%s AND expires>%s AND active=1',(sha(d['key']),now)).fetchone()
                check(u,410)
                salt=secrets.token_bytes(16)
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(u['id'],))
                db.execute('DELETE FROM grants WHERE uid=%s',(u['id'],))
                db.execute('UPDATE users SET salt=%s,digest=%s,invite=NULL,expires=NULL WHERE id=%s',(salt,derive(p,salt),u['id']))
            else:
                u=db.execute('SELECT * FROM users WHERE username=%s AND active=1 AND digest IS NOT NULL',(d['username'].lower().strip(),)).fetchone()
                digest=derive(p,u['salt'] if u else bytes(16))
                check(u and secrets.compare_digest(u['digest'],digest),401)
            if path=='/accept':db.execute('DELETE FROM sessions WHERE uid=%s',(u['id'],))
            key=secrets.token_urlsafe(32)
            db.execute('DELETE FROM sessions WHERE expires<=%s',(now,))
            db.execute('INSERT INTO sessions VALUES(%s,%s,%s)',(sha(key),u['id'],now+28800))
            db.execute('UPDATE users SET last_login=%s WHERE id=%s',(now,u['id']))
            db.commit()
            return self.send({'username':u['username']},cookie=key)
        u=db.execute('SELECT users.* FROM users JOIN sessions ON uid=id WHERE token=%s AND sessions.expires>%s AND active=1',(token,now)).fetchone()
        check(u,401)
        role=u['role']
        if path in ('/workbook','/workbook-action','/workbook-record','/workbook-export','/workbook-file'):
            return workbook.handle(self,db,u,path,d)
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
        if path=='/assistant-memory':
            if self.command=='GET':return self.send(bridge.context_settings(db,u['id']))
            check(self.command=='POST' and set(d)=={'depth','seconds','reset'})
            depth,seconds=d['depth'],d['seconds']
            check(type(depth)==type(seconds)==int and type(d['reset'])==bool and 0<=depth<=16 and 0<=seconds<=86400)
            cutoff=int(time.time()) if d['reset'] or depth==0 else 0
            db.execute('''INSERT INTO simba_context_settings(uid,depth,seconds,since_ts) VALUES(%s,%s,%s,%s)
                ON CONFLICT(uid) DO UPDATE SET depth=excluded.depth,seconds=excluded.seconds,
                since_ts=greatest(simba_context_settings.since_ts,excluded.since_ts)''',(u['id'],depth,seconds,cutoff))
            db.commit()
            return self.send(dict(ok=True))
        if path=='/connection-status':
            check(self.command=='GET',405)
            rows=db.execute("SELECT left(h.id,4) AS event,h.client LIKE 'ir.%%' AS current_domain,h.expires FROM simba_hooks h WHERE h.uid=%s AND "+bridge.ACTIVE+' AND '+bridge.PRIMARY_ROUTE,(u['id'],)).fetchall()
            connected=db.execute("SELECT EXISTS(SELECT 1 FROM grants WHERE uid=%s AND left(client,3)='ir.' AND kind IN ('access','refresh_token') AND expires>extract(epoch from now())) AS ok",(u['id'],)).fetchone()['ok']
            recent=db.execute('''SELECT DISTINCT ON (left(h.id,4)) left(h.id,4) AS event,
                CASE WHEN left(h.client,3)='ir.' THEN 'simba.example.invalid' WHEN left(h.client,6)='simba.' THEN 'example.invalid' ELSE 'IP' END AS domain,
                d.created,d.state FROM simba_hooks h JOIN simba_dispatch d ON d.hook=h.id
                WHERE h.uid=%s AND d.created>extract(epoch FROM now())-86400
                ORDER BY left(h.id,4),d.created DESC,d.id DESC''',(u['id'],)).fetchall()
            return self.send(dict(connected=connected,recent=recent,subscriptions=[dict(event=x['event'],current=x['current_domain'],expires=int(x['expires'])) for x in rows]))
        if path=='/disk-summary':
            check(role in ('owner','admin') and self.command=='GET',403)
            import disk_metrics
            return self.send(disk_metrics.read(db))
        if path=='/remove-member':
            check(role in ('owner','admin','manager') and self.command=='POST',403)
            pid=int(d['project']);member=int(d['uid'])
            p=db.execute('SELECT * FROM projects WHERE id=%s AND restricted FOR UPDATE',(pid,)).fetchone()
            check(p and (role in ('owner','admin') or p['created_by']==u['id']) and p['created_by']!=member,403)
            check(not db.execute("SELECT id FROM task_index WHERE project=%s AND assignee=%s LIMIT 1",(pid,member)).fetchone(),409)
            check(db.execute('DELETE FROM project_members WHERE project=%s AND uid=%s',(pid,member)).rowcount,404)
            db.execute("INSERT INTO simba_project_audit(project,actor,member,event,ts) VALUES(%s,%s,%s,'removed',%s)",(pid,u['id'],member,int(time.time())))
            db.execute('UPDATE workspace SET rev=rev+1 WHERE id=1')
            db.commit()
            return self.send(dict(ok=True))
        if path=='/quick-assist':
            check(self.command=='POST',404)
            out,status=quick_assist.submit(db,u,d)
            db.commit()
            return self.send(out,status)
        if path=='/quick-assist-result':
            check(self.command=='GET',404)
            from urllib.parse import parse_qs
            eid=parse_qs(urlsplit(self.path).query).get('id',[''])[0]
            result=quick_assist.get(db,u,eid)
            check(result,404)
            return self.send(result)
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
        if path in ('/editor.html','/editor-state','/native-doc','/document-history'):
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
            if path=='/native-doc':
                if self.command=='GET':return self.send(native_docs.get(db,doc))
                check(self.command=='POST' and role in ('member','manager','owner','admin'),403)
                native_docs.archive(db,doc,u['id'])
                out=native_docs.save(db,doc,d,check)
                db.execute("INSERT INTO document_search VALUES(%s,'native',%s,%s) ON CONFLICT(doc) DO UPDATE SET source=excluded.source,rev=excluded.rev,content=excluded.content",(doc_id,out['rev'],d['plain']))
                db.commit();return self.send(out)
            if path=='/editor.html':
                check(self.command=='GET' and role in ('member','manager','owner','admin'),403)
                return self.send(b'',303,'text/plain',extra_headers={'Location':'/#document='+doc_id})
            # The legacy blocks remain available to native migration, but no old tab
            # can overwrite the canonical document after the one-editor switch.
            check(self.command=='GET',409)
            current=db.execute('SELECT rev,blocks FROM editor_documents WHERE doc=%s',(doc_id,)).fetchone()
            rev=current['rev'] if current else 0
            return self.send(dict(appearance={k:u[k] for k in ('font','size','accent','theme')},rev=rev,blocks=current['blocks'] if current else None,title=doc['title'],body=doc['body'],readOnly=True))

        if (path=='/push-key' and self.command=='GET') or (self.command=='POST' and path in ('/push-enable','/push-disable','/offline-create')):
            out=phone.handle(db,u,path,d,check)
            db.commit()
            return self.send(out)
        if path=='/disconnect' and self.command=='POST':
            db.execute('DELETE FROM simba_hooks WHERE uid=%s',(u['id'],))
            db.execute('DELETE FROM grants WHERE uid=%s',(u['id'],))
            db.commit()
            return self.send({})
        manage=role in ('owner','admin')
        if self.command=='GET' and path=='/chat-history':
            from urllib.parse import parse_qs
            before=parse_qs(urlsplit(self.path).query).get('before',[''])[0]
            check(re.fullmatch('[0-9]{1,18}',before) and int(before)>0,400)
            return self.send(sync.chat_page(db,u['id'],int(before)))
        if (self.command=='GET' and path=='/feed') or (self.command=='POST' and path in ('/seen','/retry','/pair','/unlink','/cancel','/read','/message','/ai-key','/bot','/reminder')):
            out=sync.handle(db,u,path,d,check)
            db.commit()
            return self.send(out)
        if self.command=='GET' and path=='/state':
            compact_mode=urlsplit(self.path).query=='compact=1'
            if compact_mode:rev=db.execute('SELECT rev FROM workspace WHERE id=1').fetchone()['rev']
            else:rev,body=db.execute('SELECT rev,value::text AS body FROM workspace CROSS JOIN normalized_workspace WHERE id=1').fetchone().values()
            projects=sync.project_list(db,u)
            for project in projects:
                if project['restricted'] and (manage or project['created_by']==u['id']):
                    project['members']=[row['uid'] for row in db.execute('SELECT uid FROM project_members WHERE project=%s',(project['id'],))]
            obj=workbook.compact_workspace(db,u,projects) if compact_mode else workbook.filter_visible_records(db,u,with_keys(sync.visible(json.loads(body),projects)))
            if role=='guest':
                obj=dict(tasks=[dict(t,sheet='',doc='',project='') for t in obj['tasks'] if t.get('uid')==u['id']],docs=[],sheets=[])
            people=[public(x,manage) for x in db.execute('SELECT * FROM users ORDER BY id') if manage or (x['active'] and role!='guest') or x['id']==u['id']]
            me={k:u[k] for k in ('id','username','name','role','theme','accent','size','font')}
            profile_avatar.add_versions(db,me,people)
            return self.send(dict(me=me,people=people,rev=rev,value=obj,projects=[] if role=='guest' else projects))
        if self.command=='PUT' and path=='/state':
            check(role in ('owner','admin','manager','member'),403)
            rev,old=db.execute('SELECT rev,body FROM workspace WHERE id=1 FOR UPDATE').fetchone().values()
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
            workbook.guard_legacy(db,u,json.loads(old),d)
            checkstate(d,json.loads(old),role,db)
            sync.changed(db,json.loads(old),d,u['id'])
            workbook.legacy_record_meta(db,u,json.loads(old),d)
            db.execute('UPDATE workspace SET rev=rev+1,body=%s WHERE id=1',(json.dumps(d,ensure_ascii=False),))
            db.commit()
            return self.send(dict(rev=rev+1))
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
            db.commit()
            return self.send(row)
        if path=='/prefs':
            check(d['theme'] in ('light','dark','system') and d['font'] in ('vazir','estedad','noto','system','pinar','sahel','shabnam') and d['accent'] in ('iris','sea','rose','blue','teal','amber') and type(d['size'])==int and 13<=d['size']<=21)
            db.execute('UPDATE users SET theme=%s,font=%s,size=%s,accent=%s WHERE id=%s',(d['theme'],d['font'],d['size'],d['accent'],u['id']))
            db.commit()
            return self.send({})
        if path=='/profile':
            check(validstr(d['name'],60))
            db.execute('UPDATE users SET name=%s WHERE id=%s',(d['name'].strip(),u['id']))
            if d.get('password'):
                check(12<=len(d['password'])<=128 and secrets.compare_digest(derive(d['old'],u['salt']),u['digest']),403)
                salt=secrets.token_bytes(16)
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(u['id'],))
                db.execute('DELETE FROM grants WHERE uid=%s',(u['id'],))
                db.execute('UPDATE users SET salt=%s,digest=%s,invite=NULL,expires=NULL WHERE id=%s',(salt,derive(d['password'],salt),u['id']))
                db.execute('DELETE FROM sessions WHERE uid=%s AND token!=%s',(u['id'],token))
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
            uid=db.execute('INSERT INTO users(username,name,role) VALUES(%s,%s,%s) RETURNING id',(username,name,d['role'])).fetchone()['id']
        else:
            uid=d['id']
            t=db.execute('SELECT * FROM users WHERE id=%s',(uid,)).fetchone()
            check(t and t['role'] in roles,403)
            if op=='edit':
                check(d['role'] in roles and validstr(d['name'],60),403)
                if d['role']!=t['role'] and d['role'] not in ('admin','owner'):
                    check(not db.execute("SELECT t.id FROM task_index t JOIN projects p ON p.id=t.project WHERE t.assignee=%s AND p.restricted AND (%s='guest' OR NOT EXISTS(SELECT FROM project_members WHERE uid=%s AND project=p.id))",(uid,d['role'],uid)).fetchone(),409)
                    if d['role']=='guest':db.execute('DELETE FROM project_members WHERE uid=%s',(uid,))
                db.execute('UPDATE users SET role=%s,name=%s WHERE id=%s',(d['role'],d['name'].strip(),uid))
                if d['role']!=t['role']:
                    db.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
                    db.execute('DELETE FROM grants WHERE uid=%s',(uid,))
                    db.execute('DELETE FROM sessions WHERE uid=%s',(uid,))
                    db.execute("UPDATE events SET status='local' WHERE uid=%s AND task IS NOT NULL AND status='queued'",(uid,))
            elif op=='signout':
                db.execute('DELETE FROM sessions WHERE uid=%s',(uid,))
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
                db.execute('DELETE FROM grants WHERE uid=%s',(uid,))
            elif op=='disable':
                db.execute('DELETE FROM simba_hooks WHERE uid=%s',(uid,))
                db.execute('DELETE FROM grants WHERE uid=%s',(uid,))
                db.execute('DELETE FROM phone_subs WHERE uid=%s',(uid,))
                sync.unlink(db,uid,disconnect_ai=True)
                db.execute('UPDATE users SET active=0,invite=NULL,expires=NULL WHERE id=%s',(uid,))
                db.execute('DELETE FROM sessions WHERE uid=%s',(uid,))
            elif op=='enable':
                db.execute('UPDATE users SET active=1 WHERE id=%s',(uid,))
            elif op=='revoke':
                db.execute('UPDATE users SET invite=NULL,expires=NULL WHERE id=%s',(uid,))
            else:check(op=='invite' and t['active'],400)
        out={}
        if op in ('invite','create'):
            if path=='/accept':db.execute('DELETE FROM sessions WHERE uid=%s',(u['id'],))
            key=secrets.token_urlsafe(32)
            db.execute('UPDATE users SET invite=%s,expires=%s WHERE id=%s',(sha(key),now+86400,uid))
            out={'key':key}
        db.commit()
        self.send(out)
if not os.getenv('SIMBA_DB'):threading.Thread(target=sync.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=team_ai.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=bridge.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=phone.worker,args=(connect,),daemon=True).start()
ThreadingHTTPServer(('127.0.0.1',PORT),App).serve_forever()
