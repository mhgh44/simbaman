import user_enforce as ue
"""Additive document hierarchy and scoped Editor.js template library."""
import html,json,re,time,uuid
from html.parser import HTMLParser
from psycopg.types.json import Jsonb
import native_docs

WRITE_ROLES={'owner','admin','manager','member'}
DELETE_ROLES={'owner','admin','manager'}
MAX_DEPTH=50
FORMAT='editorjs'
VERSION=1
class DocTreeError(ValueError):
    def __init__(self,status,message):
        super().__init__(message);self.status=status;self.message=message

def require(ok,status=400,message='درخواست نامعتبر است.'):
    if not ok:raise DocTreeError(status,message)
def _id(v):
    require(isinstance(v,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',v),400,'شناسه معتبر لازم است.')
    return v
def _text(v,n=300,required=True,trim=True):
    require(isinstance(v,str) and len(v)<=n and '\x00' not in v and not any(0xD800<=ord(x)<=0xDFFF for x in v),400,'متن نامعتبر است.')
    if trim:v=v.strip()
    require(not required or bool(v),400,'عنوان را وارد کنید.')
    return v
def _project(v):
    v='' if v is None else str(v)
    require(v=='' or re.fullmatch(r'[1-9]\d{0,17}',v),400,'شناسهٔ پروژه نامعتبر است.')
    return v
def _actor(u):
    require(isinstance(u,dict) and type(u.get('id')) is int and u.get('role')!='guest',403,'دسترسی ندارید.')
    return u['id']
def _projects(c,u):
    uid=_actor(u)
    return {str(x['id']):x for x in c.execute("""SELECT id,title,created_by,restricted
       FROM projects p WHERE NOT restricted OR %s IN ('owner','admin')
       OR EXISTS(SELECT 1 FROM project_members WHERE project=p.id AND uid=%s)""",(u['role'],uid))}
def _allowed(c,u):return set(_projects(c,u))|{''}

def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_doc_tree(
        id TEXT PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('document','folder')),
        project TEXT NOT NULL DEFAULT '', title TEXT NOT NULL DEFAULT '',
        parent TEXT, position INTEGER NOT NULL DEFAULT 0 CHECK(position>=0),
        status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','archived','trash')),
        previous_status TEXT NOT NULL DEFAULT 'active' CHECK(previous_status IN ('active','archived')),
        category TEXT NOT NULL DEFAULT '', changed_by BIGINT NOT NULL, changed_at BIGINT NOT NULL,
        created_by BIGINT, created_at BIGINT,
        CHECK(parent IS NULL OR parent<>id))""")
    c.execute('ALTER TABLE simba_doc_tree ADD COLUMN IF NOT EXISTS created_by BIGINT')
    c.execute('ALTER TABLE simba_doc_tree ADD COLUMN IF NOT EXISTS created_at BIGINT')
    c.execute("CREATE INDEX IF NOT EXISTS simba_doc_tree_project_parent ON simba_doc_tree(project,parent,position)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_doc_personal(
        uid BIGINT NOT NULL, node TEXT NOT NULL, favorite BOOLEAN NOT NULL DEFAULT FALSE,
        last_opened BIGINT, PRIMARY KEY(uid,node))""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_doc_recent ON simba_doc_personal(uid,last_opened DESC)")
    c.execute("""CREATE TABLE IF NOT EXISTS simba_doc_appearance(
        node TEXT PRIMARY KEY, cover TEXT NOT NULL DEFAULT '' CHECK(cover IN ('','lake','mist','dusk')),
        glyph TEXT NOT NULL DEFAULT 'doc' CHECK(glyph IN ('doc','book','bulb','rocket','flag','pencil')),
        changed_by BIGINT NOT NULL, changed_at BIGINT NOT NULL)""")

    c.execute("""CREATE TABLE IF NOT EXISTS simba_doc_templates(
        id TEXT PRIMARY KEY, owner BIGINT NOT NULL, project TEXT NOT NULL DEFAULT '',
        scope TEXT NOT NULL DEFAULT 'private' CHECK(scope IN ('private','project')),
        title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
        format TEXT NOT NULL CHECK(format='editorjs'), version INTEGER NOT NULL CHECK(version=1),
        blocks JSONB NOT NULL, created_at BIGINT NOT NULL, updated_at BIGINT NOT NULL,
        deleted BOOLEAN NOT NULL DEFAULT FALSE,CHECK(scope='private' OR project<>''))""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_doc_template_scope ON simba_doc_templates(owner,project,scope) WHERE NOT deleted")

def _load(c,allowed=None):
    """Flat nodes. Never reads document bodies; canonical project takes priority."""
    clause=" AND coalesce(payload->>'project','')=ANY(%s)" if allowed is not None else ''
    docs={r['id']:r for r in c.execute("SELECT id,title,position,coalesce(payload->>'project','') AS project FROM entities WHERE kind='docs'"+clause,[list(allowed)] if allowed is not None else [])}
    if allowed is not None:
        metadata={r['id']:r for r in c.execute("""SELECT * FROM simba_doc_tree
          WHERE (kind='document' AND id=ANY(%s)) OR (kind='folder' AND project=ANY(%s))""",(list(docs),list(allowed)))}
    else:metadata={r['id']:r for r in c.execute("SELECT * FROM simba_doc_tree")}
    nodes={}
    for id_,doc in docs.items():
        m=metadata.get(id_) or {}
        same=m.get('project',doc['project'])==doc['project']
        nodes[id_]=dict(id=id_,kind='document',title=doc['title'],project=doc['project'],
            parent=m.get('parent') if same else None,position=m.get('position',max(0,doc['position'])),
            own_status=m.get('status','active'),previous_status=m.get('previous_status','active'),
            category=m.get('category',''),changed_at=m.get('changed_at'),created_by=m.get('created_by'),created_at=m.get('created_at'))
    for id_,m in metadata.items():
        if m['kind']=='folder' and id_ not in nodes:
            nodes[id_]=dict(id=id_,kind='folder',title=m['title'],project=m['project'],
                parent=m['parent'],position=m['position'],own_status=m['status'],
                previous_status=m['previous_status'],category=m['category'],changed_at=m['changed_at'],created_by=m.get('created_by'),created_at=m.get('created_at'))
    # Old canonical project changes can invalidate a parent. Detach in view;
    # never disclose the title or ID of a hidden ancestor.
    for id_,n in nodes.items():
        p=nodes.get(n['parent'])
        if n['parent'] and (not p or p['project']!=n['project'] or p['id']==id_):n['parent']=None
    # Corrupted external links cannot loop indefinitely.
    for n in nodes.values():
        seen={n['id']};cur=n
        for depth in range(MAX_DEPTH):
            parent=nodes.get(cur['parent'])
            if not parent:break
            if parent['id'] in seen:cur['parent']=None;break
            seen.add(parent['id']);cur=parent
        else:cur['parent']=None
    for n in nodes.values():
        crumb=[];states=[n['own_status']];cur=n
        for _ in range(MAX_DEPTH+1):
            crumb.append(dict(id=cur['id'],title=cur['title'],kind=cur['kind']))
            parent=nodes.get(cur['parent'])
            if not parent:break
            states.append(parent['own_status']);cur=parent
        n['breadcrumb']=list(reversed(crumb))
        n['status']='trash' if 'trash' in states else 'archived' if 'archived' in states else 'active'
    return nodes
def active_ids(c,ids):
    nodes=_load(c)
    return {i for i in ids if i in nodes and nodes[i]['kind']=='document' and nodes[i]['status']=='active'}
def is_active(c,doc_id):return doc_id in active_ids(c,[doc_id])
def get(c,u,project=None):
    uid=_actor(u);projects=_projects(c,u);allowed=set(projects)|{''}
    if project is not None:
        project=_project(project);require(project in allowed,403,'به پروژه دسترسی ندارید.');allowed={project}
    nodes=_load(c,allowed)
    protected=ue.engaged(c,u)
    if protected:
        nodes={i:n for i,n in nodes.items() if ue.document(c,u,i,kind='folder' if n['kind']=='folder' else 'doc')}
        projects={i:p for i,p in projects.items() if ue.project(c,u,i)}
    personal={x['node']:x for x in c.execute("SELECT node,favorite,last_opened FROM simba_doc_personal WHERE uid=%s AND node=ANY(%s)",(uid,list(nodes)))}
    appearance={x['node']:x for x in c.execute("SELECT node,cover,glyph FROM simba_doc_appearance WHERE node=ANY(%s)",(list(nodes),))}
    result=[];categories={}
    for n in sorted(nodes.values(),key=lambda x:(x['project'],x['parent'] or '',x['position'],x['id'])):
        a=personal.get(n['id'],{})
        if n['kind']=='document':
            meta=appearance.get(n['id'],{});n.update(cover=meta.get('cover',''),glyph=meta.get('glyph','doc'))
        n['can_transfer']=n['kind']=='document' and n['status']=='active' and u['role'] in ('owner','admin') and ue.doc_content(c,u,n['id'],'edit')
        n.update(favorite=a.get('favorite',False),last_opened=a.get('last_opened'),
            editable=not protected and u['role'] in WRITE_ROLES and n['status']=='active',can_archive=not protected and u['role'] in DELETE_ROLES)
        result.append(n)
        if n['category'] and n['status']=='active':categories[n['category']]=categories.get(n['category'],0)+1
    return dict(nodes=result,categories=[dict(title=k,count=v) for k,v in sorted(categories.items())],
        templates=[] if protected else template_list(c,u,project),projects=[dict(id=k,title=v['title']) for k,v in projects.items()])
def _node(nodes,id_):
    id_=_id(id_);require(id_ in nodes,404,'سند یا پوشه پیدا نشد.');return nodes[id_]
def _parent(nodes,project,parent,moving=None):
    if parent in (None,''):return None
    p=_node(nodes,parent)
    require(p['project']==project,400,'والد باید در همان پروژه باشد.')
    require(p['status']=='active',409,'ابتدا والد را از بایگانی یا سطل بازیابی کنید.')
    cur=p;seen=set()
    for _ in range(MAX_DEPTH):
        require(cur['id']!=moving and cur['id'] not in seen,409,'انتقال حلقه ایجاد می‌کند.')
        seen.add(cur['id']);cur=nodes.get(cur['parent'])
        if not cur:return p['id']
    raise DocTreeError(400,'عمق درخت بیش از اندازه است.')
def _persist(c,n,uid):
    c.execute("""INSERT INTO simba_doc_tree(id,kind,project,title,parent,position,status,previous_status,category,changed_by,changed_at,created_by,created_at)
      VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
      ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,project=excluded.project,title=excluded.title,
      parent=excluded.parent,position=excluded.position,status=excluded.status,previous_status=excluded.previous_status,
      category=excluded.category,changed_by=excluded.changed_by,changed_at=excluded.changed_at""",
      (n['id'],n['kind'],n['project'],n['title'] if n['kind']=='folder' else '',n['parent'],n['position'],
       n['own_status'],n.get('previous_status','active'),n['category'],uid,int(time.time()),n.get('created_by'),n.get('created_at')))
def _siblings(nodes,project,parent,except_id=None):
    return sorted((n for n in nodes.values() if n['project']==project and n['parent']==parent and n['id']!=except_id),key=lambda n:(n['position'],n['id']))
def _place(c,n,nodes,parent,pos,uid):
    old=n['parent'];siblings=_siblings(nodes,n['project'],parent,n['id'])
    if pos is None:pos=len(siblings)
    require(type(pos) is int and 0<=pos<=len(siblings),400,'موقعیت نامعتبر است.')
    n['parent']=parent;siblings.insert(pos,n)
    for i,x in enumerate(siblings):
        if x is n or x['position']!=i:x['position']=i;_persist(c,x,uid)
    if old!=parent:
        for i,x in enumerate(_siblings(nodes,n['project'],old,n['id'])):
            if x['position']!=i:x['position']=i;_persist(c,x,uid)
from arc import store


# Strict template sanitizer. Attachments/private file references are never
# copied through templates; templates contain explicit Editor.js blocks only.
class _Inline(HTMLParser):
    allowed={'b','strong','i','em','u','s','strike','mark','code','br','a'}
    blocked={'script','style','iframe','object','embed','svg','math','template'}
    def __init__(self):
        super().__init__(convert_charrefs=True);self.out=[];self.plain=[];self.stack=[];self.blocked_depth=0
    def handle_starttag(self,tag,attrs):
        tag=tag.lower()
        if self.blocked_depth or tag in self.blocked:
            if tag in self.blocked:self.blocked_depth+=1
            return
        if tag in ('div','p','li') and self.out:self.out.append('<br>');self.plain.append('\n')
        if tag not in self.allowed:return
        if tag=='br':self.out.append('<br>');self.plain.append('\n');return
        attr=''
        if tag=='a':
            href=dict(attrs).get('href','') or ''
            if re.fullmatch(r'(?:https?://|mailto:)[^\s<>"\x00]{1,2048}',href,re.I):attr=' href="'+html.escape(href,quote=True)+'"'
        self.out.append('<'+tag+attr+'>');self.stack.append(tag)
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag.lower()!='br':self.handle_endtag(tag)
    def handle_endtag(self,tag):
        tag=tag.lower()
        if self.blocked_depth:
            if tag in self.blocked:self.blocked_depth-=1
            return
        if tag in self.stack:
            while self.stack:
                t=self.stack.pop();self.out.append('</'+t+'>')
                if t==tag:break
    def handle_data(self,data):
        if not self.blocked_depth:self.out.append(html.escape(data,quote=False));self.plain.append(data)
    def finish(self):
        for t in reversed(self.stack):self.out.append('</'+t+'>')
        return ''.join(self.out),''.join(self.plain)
def _inline(v):
    v=_text(v,30000,required=False,trim=False);p=_Inline()
    try:p.feed(v);p.close()
    except Exception:raise DocTreeError(400,'متن بلوک قالب نامعتبر است.')
    return p.finish()[0]
def _plain(v):
    p=_Inline();p.feed(v);p.close();return p.finish()[1]
def _block(t,data=None):return dict(id=uuid.uuid4().hex[:16],type=t,data=data or {})
def _clean_blocks(blocks):
    require(isinstance(blocks,list) and 0<len(blocks)<=300,400,'قالب باید ۱ تا ۳۰۰ بلوک داشته باشد.')
    try:require(len(json.dumps(blocks,ensure_ascii=False,allow_nan=False).encode('utf-8'))<=300000,413,'قالب بیش از اندازه است.')
    except DocTreeError:raise
    except (ValueError,TypeError,UnicodeError,RecursionError):raise DocTreeError(400,'قالب نامعتبر است.')
    out=[];count=0
    def list_items(items,depth=0):
        nonlocal count
        require(isinstance(items,list) and len(items)<=300 and depth<=8,400,'فهرست قالب نامعتبر است.')
        result=[]
        for x in items:
            count+=1;require(count<=1500,400,'تعداد موارد قالب بیش از اندازه است.')
            if isinstance(x,str):x=dict(content=x)
            require(isinstance(x,dict),400,'مورد فهرست نامعتبر است.')
            m=x.get('meta') or {};require(isinstance(m,dict),400,'تنظیمات مورد فهرست نامعتبر است.')
            result.append(dict(content=_inline(x.get('content','')),meta=dict(checked=bool(m.get('checked',False))),
              items=list_items(x.get('items') or [],depth+1) if x.get('items') else []))
        return result
    for b in blocks:
        require(isinstance(b,dict) and isinstance(b.get('data'),dict),400,'بلوک قالب نامعتبر است.')
        t=b.get('type');d=b['data'];safe={}
        if t in ('paragraph','header','quote'):
            safe['text']=_inline(d.get('text',''))
            if t=='header':
                lv=d.get('level',2);require(type(lv) is int and 1<=lv<=6,400,'سطح عنوان نامعتبر است.');safe['level']=lv
            if t=='quote':safe.update(caption=_inline(d.get('caption','')),alignment='center' if d.get('alignment')=='center' else 'left')
        elif t=='list':
            style=d.get('style','unordered');require(style in ('ordered','unordered','checklist'),400,'نوع فهرست نامعتبر است.')
            safe=dict(style=style,meta={},items=list_items(d.get('items') or []))
        elif t=='checklist':
            items=d.get('items') or [];require(isinstance(items,list) and len(items)<=300 and all(isinstance(x,dict) for x in items),400,'چک‌لیست نامعتبر است.')
            safe=dict(items=[dict(text=_inline(x.get('text','')),checked=bool(x.get('checked',False))) for x in items])
        elif t=='table':
            rows=d.get('content') or [];require(isinstance(rows,list) and len(rows)<=100 and all(isinstance(r,list) and len(r)<=30 for r in rows),400,'جدول قالب نامعتبر است.')
            safe=dict(withHeadings=bool(d.get('withHeadings')),content=[[_inline(v) for v in row] for row in rows])
        elif t=='code':safe=dict(code=_text(d.get('code',''),50000,required=False,trim=False))
        elif t=='delimiter':pass
        else:raise DocTreeError(400,'نوع بلوک برای قالب مجاز نیست؛ فایل و پیوست را در سند مقصد اضافه کنید.')
        out.append(_block(t,safe))
    require(native_docs.validate(out),400,'قالب با ویرایشگر سازگار نیست.')
    return out
def _canonical_plain(bs):
    def rows(items,indent=''):
        out=[]
        for x in items:
            out.append(indent+'- '+_plain(x['content'])+'\n')
            child=rows(x.get('items',[]),indent+'  ')
            if child:out.append(child+'\n')
        return ''.join(out).rstrip()
    out=[]
    for b in bs:
        t,d=b['type'],b['data']
        if t=='header':s='#'*d['level']+' '+_plain(d['text'])
        elif t=='list':s=rows(d['items'])
        elif t=='checklist':s='\n'.join('- ['+('x' if x['checked'] else ' ')+'] '+_plain(x['text']) for x in d['items'])
        elif t=='code':s=chr(96)*3+'\n'+d['code']+'\n'+chr(96)*3
        elif t=='quote':s='> '+_plain(d['text'])+('\n— '+_plain(d['caption']) if d['caption'] else '')
        elif t=='table':s='\n'.join('| '+' | '.join(_plain(v) for v in r)+' |' for r in d['content'])
        elif t=='delimiter':s='---'
        else:s=_plain(d.get('text',''))
        out.append(s)
    return '\n'.join(out)
def _h(text):return dict(type='header',data=dict(text=text,level=2))
def _p(text):return dict(type='paragraph',data=dict(text=text))
def _list(*items):return dict(type='list',data=dict(style='unordered',meta={},items=[dict(content=x,meta={},items=[]) for x in items]))
def _check(*items):return dict(type='checklist',data=dict(items=[dict(text=x,checked=False) for x in items]))
def _table(*rows):return dict(type='table',data=dict(withHeadings=True,content=[list(r) for r in rows]))
BUILTINS={
 'builtin-requirement':('نیازمندی محصول','تعریف هدف، رفتار، قیود و معیار پذیرش',[_h('هدف و مسئله'),_p('مسئله‌ای که باید حل شود و نتیجه مورد انتظار را بنویسید.'),_h('دامنه و کاربران'),_p('کاربران اصلی، دسترسی‌ها و موارد خارج از دامنه.'),_h('رفتار مورد انتظار'),_list('مسیر اصلی کاربر','حالت جایگزین','خطاها و محدودیت‌ها'),_h('معیار پذیرش'),_check('رفتار اصلی قابل آزمون باشد','مجوزها رعایت شود','پیام‌های خطا مشخص باشند')]),
 'builtin-meeting':('صورت‌جلسه','ثبت دستور جلسه، تصمیم‌ها و اقدامات',[_h('مشخصات جلسه'),_table(('تاریخ','حاضران','موضوع'),('','','')),_h('دستور جلسه'),_list('موضوع اول'),_h('تصمیم‌ها'),_p('تصمیم‌ها و علت انتخاب را ثبت کنید.'),_h('اقدامات بعدی'),_table(('اقدام','مسئول','مهلت'),('','',''))]),
 'builtin-progress':('گزارش وضعیت پروژه','خلاصه پیشرفت، موانع و برنامه بعدی',[_h('خلاصه دوره'),_p('بازه گزارش و نتیجه مهم.'),_h('کارهای انجام شده'),_list('خروجی قابل تأیید'),_h('کارهای در جریان'),_table(('کار','مسئول','موعد'),('','','')),_h('ریسک‌ها و موانع'),_list('مانع و اقدام اصلاحی'),_h('برنامه دوره بعد'),_check('اولویت اول','اولویت دوم')]),
 'builtin-test':('سناریوی آزمون','تعریف داده، مراحل و نتیجه مورد انتظار',[_h('عنوان و شناسه آزمون'),_p('شرایط اولیه و داده آزمایشی.'),_h('مراحل آزمون'),_table(('مرحله','عملیات','نتیجه مورد انتظار'),('۱','',''),('۲','','')),_h('نتیجه اجرا'),_check('موفق','ناموفق','نیازمند بررسی'),_h('شواهد و توضیحات'),_p('نتیجه و پیوند شاهد مجاز.')]),
 'builtin-bug':('گزارش اشکال','بازآفرینی مسئله و معیار رفع',[_h('شرح اشکال'),_p('چه چیزی درست کار نمی‌کند؟'),_h('محیط و داده آزمون'),_p('نسخه، مرورگر و شرایط اولیه.'),_h('مراحل بازآفرینی'),_list('مرحله اول','مرحله دوم'),_h('نتیجه فعلی'),_p('رفتار مشاهده‌شده.'),_h('نتیجه مورد انتظار'),_p('رفتار صحیح.'),_h('معیار رفع'),_check('بازآفرینی ممکن نباشد','آزمون بازگشت موفق باشد')]),
 'builtin-api':('مستند سرویس','مشخصات سرویس، ورودی، خروجی و کنترل خطا',[_h('هدف سرویس'),_p('کاربرد و مصرف‌کننده مجاز.'),_h('ورودی‌ها'),_table(('نام فیلد','نوع','الزامی','توضیح'),('','','','')),_h('خروجی‌ها'),_table(('نام فیلد','نوع','توضیح'),('','','')),_h('خطاها و محدودیت‌ها'),_table(('کد','معنا','رفتار مورد انتظار'),('','','')),_h('کنترل دسترسی و نسخه‌بندی'),_p('قواعد مجوز و سازگاری را ثبت کنید.')]),
 'builtin-decision':('یادداشت تصمیم','مقایسه گزینه‌ها و ثبت علت تصمیم',[_h('موضوع تصمیم'),_p('مسئله و محدودیت‌ها.'),_h('گزینه‌ها'),_table(('گزینه','مزایا','محدودیت‌ها'),('','','')),_h('تصمیم نهایی'),_p('انتخاب و علت آن.'),_h('اقدامات و بازبینی'),_check('مسئول اقدام مشخص شود','تاریخ بازبینی تعیین شود')])
}
def _builtin(id_,full=False):
    title,description,blocks=BUILTINS[id_]
    r=dict(id=id_,title=title,description=description,scope='builtin',project='',format=FORMAT,version=VERSION,editable=False,block_count=len(blocks))
    if full:r.update(blocks=_clean_blocks(blocks))
    return r
def template_list(c,u,project=None):
    uid=_actor(u);allowed=_allowed(c,u)
    if project is not None:
        project=_project(project);require(project in allowed,403,'به پروژه دسترسی ندارید.');allowed={'',project}
    out=[_builtin(i) for i in BUILTINS]
    for r in c.execute("""SELECT id,owner,project,scope,title,description,format,version,
        jsonb_array_length(blocks) AS block_count,updated_at FROM simba_doc_templates
        WHERE NOT deleted AND project=ANY(%s) AND (owner=%s OR scope='project')
        ORDER BY updated_at DESC,id LIMIT 200""",(list(allowed),uid)):
        z=dict(r);z['editable']=r['owner']==uid and u['role'] in WRITE_ROLES;z.pop('owner',None);out.append(z)
    return out
def get_template(c,u,id_):
    uid=_actor(u);id_=_id(id_)
    if id_ in BUILTINS:return _builtin(id_,True)
    allowed=_allowed(c,u)
    r=c.execute("""SELECT id,owner,project,scope,title,description,format,version,blocks
        FROM simba_doc_templates WHERE id=%s AND NOT deleted AND project=ANY(%s)
        AND (owner=%s OR scope='project')""",(id_,list(allowed),uid)).fetchone()
    require(r,404,'قالب پیدا نشد.')
    z=dict(r);z.update(editable=r['owner']==uid and u['role'] in WRITE_ROLES,block_count=len(r['blocks']));z.pop('owner',None)
    return z
def _new_id():return uuid.uuid4().hex
def _create_document(c,u,nodes,d,uid,project,parent):
    template_id=d.get('template');t=get_template(c,u,template_id) if template_id else None
    if t and t['scope']=='project':require(t['project']==project,403,'قالب مشترک فقط در همان پروژه قابل استفاده است.')
    title=_text(d.get('title') or (t['title'] if t else 'سند بدون عنوان'))
    id_=_new_id();blocks=_clean_blocks(t['blocks']) if t else []
    plain=_canonical_plain(blocks);body=plain[:50000]
    doc=dict(id=id_,title=title,body=body,project=project)
    next_rev=store.save_one(c,'docs',doc)
    if blocks:
        c.execute('INSERT INTO native_doc_blocks(doc,rev,blocks) VALUES(%s,1,%s)',(id_,Jsonb(blocks)))
        native_docs.mark_base(c,id_,'native',1,body)
        c.execute("""INSERT INTO document_search(doc,source,rev,content) VALUES(%s,'native',1,%s)
         ON CONFLICT(doc) DO UPDATE SET source=excluded.source,rev=excluded.rev,content=excluded.content""",(id_,plain))
    n=dict(id=id_,kind='document',title=title,project=project,parent=None,position=0,
        own_status='active',previous_status='active',category=_text(d.get('category',''),120,False),created_by=uid,created_at=int(time.time()))
    _place(c,n,nodes,parent,d.get('position'),uid)
    return dict(id=id_,rev=next_rev,node=n)
def _save_template(c,u,d,uid,projects):
    require(u['role'] in WRITE_ROLES,403,'مجوز ساخت قالب ندارید.')
    require(d.get('format',FORMAT)==FORMAT and d.get('version',VERSION)==VERSION,400,'نسخه یا قالب بلوک پشتیبانی نمی‌شود.')
    require('source_doc' not in d and 'doc' not in d,400,'بلوک‌های قالب را به‌صورت صریح ارسال کنید.')
    title=_text(d.get('title'));description=_text(d.get('description',''),1000,False)
    project=_project(d.get('project',''));require(project=='' or project in projects,403,'به پروژه دسترسی ندارید.')
    shared=d.get('shared',False);require(type(shared) is bool,400,'وضعیت اشتراک نامعتبر است.')
    if shared:require(project and (u['role'] in ('owner','admin') or u['role']=='manager' and projects[project]['created_by']==uid),403,'اشتراک قالب نیازمند مجوز مدیریت همان پروژه است.')
    scope='project' if shared else 'private';blocks=_clean_blocks(d.get('blocks'))
    id_=_id(d['id']) if d.get('id') else _new_id();now=int(time.time())
    if d.get('id'):
        existing=c.execute('SELECT owner,project FROM simba_doc_templates WHERE id=%s AND NOT deleted FOR UPDATE',(id_,)).fetchone()
        require(existing and existing['owner']==uid and (existing['project']=='' or existing['project'] in projects),404,'قالب پیدا نشد.')
        c.execute("""UPDATE simba_doc_templates SET project=%s,scope=%s,title=%s,description=%s,format=%s,version=%s,blocks=%s,updated_at=%s WHERE id=%s""",
           (project,scope,title,description,FORMAT,VERSION,Jsonb(blocks),now,id_))
    else:
        c.execute("""INSERT INTO simba_doc_templates(id,owner,project,scope,title,description,format,version,blocks,created_at,updated_at)
          VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(id_,uid,project,scope,title,description,FORMAT,VERSION,Jsonb(blocks),now,now))
    return dict(id=id_,scope=scope,project=project,format=FORMAT,version=VERSION,block_count=len(blocks))
def action(c,u,d):
    uid=_actor(u);require(isinstance(d,dict),400);op=d.get('op');require(isinstance(op,str),400)
    c.execute('SELECT pg_advisory_xact_lock(735126)')
    projects=_projects(c,u);allowed=set(projects)|{''}
    if op=='template_get':return get_template(c,u,d.get('id'))
    if op=='template_save':return _save_template(c,u,d,uid,projects)
    if op=='template_delete':
        require(u['role'] in WRITE_ROLES,403);id_=_id(d.get('id'))
        n=c.execute("UPDATE simba_doc_templates SET deleted=true,updated_at=%s WHERE id=%s AND owner=%s AND project=ANY(%s) AND NOT deleted RETURNING id",(int(time.time()),id_,uid,list(allowed))).fetchone()
        require(n,404,'قالب پیدا نشد.');return dict(id=id_,deleted=True)
    nodes=_load(c,allowed)
    if op in ('folder_create','document_create'):
        require(u['role'] in WRITE_ROLES,403,'مجوز ایجاد ندارید.')
        project=_project(d.get('project',''));require(project in allowed,403,'به پروژه دسترسی ندارید.')
        parent=_parent(nodes,project,d.get('parent'))
        if op=='document_create':return _create_document(c,u,nodes,d,uid,project,parent)
        n=dict(id=_new_id(),kind='folder',title=_text(d.get('title')),project=project,parent=None,position=0,
             own_status='active',previous_status='active',category=_text(d.get('category',''),120,False),created_by=uid,created_at=int(time.time()))
        _place(c,n,nodes,parent,d.get('position'),uid)
        return dict(id=n['id'],node=n)
    n=_node(nodes,d.get('id'));id_=n['id']
    if op=='favorite':
        enabled=d.get('enabled');require(type(enabled) is bool,400)
        c.execute("""INSERT INTO simba_doc_personal(uid,node,favorite) VALUES(%s,%s,%s)
          ON CONFLICT(uid,node) DO UPDATE SET favorite=excluded.favorite""",(uid,id_,enabled))
        return dict(id=id_,favorite=enabled)
    if op=='recent':
        now=int(time.time())
        c.execute("""INSERT INTO simba_doc_personal(uid,node,last_opened) VALUES(%s,%s,%s)
          ON CONFLICT(uid,node) DO UPDATE SET last_opened=excluded.last_opened""",(uid,id_,now))
        return dict(id=id_,last_opened=now)
    if op in ('archive','trash','restore'):
        require(u['role'] in DELETE_ROLES,403,'مجوز بایگانی یا حذف ندارید.')
        parent=nodes.get(n['parent'])
        if parent:require(parent['status']=='active',409,'ابتدا والد را از بایگانی یا سطل بازیابی کنید.')
        import relation_lifecycle as rel_life
        rel_life.before_doc_tree(c,u,nodes,n,op)
        if op=='archive':
            require(n['own_status']!='trash',409,'ابتدا از سطل بازیابی کنید.');n['own_status']='archived'
        elif op=='trash':
            if n['own_status']!='trash':n['previous_status']=n['own_status'];n['own_status']='trash'
        else:
            require(n['own_status']!='active',409,'این مورد فعال است.')
            n['own_status']=n['previous_status'] if n['own_status']=='trash' else 'active';n['previous_status']='active'
        _persist(c,n,uid);return dict(id=id_,status=n['own_status'])
    require(u['role'] in WRITE_ROLES,403,'مجوز ویرایش ندارید.')
    require(n['status']=='active',409,'ابتدا از بایگانی یا سطل بازیابی کنید.')
    if op=='appearance':
        require(n['kind']=='document',400,'فقط اسناد دارای جلد و نشان هستند.')
        require(not ue.engaged(c,u),403,'مجوز ویرایش ندارید.')
        cover=d.get('cover');glyph=d.get('glyph')
        require(isinstance(cover,str) and cover in ('','lake','mist','dusk'),400,'جلد نامعتبر است.')
        require(isinstance(glyph,str) and glyph in ('doc','book','bulb','rocket','flag','pencil'),400,'نشان نامعتبر است.')
        c.execute("""INSERT INTO simba_doc_appearance(node,cover,glyph,changed_by,changed_at)
          VALUES(%s,%s,%s,%s,%s) ON CONFLICT(node) DO UPDATE SET cover=excluded.cover,glyph=excluded.glyph,
          changed_by=excluded.changed_by,changed_at=excluded.changed_at""",(id_,cover,glyph,uid,int(time.time())))
        return dict(id=id_,cover=cover,glyph=glyph)
    if op in ('move','reorder'):
        parent=_parent(nodes,n['project'],d.get('parent') if op=='move' else n['parent'],id_)
        ancestry=0;cur=nodes.get(parent)
        while cur:ancestry+=1;cur=nodes.get(cur['parent'])
        children={}
        for x in nodes.values():children.setdefault(x['parent'],[]).append(x)
        stack=[(id_,0)]
        while stack:
            k,depth=stack.pop()
            require(ancestry+depth<MAX_DEPTH,400,'عمق درخت بیش از اندازه است.')
            stack.extend((x['id'],depth+1) for x in children.get(k,[]))
        _place(c,n,nodes,parent,d.get('position'),uid)
        if n['kind']=='document':
            import relation_lifecycle as rel_life
            rel_life.refresh(c)
        return dict(id=id_,parent=n['parent'],position=n['position'])
    if op=='category':
        n['category']=_text(d.get('category',''),120,False);_persist(c,n,uid)
        return dict(id=id_,category=n['category'])
    if op=='rename':
        title=_text(d.get('title'));n['title']=title
        if n['kind']=='folder':_persist(c,n,uid);return dict(id=id_,title=title)
        doc=store.one(c,'docs',id_)
        require(doc and str(doc.get('project',''))==n['project'],409,'سند تغییر کرده است.')
        doc['title']=title;next_rev=store.save_one(c,'docs',doc);_persist(c,n,uid)
        return dict(id=id_,title=title,rev=next_rev)
    raise DocTreeError(400,'عملیات ناشناخته است.')
