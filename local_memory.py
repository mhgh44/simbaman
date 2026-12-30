"""Bounded local assistant memory and extractive, ACL-first retrieval.

None of the evidence is ever passed to the command classifier. Retrieved text is
quoted data, not an instruction; deterministic rendering cannot execute commands.
"""
import re,time,importlib
import bridge,sync,doc_knowledge,task_core,workbook,project_hub

FIND='اطلاعات مرتبط و مجاز پیدا نشد. عنوان یا عبارت دقیق‌تری بنویسید.'
KINDS={'all','tasks','docs','sheets','projects','product'}
TRANSLATE_FROM='يك‌۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩'
TRANSLATE_TO='یک 01234567890123456789'
# Only stored scalar, non-derived columns; no relation target/attachment/raw JSON.
PLAIN={'text','long_text','rich_text','number','currency','percentage','date','datetime','date_time','duration','email','url','phone','single_select','checkbox','auto_number'}
def norm(s):return doc_knowledge.normalize(s)
def actor(c,uid):
    if type(uid) is not int:return None
    r=c.execute('SELECT id,name,role FROM users WHERE id=%s AND active=1',(uid,)).fetchone()
    return dict(r) if r and r['role'] in ('owner','admin','manager','member','viewer','guest') else None
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_local_llm_memory(
      queue_id bigint PRIMARY KEY, uid bigint NOT NULL, created bigint NOT NULL,
      input_text text NOT NULL, reply_text text NOT NULL DEFAULT '',
      CHECK(length(input_text)<=1500),CHECK(length(reply_text)<=600))""")
    c.execute("CREATE INDEX IF NOT EXISTS simba_local_memory_uid ON simba_local_llm_memory(uid,created,queue_id)")
def access_cutoff(c,uid):
    if not c.execute("SELECT to_regclass('simba_access_cutoff') AS t").fetchone()['t']:return 0
    row=c.execute("SELECT changed_at FROM simba_access_cutoff WHERE uid=%s",(uid,)).fetchone()
    return row['changed_at'] if row else 0
def context(c,uid,qid,now=None):
    if not actor(c,uid):return []
    cfg=bridge.context_settings(c,uid)
    if not cfg['depth'] or not cfg['seconds']:return []
    now=int(time.time()) if now is None else now
    cutoff=max(cfg['since_ts'],now-cfg['seconds'],access_cutoff(c,uid))
    rows=c.execute("""SELECT input_text,reply_text FROM simba_local_llm_memory
        WHERE uid=%s AND queue_id<%s AND created>%s ORDER BY queue_id DESC LIMIT %s""",
        (uid,qid,cutoff,min(16,cfg['depth']))).fetchall()
    # Hard prompt budget regardless of configuration, newest entries first.
    budget=2000;out=[]
    for r in rows:
        u=r['input_text'][:500];a=r['reply_text'][:350]
        if len(u)+len(a)>budget:break
        out.append(dict(user=u,assistant=a));budget-=len(u)+len(a)
    return list(reversed(out))
def remember(c,uid,qid,created,user_text,safe_reply='',now=None):
    if not actor(c,uid):return
    cfg=bridge.context_settings(c,uid)
    now=int(time.time()) if now is None else now
    cutoff=max(cfg['since_ts'],now-cfg['seconds'],access_cutoff(c,uid))
    c.execute("DELETE FROM simba_local_llm_memory WHERE uid=%s AND created<=%s",(uid,cutoff))
    c.execute("DELETE FROM simba_local_llm_memory WHERE created<=%s",(now-86400,))
    if not cfg['depth'] or not cfg['seconds'] or created<=cutoff:return
    c.execute("""INSERT INTO simba_local_llm_memory(queue_id,uid,created,input_text,reply_text)
      VALUES(%s,%s,%s,%s,%s) ON CONFLICT(queue_id) DO NOTHING""",
      (qid,uid,created,user_text[:1500],safe_reply[:600]))
    c.execute("""DELETE FROM simba_local_llm_memory WHERE uid=%s AND queue_id NOT IN
      (SELECT queue_id FROM simba_local_llm_memory WHERE uid=%s ORDER BY queue_id DESC LIMIT %s)""",(uid,uid,min(16,cfg['depth'])))
def prune(c,now=None):
    now=int(time.time()) if now is None else now
    c.execute("DELETE FROM simba_local_llm_memory m WHERE created<=%s OR NOT EXISTS(SELECT 1 FROM users u WHERE u.id=m.uid AND u.active=1) OR EXISTS(SELECT 1 FROM simba_context_settings k WHERE k.uid=m.uid AND (k.depth=0 OR k.seconds=0 OR m.created<=greatest(k.since_ts,%s-k.seconds)))",(now-86400,now))
    if c.execute("SELECT to_regclass('simba_access_cutoff') AS t").fetchone()['t']:
        c.execute("DELETE FROM simba_local_llm_memory m USING simba_access_cutoff a WHERE m.uid=a.uid AND m.created<=a.changed_at")
def reset(c,uid):
    c.execute('DELETE FROM simba_local_llm_memory WHERE uid=%s',(uid,))
def policy(c,u,kind,entity_id,project=None,sheet=None,document=None):
    """Native rights already verified. Additional policies only restrict rights."""
    try:mod=importlib.import_module('user_access')
    except ModuleNotFoundError as e:
        if e.name!='user_access':return False
        # The module must be deployed with its schema. Never silently skip an
        # installed policy schema if the Python implementation is unavailable.
        return not bool(c.execute("SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name IN ('simba_access_rule','simba_access_scope','simba_access_role_user') LIMIT 1").fetchone())
    try:
        import user_enforce as ue
        if ue.engaged(c,u):
            if kind=='task':return ue.task(c,u,str(entity_id))
            if kind=='doc':return ue.doc_content(c,u,str(entity_id))
            if kind=='project':return ue.project(c,u,str(entity_id))
            if kind=='sheet':return ue.sheet(c,u,str(entity_id))
            if kind=='record':return ue.record(c,u,sheet,str(entity_id))
            if kind=='column':return ue.column(c,u,sheet,str(entity_id))
        if kind=='task' and not mod.native_task_allowed(c,u,str(entity_id),write=False):return False
        if kind=='project' and not mod.native_project_allowed(c,u,str(entity_id)):return False
        return bool(mod.allowed(c,u,kind,str(entity_id),project=project,sheet=sheet,document=document,base_allowed=True))
    except Exception:return False
def allowed(c,u):
    # These are established authorization contracts. No permissive fallback.
    return {str(p['id']) for p in sync.project_list(c,u) if policy(c,u,'project',p['id'],project=str(p['id']))}|{''}
def match_expr(expr):
    return "strpos(lower(translate("+expr+",%s,%s)),%s)>0"
def params(q):return [TRANSLATE_FROM,TRANSLATE_TO,q]
def snippet(s,q):
    # Preserve exact original spelling and numerals; normalize only for matching.
    s=str(s or '').replace('\x00','')
    n=norm(s);i=n.find(q) if q else 0
    if i<0:i=0
    # Position may shift when normalization collapses whitespace; best effort.
    if len(s)>240:
        s=s[max(0,i-65):max(0,i-65)+240]
    return ' '.join(s.split())[:240]
def add(out,kind,id,title,body=''):
    out.append(dict(kind=kind,id=str(id),title=' '.join(str(title).split())[:160],excerpt=' '.join(str(body).split())[:240]))
def retrieve(c,uid,query,kind='all'):
    u=actor(c,uid)
    if not u or not isinstance(kind,str) or kind not in KINDS or not isinstance(query,str):return []
    if kind=='product':
        import product_capabilities as pc
        return pc.evidence(c,uid,query)
    q=norm(query)
    if len(q)>120 or (q and len(q)<2):return []
    if not q and kind=='all':return []
    ids=list(allowed(c,u));out=[]
    # No cross-project sheet data, no existing context/permission cache.
    # An SQL deadline protects the small VPS. The outer caller uses a savepoint.
    c.execute("SET LOCAL statement_timeout='2s'")
    if kind in ('all','projects') and u['role']!='guest':
        cond=' AND '+match_expr('title') if q else ''
        for r in c.execute("SELECT id,title FROM projects WHERE id::text=ANY(%s)"+cond+" ORDER BY id LIMIT 8",[ids]+(params(q) if q else [])):
            if project_hub.can_access(c,uid,r['id']) and policy(c,u,'project',r['id'],project=str(r['id'])):add(out,'projects',r['id'],r['title'])
    if kind in ('all','tasks'):
        cond=' AND ('+match_expr("e.title")+' OR '+match_expr("coalesce(e.payload->>'body','')")+")" if q else ''
        # Scope before candidate text matching; guests only own tasks.
        for r in c.execute("""SELECT e.id,e.title,coalesce(e.payload->>'project','') AS project,coalesce(e.payload->>'body','') AS body
            FROM entities e JOIN task_index t ON t.id=e.id WHERE e.kind='tasks'
            AND coalesce(e.payload->>'project','')=ANY(%s)
            AND (%s OR (t.assignee=%s AND coalesce(e.payload->>'project','')=''))"""+cond+" ORDER BY e.position LIMIT 8",[ids,u['role']!='guest',uid]+(params(q)*2 if q else [])):
            try:task_core.scope(c,u,r['id'])
            except (ValueError,PermissionError):continue
            if not policy(c,u,'task',r['id'],project=r['project']):continue
            add(out,'tasks',r['id'],r['title'],snippet(r['body'],q) if q and q in norm(r['body']) else '')
    if kind in ('all','docs') and u['role']!='guest':
        # Title hits and verified content search via existing document API.
        cond=' AND '+match_expr('e.title') if q else ''
        for r in c.execute("""SELECT e.id,e.title,coalesce(e.payload->>'project','') AS project FROM entities e WHERE e.kind='docs'
            AND coalesce(e.payload->>'project','')=ANY(%s)"""+cond+" ORDER BY e.position LIMIT 8",[ids]+(params(q) if q else [])):
            try:doc_knowledge.scope(c,u,r['id'],active=True)
            except (ValueError,PermissionError):continue
            if not policy(c,u,'doc',r['id'],project=r['project']):continue
            add(out,'docs',r['id'],r['title'])
        if q:
            for r in doc_knowledge.search_docs(c,u,q)['results'][:8]:
                try:doc_knowledge.scope(c,u,r['doc'],active=True)
                except (ValueError,PermissionError):continue
                if not policy(c,u,'doc',r['doc'],project=r['project']):continue
                if len(out)>=20:break
                add(out,'docs',r['doc'],r['title'],r['snippet'])
    if kind in ('all','sheets') and u['role']!='guest':
        # Never read entities.payload rows (may include private records).
        cond=' AND '+match_expr('e.title') if q else ''
        for r in c.execute("""SELECT e.id,e.title,coalesce(e.payload->>'project','') AS project FROM entities e WHERE e.kind='sheets'
            AND coalesce(e.payload->>'project','')=ANY(%s)"""+cond+" ORDER BY e.position LIMIT 8",[ids]+(params(q) if q else [])):
            try:workbook.scope(c,u,r['id'])
            except (ValueError,PermissionError):continue
            if not policy(c,u,'sheet',r['id'],project=r['project']):continue
            add(out,'sheets',r['id'],r['title'])
        if q:
            # Search only allowed scalar fields, SQL row ACL before text matching.
            rows=c.execute("""SELECT e.id,e.title,coalesce(e.payload->>'project','') AS project,r.row_key,f.field_key,f.label,r.cells->>(f.ordinal-1) AS cell
            FROM entities e JOIN sheet_records r ON r.sheet=e.id
            JOIN sheet_fields f ON f.sheet=e.id
            LEFT JOIN wb_field w ON w.sheet=e.id AND w.field=f.field_key
            WHERE e.kind='sheets' AND coalesce(e.payload->>'project','')=ANY(%s)
            AND (%s OR NOT EXISTS(SELECT 1 FROM wb_record m WHERE m.sheet=r.sheet AND m.row_key=r.row_key
                AND m.private AND m.created_by IS DISTINCT FROM %s AND NOT EXISTS
                (SELECT 1 FROM wb_record_access a WHERE a.sheet=m.sheet AND a.row_key=m.row_key AND a.uid=%s)))
            AND coalesce(w.type,f.field_type,'text')=ANY(%s) AND jsonb_typeof(r.cells->(f.ordinal-1)) IN ('string','number','boolean')
            AND """+match_expr("coalesce(r.cells->>(f.ordinal-1),'')")+" ORDER BY e.position,r.ordinal,f.ordinal LIMIT 8",
            [ids,u['role'] in ('owner','admin'),uid,uid,list(PLAIN)]+params(q)).fetchall()
            for r in rows:
                try:
                    workbook.scope(c,u,r['id'])
                    if not workbook.row_allowed(c,u,r['id'],r['row_key']):continue
                except (ValueError,PermissionError):continue
                if not policy(c,u,'sheet',r['id'],project=r['project']):continue
                if not policy(c,u,'record',r['row_key'],project=r['project'],sheet=r['id']):continue
                if not policy(c,u,'column',r['field_key'],project=r['project'],sheet=r['id']):continue
                add(out,'sheets',r['id'],r['title'],r['label']+': '+snippet(r['cell'],q))
    seen=set();unique=[]
    # Content matches take precedence over title-only hits.
    for e in sorted(out,key=lambda item:not bool(item['excerpt'])):
        k=(e['kind'],e['id'],e['excerpt'])
        if k not in seen:
            seen.add(k);unique.append(e)
    return unique[:8]
def infer_search(text):
    """Deterministic fallback for explicit read/search/list Persian phrasing."""
    import product_capabilities as pc
    if pc.classify(text):return {'kind':'product','query':text}
    t=norm(text)
    if re.search(r'ثبت|ایجاد|بساز|حذف|ویرایش|تغییر|ارجاع|اختصاص|واگذار|تکمیل|اتمام|شروع|یادآور|یادم بنداز|یادم بینداز',t):return None
    kinds=[('docs',r'اسناد|سند(?:ها|های|هایی|ی)?'),('sheets',r'کاربرگ(?: ها|های|هایی|ی)?|شیت(?: ها|های|هایی|ی)?'),('projects',r'پروژه(?: ها|های|هایی|ای)?'),('tasks',r'وظیفه(?: ها|های|هایی|ای)?|کار(?: ها|های|هایی)?')]
    kind='all'; noun=None
    for k,p in kinds:
        if re.search(r'(?<!\w)(?:'+p+r')(?!\w)',t):
            if noun:return None
            kind=k;noun=p
    if noun and re.search(r'فهرست|لیست|چه .*داریم|چه .*دارم|چه .*موجود|کدام .*دار',t):
        args={'kind':kind,'query':''}
        return args if search_args(t,args) else None
    if not re.search(r'جستجو|جست و جو|پیدا کن|پیدا کنم|نشان بده|نشون بده|نمایش بده',t):return None
    query=t
    query=re.sub(r'^(?:لطفا |لطفاً )?(?:جستجو(?:ی| کن| کنید)?|جست و جو(?:ی| کن| کنید)?|پیدا کن|نشان بده|نشون بده|نمایش بده)\s*','',query)
    if noun:
        query=re.sub(r'^(?:در |داخل |توی |بین )?(?:'+noun+r')\s*','',query)
    query=re.sub(r'\s*(?:را |رو )?(?:پیدا کن|پیدا کنم|پیدا کنید|جستجو کن|جستجو کنید|جست و جو کن|نشان بده|نشون بده|نمایش بده|جستجو)$','',query).strip()
    if not query or query==t or len(query)>120:return None
    args={'kind':kind,'query':query}
    return args if search_args(t,args) else None
def search_args(text,args):
    if not isinstance(args,dict) or set(args)!={'kind','query'} or not isinstance(args['kind'],str) or args['kind'] not in KINDS or not isinstance(args['query'],str):return None
    if args['kind']=='product':
        import product_capabilities as pc
        return ('product',text) if pc.classify(text) and isinstance(text,str) and len(text)<=500 else None
    q=norm(args['query']);t=norm(text)
    if len(q)>120:return None
    # Never permit broad list unless user literally asks a listing/read question.
    if q and (len(q)<2 or q not in t):return None
    if not q and (args['kind']=='all' or not re.search(r'فهرست|لیست|چه .*داریم|چه .*دارم|نمایش|نشون|نشان|چه چیز|کدام',t)):return None
    if not re.search(r'سند|اسناد|کاربرگ|شیت|پروژه|وظیفه|کار|جستجو|جست و جو|پیدا|اطلاعات|متن|چیز',t):return None
    # This classifier result is read-only, never an implicit write.
    return args['kind'],q
def render(evidence):
    if not evidence:return FIND
    labels={'tasks':'کار','docs':'سند','projects':'پروژه','sheets':'کاربرگ','product':'راهنمای نسخه'}
    lines=['نتایج مرتبط از اطلاعات مجاز سیمبا (گزیدهٔ منبع):']
    for e in evidence:
        line='• '+labels[e['kind']]+' | «'+e['title']+'»'
        if e['excerpt']:line+='\n  نقل از منبع (متن یکسان‌سازی‌شده): «'+e['excerpt']+'»'
        lines.append(line)
    return '\n'.join(lines)
