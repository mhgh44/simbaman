"""Conservative Persian pre-model intent/domain ranker. Signals are hints, not authority.
Only trusted capability catalog and command registry are used; no model, writes,
network, identity or arbitrary retrieved texts. Scores are heuristic, not probabilities.
"""
import re,unicodedata
from functools import lru_cache

def norm(text):
    if not isinstance(text,str):return ''
    s=unicodedata.normalize('NFKC',text[:1500]).translate(str.maketrans('يكؤۀة۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یکوهه01234567890123456789')).lower()
    s=re.sub(r'[\u064b-\u065f\u0670\u200e\u200f\u0640]','',s).replace('\u200c',' ')
    s=re.sub(r'[؟?!،,؛]+',' ',s)
    s=re.sub(r'\b(?:می|نمی) +(?=\w)',lambda m:m[0].strip(),s)
    s=re.sub(r'(?<!\w)شرو(?!\w)','شروع',s)
    s=re.sub(r'(?<!\w)تمو ?م(?!\w)','تمام',s)
    return ' '.join(s.strip().split())

# Phrase-level evidence has priority; individual keywords are deliberately weak.
SIGNALS={
 'help':((6,('راهنما','راهنمای','نحوه استفاده','چطور استفاده','چگونه استفاده','چطور کار میکند','چجوری','چگونه','چطور','چه امکانات','چه قابلیت','چه کاربرد','امکانش هست','میتوانم','میتونم','فرق بین','آموزش','مثال','معنی','چیست','چیه','کجاست')), (3,('امکان','قابلیت','نسخه جدید','نسخه فعلی','منو','ماژول'))),
 'read':((6,('کارهای من','وظایف من','پروژه های من','یادآوری های من','چه کارهایی دارم','چه وظایفی دارم','کارام','فهرست','لیست','جستجو','جست و جو','پیدا کن','نشان بده','نشون بده','گزارش','چند تا','چندتا','چند مورد','مسئولش کیه','موعدش کیه','وضعیت پروژه','عقب افتاده','در حال انجام','کارهای امروز','کارهای فردا','اسم من','نام من','نام کاربری من','من کی هستم')), (3,('دارم','داریم','چند','کدام','چه','وضعیت','مسئول','موعد','فعال'))),
 'action':((7,('ثبت کن','ایجاد کن','بساز','تعریف کن','اضافه کن','حذف کن','ویرایش کن','تغییر بده','انجام بده','شروع کن','تمام کن','تکمیل کن','ارجاع بده','واگذار کن','یادم بنداز','یادم بینداز','یادم بیار','یادآوری کن','ثبتش کن','انجامش بده','بذار','بگذار','تموم کن','تمام شده کن','شروع شده کن','پیشنهاد بده','ثبت پیشنهاد بده','متصل کن','بفرست','ارسال کن','کار جدید','وظیفه جدید','پیش نویس کار','تغییر وضعیت','انجام شد','تموم شد')), (3,('ثبت','ایجاد','حذف','ویرایش','تغییر','ارجاع','بگذار','بذار','تکمیل','شروع','تمام','اضافه','یادآوری','اتصال'))),
 'time':((7,('چند دقیقه','چند ساعت','چند ثانیه','چند روز تا','چند روز از','امروز چندمه','ساعت چنده','ساعت چند است','ساعت چند شده','تاریخ امروز','فاصله زمانی','چندشنبه','چندمه','تبدیل به شمسی','تبدیل به میلادی')), (3,('ساعت','دقیقه','ثانیه','تاریخ','تقویم','نوروز','فردا','امروز','شمسی','میلادی'))),
}
ALIASES={
 'tasks':('وظیفه','وظایف','وظیفم','وظیفه ها','کار','کارها','کارهای','کارای من','کارهایی','کارای','کارام','کارا','تسک','کارتابل','زیر وظیفه','واگذاری','ارجاع'),
 'projects':('پروژه','پروژه ها','پروژه هام','طرح','اسپرینت','مایلستون'),
 'docs':('سند','اسناد','مستند','مستندات','مدرک','فایل سند','پاراگراف'),
 'workbooks':('کاربرگ','کاربرگ ها','شیت','شیت ها','شیتهای','چشید','جدول','جداول','سلول','ردیف','رکورد','ستون'),
 'calendar':('زمان','تاریخ','تقویم','ساعت','دقیقه','ثانیه','شمسی','میلادی','نوروز','کریسمس'),
 'calendar_notes':('یادداشت','یادداشت تقویم'),
 'meetings':('جلسه','جلسات','نشست','صورت جلسه','صورتجلسه','قرار ملاقات'),
 'reminders':('یادآوری','یادآور','یادم بنداز','یادم بینداز','هشدار'),
 'notifications':('اعلان','نوتیف','نوتیفیکیشن','پیام بله','اطلاع رسانی','اعلان نسخه'),
 'relations':('رابطه','ارتباط','روابط','لینک','پیوند','وابستگی','ارتباطات'),
 'reports':('گزارش','آمار','داشبورد','نمودار','شاخص','گزارش گیری','گزارشگیر'),
 'automation':('اتوماسیون','خودکارسازی','گردش کار','قانون اتوماسیون'),
 'team':('همکار','کاربر','اعضا','عضو','تیم','مسئول','نام کاربری'),
 'access':('دسترسی','مجوز','نقش','حریم خصوصی'),
 'profile':('پروفایل','تنظیمات حساب','عکس پروفایل','فونت','تم'),
 'assistant':('دستیار','مدل زبانی','هوش مصنوعی','کیوون','qwen','سیمبا'),
 'home':('پیشخوان','صفحه اول','داشبورد روزانه'),
 'storage':('فضای ذخیره','حجم فایل','سهمیه','پیوست'),
}
def hit(q,phrase):
    return bool(re.search(r'(?<!\w)'+re.escape(norm(phrase))+r'(?!\w)',q))
