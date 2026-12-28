import bridge
import flow
import threading,phone
import connector
import sync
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
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def derive(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),s,600000)
class Bad(Exception):pass
def check(ok,status=400):
    if not ok: raise Bad(status)
def validstr(x,n):return isinstance(x,str) and 0<len(x.strip())<=n
def checkstate(obj,old,role,db):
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
    def send(self,data=None,status=200,kind='application/json',cookie=None):
        raw=data if isinstance(data,bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store' if not self.path.startswith('/assets/') else 'private,max-age=86400')
        callback=getattr(self,'oauth_callback','')
        allowed=' '+callback if callback and connector.redirect_ok(callback) else ''
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"+allowed+"; object-src 'none'")
        self.send_header('Content-Length',str(len(raw)))
        if cookie is not None:self.send_header('Set-Cookie','simba='+cookie+'; Path=/; HttpOnly; SameSite=Strict; Max-Age='+('28800' if cookie else '0')+('; Secure' if self.external else ''))
        self.end_headers()
        self.wfile.write(raw)
    def log_request(self,code='-',size='-'):
        if urlsplit(self.path).path=='/mcp':
            print('MCP rpc=%s mode=%s http=%s result=%s'%(getattr(self,'rpc_method','invalid'),getattr(self,'rpc_mode','unknown'),code,getattr(self,'rpc_result','-')),flush=True)
        else:super().log_request(code,size)
    def handle_api(self):
        try:
            self.external=self.headers.get('X-Simba-External')=='yes'
            host=self.headers.get('Host')
            check(host in ('127.0.0.1:'+str(PORT),'localhost:'+str(PORT)),403)
            path=urlsplit(self.path).path
            if path in ('/register','/authorize','/token','/mcp') or path.startswith('/.well-known/'):
                with connect() as db:return connector.handle(self,db,check,derive,checkstate)
            data={}
            if self.command!='GET':
                check(self.headers.get('Origin')==('https://simba.example.invalid' if self.external else 'http://'+host),403)
                n=int(self.headers.get('Content-Length','0'))
                check(0<=n<=(4000000 if self.path=='/state' else 8192),413)
                data=json.loads(self.rfile.read(n) or b'{}')
                check(isinstance(data,dict))
            with connect() as db:
                if self.command!='GET': db.execute('SELECT pg_advisory_xact_lock(735126)')
                self.route(db,data)
        except Bad as e:self.send(None,e.args[0])
        except psycopg.IntegrityError:self.send(None,409)
        except (ValueError,TypeError,KeyError,OverflowError,RecursionError):self.send(None,400)
    do_GET=do_POST=do_PUT=handle_api
    def route(self,db,d):
        now=int(time.time())
        path=urlsplit(self.path).path
        if self.command=='GET' and (path in ('/','/app.js','/style.css','/manifest.webmanifest','/sw.js','/offline.html','/offline.js','/device.js','/modern.css') or re.fullmatch('/assets/[a-z0-9-]+[.](woff2|svg|png)',path)):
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
        if (self.command=='GET' and path=='/feed') or (self.command=='POST' and path in ('/seen','/retry','/pair','/unlink','/cancel','/read','/message','/ai-key','/bot','/reminder')):
            out=sync.handle(db,u,path,d,check)
            db.commit()
            return self.send(out)
        if self.command=='GET' and path=='/state':
            rev,body=db.execute('SELECT rev,value::text AS body FROM workspace CROSS JOIN normalized_workspace WHERE id=1').fetchone().values()
            projects=sync.project_list(db,u)
            obj=sync.visible(json.loads(body),projects)
            if role=='guest':
                obj=dict(tasks=[dict(t,sheet='',doc='',project='') for t in obj['tasks'] if t.get('uid')==u['id']],docs=[],sheets=[])
            people=[public(x,manage) for x in db.execute('SELECT * FROM users ORDER BY id') if manage or (x['active'] and role!='guest') or x['id']==u['id']]
            me={k:u[k] for k in ('id','username','name','role','theme','accent','size','font')}
            return self.send(dict(me=me,people=people,rev=rev,value=obj,projects=[] if role=='guest' else projects))
        if self.command=='PUT' and path=='/state':
            check(role in ('owner','admin','manager','member'),403)
            rev,old=db.execute('SELECT rev,body FROM workspace WHERE id=1 FOR UPDATE').fetchone().values()
            check(rev==int(self.headers['If-Match']),409)
            check(sync.merge_visible(db,u,json.loads(old),d),403)
            checkstate(d,json.loads(old),role,db)
            sync.changed(db,json.loads(old),d,u['id'])
            db.execute('UPDATE workspace SET rev=rev+1,body=%s WHERE id=1',(json.dumps(d,ensure_ascii=False),))
            db.commit()
            return self.send(dict(rev=rev+1))
        check(self.command=='POST',404)
        if path=='/rules':
            check(role in ('owner','admin','manager'),403)
            project=db.execute('SELECT created_by,restricted FROM projects WHERE id=%s FOR UPDATE',(int(d['pid']),)).fetchone()
            check(project and (manage or project['created_by']==u['id']),403)
            db.execute('UPDATE projects SET notify_done=%s,promote=%s WHERE id=%s',(d['notify']=='yes',d['promote']=='yes',int(d['pid'])))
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
                sync.unlink(db,uid)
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
if not os.getenv('SIMBA_DB'):threading.Thread(target=flow.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=bridge.worker,args=(connect,),daemon=True).start()
if not os.getenv('SIMBA_DB'):threading.Thread(target=phone.worker,args=(connect,),daemon=True).start()
ThreadingHTTPServer(('127.0.0.1',PORT),App).serve_forever()
