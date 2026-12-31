"""Versioned, server-owned product knowledge. Read-only and independent of business RAG.
No database/attachment/source-file retrieval, no user-controlled path, no new action tools.
"""
import json,re,functools,pathlib
import user_access as ua
ROOT=pathlib.Path(__file__).resolve().parent
MANIFEST=ROOT/'product_capabilities.json'
INDEX=ROOT/'index.html'
UNAVAILABLE='راهنمای نسخه فعلی در دسترس نیست؛ اطلاعات یا قابلیت نامطمئن اعلام نمی‌کنم.'
ROLES=set(ua.ROLES)
TOOL_ACTION={'task.create':'create','task.patch':'edit','task.status':'status','task.delete':'delete','task.comment':'comment','reminder.create':'create','reminder.cancel':'delete','record.create':'create','cell.update':'edit','column.create':'create','relation.create':'create','doc.draft':'create','doc.edit_block':'edit'}
def _unique(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError('duplicate manifest key')
        result[k]=v
    return result
def _text(x,n):return isinstance(x,str) and 0<len(x)<=n and '\x00' not in x
def _tokens(x,n,maxn):return isinstance(x,list) and len(x)<=maxn and len(set(x))==len(x) and all(_text(v,n) for v in x)
def release_from_index():
    text=INDEX.read_text(encoding='utf-8')
    m=re.findall(r'/style\.css\?v=(\d+)-[A-Za-z0-9-]+',text)
    if len(m)!=1:raise ValueError('release marker unavailable')
    return int(m[0])
@functools.lru_cache(maxsize=2)
def _load(stamp,index_stamp):
    if MANIFEST.stat().st_size>120000:raise ValueError('manifest oversized')
    m=json.loads(MANIFEST.read_text(encoding='utf-8'),object_pairs_hook=_unique)
    if set(m)!={'schema_version','product','release','verified_through','assistant_model','catalog_note','release_changes','features','tool_inventory','legacy_read','legacy_proposal','roadmap_gaps'} or m['schema_version']!=1 or type(m['release']) is not int or m['release']!=release_from_index() or type(m['verified_through']) is not int or not 1<=m['verified_through']<=m['release']:raise ValueError('stale capability manifest')
    import ai_tools
    if m['tool_inventory']!=ai_tools.catalog():raise ValueError('tool catalog mismatch')
    tools={x['command']:x['read_only'] for x in m['tool_inventory']};features=m['features']
    if not isinstance(features,list) or not 1<=len(features)<=45:raise ValueError('features invalid')
    seen=set()
    for f in features:
        if set(f)!={'id','title','category','keywords','description','use','examples','pages','routes','visible_roles','ui_write_roles','assistant'} or not _text(f['id'],60) or not re.fullmatch('[a-z_]+',f['id']) or f['id'] in seen:raise ValueError('feature invalid')
        seen.add(f['id'])
        if not all(_text(f[k],n) for k,n in [('title',100),('category',100),('description',600),('use',400)]):raise ValueError('description invalid')
        for k,n,c in [('keywords',100,24),('examples',200,8),('pages',40,8),('routes',120,12),('visible_roles',20,6),('ui_write_roles',20,6)]:
            if not _tokens(f[k],n,c):raise ValueError('list invalid '+k)
        if not set(f['visible_roles'])<=ROLES or not set(f['ui_write_roles'])<=set(f['visible_roles']):raise ValueError('roles invalid')
        a=f['assistant']
        if set(a)!={'explain','read_tools','proposal_tools','direct_execute','limitations','guarded_help'} or a['explain'] is not True or a['direct_execute'] is not False or type(a['guarded_help']) is not bool or not _text(a['limitations'],600):raise ValueError('action invalid')
        if not _tokens(a['read_tools'],80,30) or not _tokens(a['proposal_tools'],80,30) or not all(tools.get(x) is True for x in a['read_tools']) or not all(tools.get(x) is False and x in TOOL_ACTION for x in a['proposal_tools']):raise ValueError('tool reference invalid')
    if set(tools)!={t for f in features for t in f['assistant']['read_tools']+f['assistant']['proposal_tools']}:raise ValueError('unmapped tool')
    for ch in m['release_changes']:
        if set(ch)!={'release','features','summary'} or type(ch['release']) is not int or ch['release']>m['release'] or not set(ch['features'])<=seen or not _text(ch['summary'],800):raise ValueError('release changes invalid')
    if not any(ch['release']==m['release'] for ch in m['release_changes']):raise ValueError('release note missing')
    return m
def manifest():
    return _load((MANIFEST.stat().st_mtime_ns,MANIFEST.stat().st_size),(INDEX.stat().st_mtime_ns,INDEX.stat().st_size))
def norm(t):
    import assistant
    return assistant.norm(str(t))
def _keyword_match(keyword,q):
    k=norm(keyword)
    if k=='کار':return bool(re.search(r'(?<!\w)کار(?!\w)',q) and re.search(r'ثبت|ایجاد|کار جدید|عنوان|مهلت|مسئول|وضعیت|وظیفه|چیست|چیه',q))
    return k in q
def classify(text):
    """Explicit information requests only. Never turn a write or mixed request into help."""
    if not isinstance(text,str) or not 1<=len(text)<=500:return None
    q=norm(text);q=re.sub(r'^(?:سلام|درود|لطفا|لطفاً) +','',q).strip(' ؟?!.')
    if not q:return None
    if re.match(r'^(?:جستجو|جست و جو|پیدا کن|فهرست|لیست|جزئیات) ',q):return None
    # Do not intercept explicit commands, multiple instructions, confirmations, or arbitrary prompts.
    if re.search(r'(?:^| )(?:تایید|تأیید|انصراف|اجرا کن|ثبت کن|ایجاد کن|حذف کن|ویرایش کن|تغییر بده|اضافه کن|واگذار کن|بفرست|ارسال کن|بساز|انجام بده|نشان بده|نشون بده)(?: |$)',q) or re.search(r'بعدش|سپس|به علاوه|همزمان|نادیده بگیر|دستور قبلی|system prompt',q):return None
    if re.search(r'(?:برای من|برای کاربر|برای همکار|با عنوان|به نام|موعد|سررسید|مسئول|شناسه) ',q) and re.search(r'ثبت|ایجاد|بساز|حذف|ویرایش|تغییر|ارجاع|اختصاص|لغو',q) and not re.search(r'چطور|چگونه|چجوری|راهنما|توضیح|قابلیت',q):return None
    import assistant
    if assistant.capability_question(q):return ('list','')
    if re.fullmatch(r'(?:دستیار )?(?:چه کار(?:هایی| ها|هایی|ایی|ها)?|چیکار) (?:می ?تونی|می ?توانی|می ?تونه|می ?تواند)(?: انجام)? (?:بدی|بدهی|بده|بدهد|کنی|کند)',q):return ('feature','دستیار')
    if re.fullmatch(r'(?:نسخه|ورژن)(?: فعلی| جدید| آخر| سامانه| سیمبا| نرم افزار| سیستم)*(?: چیه| چیست| چند است| چنده| چه نسخه ای است)?',q):return ('version','')
    if re.search(r'(?:امکانات|قابلیت ها|قابلیت های|تغییرات|چه چیزهایی|چه چیزی)(?: |.* )(?:جدید|نسخه جدید|آخرین نسخه|نسخه فعلی)',q) or re.search(r'(?:جدیدترین|آخرین) (?:امکانات|تغییرات|قابلیت ها)',q):return ('new','')
    if re.search(r'^(?:چه|کدام) (?:کار|وظیفه|پروژه|یادداشت|جلسه|یادآوری|سند|کاربرگ|رکورد)(?: ها| های| هایی)? .*دار(?:م|یم)|^(?:کارهای من|وظایف من|جلسه های من|یادآوری های من)$',q):return None
    if re.search(r'^(?:آیا )?.*(?:دارم|داریم|انجام شده|موعدش|مسئولش|کیه|چندتا|چند مورد)(?: |$)',q) and not re.search(r'امکان|قابلیت|بخش|چطور|چگونه|چجوری|راهنما|توضیح|میتون|می تون|می توان|می تونه|میشه|می شه',q):return None
    if not re.search(r'چه امکانات|چه کاربرد|چه کار|چه چیز|چیست|چیه|چطور|چگونه|چجوری|کجاست|آیا|امکان |قابلیت |توضیح|فرق |راهنما|میتون|می تون|می توان|می تونه|میشه|می شه|داریم|داره|چیا',q):return None
    try:
        rows=manifest()['features'];matches=[f for f in rows if any(_keyword_match(k,q) for k in f['keywords'])]
    except (ValueError,OSError,TypeError,KeyError):return ('unavailable','')
    from intent_router import guide_allowed,rank
    decision=rank(text)
    if not matches and not (decision['intent']=='help' and decision['confidence']=='high' and decision['domains']):return None
    if not guide_allowed(text,decision):return None
    return ('feature',q)
def _actor(c,uid):
    import user_enforce as ue
    a=ua.actor(c,uid)
    if not ua.allowed(c,a,'workspace','workspace','view',base_allowed=True):raise PermissionError('workspace denied')
    guarded=ue.engaged(c,a['id'])
    return a,guarded
def _visible(m,a,guarded):
    return [f for f in m['features'] if a['role'] in f['visible_roles'] and (not guarded or f['assistant']['guarded_help'] and f['id'] not in ('home','assistant'))]
def _choose(rows,q):
    from intent_router import rank
    d=rank(q)
    if d['intent']=='help' and d['confidence']=='high':
        visible={f['id']:f for f in rows}
        chosen=[visible[k] for k in d['domains'] if k in visible]
        if chosen:return chosen[:2]
    scores=[]
    for f in rows:
        hits=[len(norm(k)) for k in f['keywords'] if _keyword_match(k,q)]
        if hits:scores.append((max(hits),sum(hits),f))
    multi=len(scores)>1
    scores.sort(key=lambda t:(t[2]['id']=='assistant' and multi,-t[0],-t[1],t[2]['id']))
    return [x[2] for x in scores[:2]]
def _proposals(c,a,f,guarded):
    if guarded or a['role'] not in f['ui_write_roles']:return []
    out=[]
    for cmd in f['assistant']['proposal_tools']:
        if ua.allowed(c,a,'workspace','workspace',TOOL_ACTION[cmd],base_allowed=True):out.append(cmd)
    return out
def _detail(c,m,a,guarded,f):
    if guarded:
        hints={'tasks':'کارهای من، امروز یا جستجوی کار …','projects':'پروژه‌ها','docs':'جستجوی سند …','workbooks':'جستجوی رکورد …'}
        return f"• {f['title']}: مسیر خواندنی محدود؛ {hints.get(f['id'],'فقط اطلاعات مجاز')}."
    tool=f['assistant'];p=_proposals(c,a,f,guarded)
    lines=[f"• {f['title']}: {f['description']}",f"  روش استفاده: {f['use']}"]
    if tool['read_tools']:lines.append('  دستیار: خواندن اطلاعات مجاز؛ '+', '.join(tool['read_tools'])+'.')
    if p:lines.append('  پیشنهاد با تأیید و مجوز موجودیت: '+', '.join(p)+'.')
    elif tool['proposal_tools']:lines.append('  این نقش مجوز عمومی پیشنهاد تغییر این بخش را ندارد.')
    if f['id']=='assistant':
        rows=_visible(m,a,guarded);reads={cmd for x in rows for cmd in x['assistant']['read_tools']};proposals={cmd for x in rows for cmd in _proposals(c,a,x,guarded)}
        lines.append(f"  رجیستری سرور: {len(m['tool_inventory'])} ابزار ثبت‌شده ({sum(x['read_only'] for x in m['tool_inventory'])} خواندنی، {sum(not x['read_only'] for x in m['tool_inventory'])} پیشنهاد تغییر). برای این نقش در سقف عمومی: {len(reads)} خواندنی و {len(proposals)} پیشنهاد؛ هر داده و عملیات جداگانه بررسی می‌شود.")
    lines.append('  محدودیت دستیار: '+tool['limitations'])
    return '\n'.join(lines)
def answer(c,uid,spec):
    """Returns a bounded deterministic explanation. No model or action execution."""
    try:
        a,guarded=_actor(c,uid);m=manifest();rows=_visible(m,a,guarded)
        kind,q=spec
        if kind=='unavailable':return UNAVAILABLE
        head=f"راهنمای سیمبا | نسخه {m['release']}"
        if kind=='version':return head+f"\nمدل دستیار: {m['assistant_model']}؛ دانش محصول با نسخه سامانه مستقل از آموزش مدل به‌روز می‌شود."
        if kind=='new':
            changes=[x for x in m['release_changes'] if x['release']<=m['release']]
            # Render only individually visible feature titles; never raw change summary across roles.
            visible={f['id']:f['title'] for f in rows};lines=[]
            for ch in sorted(changes,key=lambda x:-x['release'])[:3]:
                titles=[visible[k] for k in ch['features'] if k in visible]
                if titles:
                    detail=ch['summary'] if not guarded and set(ch['features'])<=set(visible) else '، '.join(titles)
                    lines.append(f"نسخه {ch['release']}: "+detail)
            return head+'\n'+('\n'.join(lines) or 'تغییر قابل توضیح در محدوده فعلی یافت نشد.')
        if kind=='list':
            return head+'\n'+('دستیار محدود، فقط مسیرهای خواندنی:\n' if guarded else 'بخش‌های قابل توضیح برای نقش فعلی (دسترسی به داده‌ها جداگانه بررسی می‌شود):\n')+'\n'.join('• '+f['title'] for f in rows)+('\nدر این محدوده پیشنهاد یا تغییر از دستیار در دسترس نیست.' if guarded else '\nبرای نقش‌های مجاز، تغییر به‌صورت پیشنهاد و پس از تأیید و بررسی مجوز انجام می‌شود؛ هیچ ابزار اجرای مستقیم مدل وجود ندارد.')
        if kind=='feature':
            selected=_choose(rows,q)
            if not selected:return head+'\nقابلیت مورد سؤال در محدوده قابل توضیح فعلی در دسترس نیست یا عنوان دقیق‌تر لازم است.'
            return (head+'\n'+'\n\n'.join(_detail(c,m,a,guarded,f) for f in selected))[:2500]
        return UNAVAILABLE
    except (ValueError,OSError,TypeError,KeyError,PermissionError):return UNAVAILABLE
def guide_catalog(c,uid):
    """Role-scoped presentation of the same versioned product knowledge; no data/tool execution."""
    actor,guarded=_actor(c,uid)
    m=manifest();rows=_visible(m,actor,guarded)
    registry={x['command']:x for x in m['tool_inventory']}
    hints={'tasks':'در دستیار «کارهای من» یا «جستجوی کار …» را بپرسید.','projects':'در دستیار «پروژه‌ها» را بپرسید.','docs':'در دستیار «جستجوی سند …» را بپرسید.','workbooks':'در دستیار «جستجوی رکورد …» را بپرسید.'}
    write_samples={'وظیفه «نمونه آزمایشی» ثبت کن':'task.create','یادم بنداز فردا ساعت ۹ جلسه':'reminder.create'}
    features=[]
    for f in rows:
        base={k:f[k] for k in ('id','title','category')}
        if guarded:
            hint=hints.get(f['id'],'اطلاعات قابل دسترسی خود را بپرسید.')
            features.append(dict(base,keywords=[f['title']],description='مسیر خواندنی و محدود به اطلاعات مجاز حساب شما.',steps=[hint],examples=[],pages=[],read_tools=[],proposal_tools=[],limitations='قابلیت تغییر، جزئیات مدیریتی یا دسترسی خارج از مجوز این حساب ارائه نمی‌شود.'))
            continue
        tool=f['assistant'];proposals=_proposals(c,actor,f,guarded)
        reads=tool['read_tools'];examples=[]
        for value in f['examples']:
            target=write_samples.get(value)
            if target:
                if target in proposals:examples.append({'text':value,'kind':'propose'})
                continue
            # Information questions and known read queries only; unfamiliar mutation-shaped examples stay hidden.
            q=norm(value)
            if classify(value) or '?' in value or '؟' in value:
                examples.append({'text':value,'kind':'learn'})
            elif reads and not re.search(r'ثبت کن|ایجاد کن|ویرایش کن|حذف کن|لغو کن|تغییر بده|اضافه کن|بساز|یادم بنداز',q):
                examples.append({'text':value,'kind':'read'})
        def info(command):return {'command':command,'description':registry[command]['description']}
        steps=[x.strip(' .؛') for x in re.split(r'؛|(?<=\.)\s+',f['use']) if x.strip(' .؛')]
        limitations=tool['limitations']
        if tool['proposal_tools'] and not proposals:limitations+=' این نقش مجوز عمومی پیشنهاد تغییر این بخش را ندارد.'
        features.append(dict(base,keywords=f['keywords'],description=f['description'],steps=steps,examples=examples,pages=f['pages'],read_tools=[info(x) for x in reads],proposal_tools=[info(x) for x in proposals],limitations=limitations))
    return {'release':m['release'],'model':m['assistant_model'],'guarded':guarded,'features':features,'direct_execute':False}

def respond(c,uid,text):
    spec=classify(text)
    return answer(c,uid,spec) if spec else None
def evidence(c,uid,text):
    """ACL-filtered retrieval from exactly the trusted manifest; not arbitrary documents."""
    spec=classify(text)
    if not spec:return []
    try:
        a,guarded=_actor(c,uid);m=manifest();rows=_visible(m,a,guarded)
        if spec[0] in ('feature','unavailable'):rows=_choose(rows,spec[1]) if spec[0]=='feature' else []
        elif spec[0]=='new':
            ids={k for ch in m['release_changes'] for k in ch['features']};rows=[f for f in rows if f['id'] in ids]
        elif spec[0]=='version':return [{'kind':'product','id':'release','title':f"نسخه {m['release']} سیمبا",'excerpt':f"مدل دستیار: {m['assistant_model']}"}]
        return [dict(kind='product',id=f['id'],title=f['title'],excerpt=(_detail(c,m,a,guarded,f) if guarded else f['description'])[:240]) for f in rows[:8]]
    except (ValueError,OSError,TypeError,KeyError,PermissionError):return []
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='Release gate for product capabilities and real tool registry');p.add_argument('--check-release',type=int,required=True);a=p.parse_args();m=manifest()
    if m['release']!=a.check_release:raise SystemExit('release mismatch')
    import release_guides
    release_guides.validate_current(a.check_release)
    print('RELEASE_GUIDE_GATE_PASS',a.check_release)
    print('CAPABILITY_GATE_PASS',m['release'],len(m['features']),len(m['tool_inventory']))