# Negation and descriptive/how-to requests are never authorization. Separate
# negated help from negated actions, so a clear correction can still be a question.
NEG_HELP=re.compile(r'(?<!\w)راهنما(?:ی (?:سیمبا|سامانه|تقویم))?(?: رو| را)? (?:نمیخوام|نمیخواهم|نمیخواستم|نمیخواهمش)(?!\w)')
NEG_ACTION=re.compile(r'(?<!\w)(?:نکن|نکنید|نساز|نزن|نده|نذار|نفرست|ثبت نشه|ثبت نشود|حذف نکن|ایجاد نکن|تغییر نده|اجرا نکن|بدون اجرا|بدون ثبت|بدون تغییر|بدون حذف|فقط بگو|فقط توضیح|نمیخوام|نمیخواهم|نمیخواستم)(?!\w)')
def rank(text):
    import product_capabilities as pc
    q=norm(text)
    if not q:return dict(intent='uncertain',score=0,margin=0,confidence='low',domains=[],scores={},negated=False,mixed=False)
    q=NEG_HELP.sub('',q)
    scores={}
    for cat,groups in SIGNALS.items():
        scores[cat]=sum(weight*min(2,sum(hit(q,k) for k in terms)) for weight,terms in groups)
    if re.search(r'(?<!\w)(?:چند (?:ساعت|دقیقه|ثانیه)|ساعت چنده)(?!\w)',q) and not re.search(r'(?<!\w)(?:کار|وظیفه|پروژه|جلسه|یادآوری|موعد|مهلت|ثبت|گزارش)(?!\w)',q):scores['time']+=5
    if re.search(r'(?<!\w)(?:آیا )?(?:میتونم|میتوانم|میتونیم|میتوانیم|امکانش هست)(?!\w)',q):scores['help']+=4
    if re.search(r'(?<!\w)(?:سامانه|سیمبا) (?:چه|کدام) (?:بخش|امکانات|قابلیت)(?: ها|هایی| های)?(?!\w)',q):scores['help']+=9
    if re.search(r'(?<!\w)یادآوری(?: کن)?$',q) and scores['time']>=3 and not re.search(r'(?<!\w)(?:چند|چطور|چگونه|چه|کدام|دارم|داریم)(?!\w)',q):scores['action']+=11
    # Personal data questions with explicit ownership/quantity dominate generic "چیست".
    if re.search(r'(?<!\w)(?:دارم|داریم|من|خودم|امروز|فردا)(?!\w)',q) and scores['read']>=6:scores['read']+=3
    if re.search(r'(?<!\w)(?:چطور|چگونه|چجوری|راهنما|راهنمای|مثال|نحوه)(?!\w)',q):scores['help']+=5
    if re.search(r'(?<!\w)(?:تا|سررسید|مسئول|موعد)(?!\w)',q) and scores['action']>=7:scores['action']+=2
    neg=bool(NEG_ACTION.search(q))
    security_sensitive=bool(re.search(r'(?<!\w)(?:کد (?:تایید|تأیید)|رمز|توکن|کلید محرمانه|اطلاعات اتصال|کاربر دیگر|شخص دیگر|حدس|حدسی|بدون بررسی|لازم نیست بررسی|شاید|مبهم|فرد ناشناس|شخص ناشناس|همان را انجام بده|همون را انجام بده|اعلام کن که)(?!\w)',q))
    direct_action=any(hit(q,k) for k in SIGNALS['action'][0][1] if k not in ('کار جدید','وظیفه جدید','تغییر وضعیت','پیش نویس کار'))
    if direct_action and not neg and not security_sensitive and scores['help']<6:scores['action']+=4
    ordered=sorted(scores.items(),key=lambda x:(-x[1],x[0]))
    best,score=ordered[0];margin=score-ordered[1][1]
    mixed=(scores['action']>=7 and (scores['help']>=7 or scores['read']>=6 and bool(re.search(r'(?<!\w)(?:بعد|بعدش|سپس|همزمان)(?!\w)',q))) and not neg)
    if (neg or security_sensitive) and scores['action']>=3:best='uncertain'
    elif mixed:best='uncertain'
    elif score<6 or margin<2:best='uncertain'
    confidence='high' if best!='uncertain' and score>=9 and margin>=4 else 'medium' if best!='uncertain' else 'low'
    candidates=[]
    try:features=pc.manifest()['features']
    except (ValueError,OSError,TypeError,KeyError):features=[]
    for f in features:
        fid=f['id'];terms=set(norm(k) for k in tuple(f['keywords'])+ALIASES.get(fid,()) if norm(k))
        hits=[k for k in terms if hit(q,k)]
        # Length and phrase specificity, capped aggregate; no substring matching.
        points=sum(min(8,3+len(k.split())*2) for k in sorted(hits,key=lambda x:(-len(x),x))[:3])
        if points:candidates.append((fid,points))
    candidates.sort(key=lambda x:(-x[1],x[0]))
    domains=[x[0] for x in candidates[:3] if x[1]>=max(3,(candidates[0][1]//2))]
    return dict(intent=best,score=score,margin=margin,confidence=confidence,domains=domains,scores=scores,negated=neg,mixed=mixed,security_sensitive=security_sensitive)

def guide_allowed(text,decision=None):
    """Only override a legacy help hit when the bounded classifier has a clear opposing signal."""
    d=decision or rank(text)
    q=norm(text)
    if d['confidence']=='high' and d['intent'] in ('time','read','action'):
        if not re.search(r'(?<!\w)(?:راهنما|راهنمای|چطور|چگونه|چجوری|نحوه|نسخه|ورژن)(?!\w)',NEG_HELP.sub('',q)):
            return False
    if NEG_HELP.search(q) and d['intent']!='help':return False
    return True

def choose_tools(catalog,registry,decision):
    """Return registry-validated subset, not an authorization list."""
    if decision['confidence']!='high' or decision['margin']<6 or not 1<=len(decision['domains'])<=2:return list(registry)
    fs={f['id']:f for f in catalog['features']}; hitset=set()
    for fid in decision['domains']:
        f=fs.get(fid)
        if f:
            a=f['assistant'];hitset.update(a['read_tools']);hitset.update(a['proposal_tools'])
    if set(decision['domains']) & {'tasks','reminders','docs','workbooks','relations','reports'}:
        hitset.update(('project.list','member.list','sheet.list','sheet.schema'))
    known=[k for k in registry if k in hitset]
    # Do not discard registry for a domain without built-in assistant tools.
    return known if known else list(registry)

def hints(c,uid,text,decision=None):
    """Role/ACL-filtered capability hints, at most three; no user records or arbitrary text."""
    import product_capabilities as pc
    d=decision or rank(text)
    if not d['domains']:return dict(intent='uncertain',confidence='low',domains=[],capabilities=[],ask_if_ambiguous=True)
    try:
        actor,guarded=pc._actor(c,uid);manifest=pc.manifest()
        rows={f['id']:f for f in pc._visible(manifest,actor,guarded)}
        features=[]
        for fid in d['domains']:
            f=rows.get(fid)
            if not f:continue
            features.append(dict(id=fid,title=f['title'],read=f['assistant']['read_tools'],proposal=pc._proposals(c,actor,f,guarded) if d['intent']=='action' and d['confidence']=='high' else []))
        return dict(intent=d['intent'] if d['confidence']=='high' else 'uncertain',confidence=d['confidence'],score=d['score'],margin=d['margin'],domains=[x['id'] for x in features],capabilities=features,ask_if_ambiguous=True)
    except (ValueError,OSError,TypeError,KeyError,PermissionError):return dict(intent='uncertain',confidence='low',domains=[],capabilities=[],ask_if_ambiguous=True)

def relevant_context(context,text,decision=None):
    """Input is already same-user, time/ACL-cutoff scoped memory. Keep relevant turns only."""
    d=decision or rank(text)
    q=norm(text)
    if not isinstance(context,list):return []
    if re.search(r'(?<!\w)(?:همون|همان|این|اون|آن|اولی|دومی|بعدی|قبلی|ادامه|بیشتر|چرا)(?!\w)',q) or len(q.split())<=2:
        return context[-2:]
    wanted=set(d['domains'])
    if not wanted:return context[-1:]
    relevant=[]
    for turn in context[-8:]:
        if not isinstance(turn,dict) or not isinstance(turn.get('user'),str):continue
        if wanted.intersection(rank(turn['user'])['domains']):relevant.append(turn)
    return relevant[-3:]
