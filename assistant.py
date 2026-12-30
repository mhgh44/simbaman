import user_access as ua
import re,datetime as dt
from difflib import SequenceMatcher
from zoneinfo import ZoneInfo
TZ=ZoneInfo('Asia/Tehran')
KEYS=[['گزارش پروژه‌ها'],['کارهای من','امروز','فردا'],['عقب‌افتاده','فوری‌ها','خلاصه'],['یادآوری‌ها','ثبت یادآوری'],['تاریخچه','راهنما']]
def menu_keyboard():
    return {'keyboard':[[{'text':x} for x in row] for row in KEYS],'resize_keyboard':True,'is_persistent':True}
def markup(note,text='',task=None):
    m=re.search(r'تا ۱۰ دقیقه بفرستید «(تأیید [0-9]{6})» یا «انصراف»\.$',text)
    if m and text.startswith(('🤖 پاسخ دستیار\n📋 پیش‌نمایش عملیات','ایجاد برای خودم','اتمام •','شروع •','پیشنهاد یادآوری •')):
        code=m[1].split()[-1]
        return {'inline_keyboard':[[{'text':'✅ تأیید','callback_data':'confirm:'+code},{'text':'❌ انصراف','callback_data':'cancel:'+code}]]}

    if note:return {'inline_keyboard':[[{'text':'مشاهده در سیمبا','url':'https://simba.example.invalid/#'+('task='+task if task else 'alerts')}]]}
    if text.startswith(('حساب بله به سیمبا متصل شد.','منوی سیمبا •')):
        return menu_keyboard()
    return None
def callback_action(value):
    if not isinstance(value,str):return None
    if value=='cancel':return 'انصراف'
    m=re.fullmatch(r'cancel:([0-9]{6})',value)
    if m:return 'انصراف '+m[1]
    m=re.fullmatch(r'confirm:([0-9]{6})',value)
    if m:return 'تأیید '+m[1]
    m=re.fullmatch(r'menu:([0-9]):([0-9])',value)
    if not m:return None
    i,j=map(int,m.groups())
    return KEYS[i][j] if i<len(KEYS) and j<len(KEYS[i]) else None
def norm(t):
    return ' '.join(t.translate(str.maketrans('يك‌۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک 01234567890123456789')).strip('؟!،. ').lower().split())
def schedule(c,uid,t):
    if not re.match(r'^(?:لطفا )?(?:یادم (?:بنداز|بینداز)|یادآوری(?: کن)?|ثبت یادآوری|یاد آوری کن)\b',t):return
    s=re.sub(r'^(?:لطفا )?(?:یادم (?:بنداز|بینداز)|یادآوری(?: کن)?|ثبت یادآوری|یاد آوری کن) *','',t)
    now=dt.datetime.now(TZ)
    m=re.fullmatch(r'(?:(?:تا|بعد از) )?([0-9]{1,5})(?: (دقیقه|ساعت|روز)(?: (?:بعد|دیگه|دیگر))?)? (.+)',s)
    clock=re.fullmatch(r'(امروز|فردا|پس فردا) ساعت ([0-9]{1,2})(?::([0-9]{2}))?(?: (صبح|شب|عصر))? (.+)',s)
    if m and 0<int(m[1])<=99999:
        when=now+dt.timedelta(minutes=int(m[1])*{'روز':1440,'ساعت':60}.get(m[2],1))
        title=m[3]
    elif clock:
        day,h,minute,ap,title=clock.groups()
        h=int(h);minute=int(minute or 0)
        if h>23 or minute>59 or (ap and not 1<=h<=12):return 'زمان نامعتبر است. ساعت را مثل ۱۸:۳۰ بنویسید.'
        if ap:h=h%12+(12 if ap!='صبح' else 0)
        when=now.replace(hour=h,minute=minute,second=0)+dt.timedelta(days=['امروز','فردا','پس فردا'].index(day))
        if when<=now:return 'این ساعت گذشته است. یک زمان آینده انتخاب کنید.'
    else:return 'مثلاً بنویسید «یادم بنداز فردا ساعت ۹ جلسه» یا «یادآوری ۲۰ دقیقه دیگر تماس»'
    if len(title)>500:return 'متن یادآوری را کوتاه‌تر کنید.'
    rid=c.execute('INSERT INTO reminders(uid,text,ts) VALUES(%s,%s,%s) RETURNING id',(uid,title,int(when.timestamp()))).fetchone()['id']
    import personal_notice as pn
    pn.reminder(c,uid,rid,actor=uid)
    return 'یادآوری ثبت شد • '+title+' • '+when.strftime('%Y-%m-%d ساعت %H:%M')+' به وقت تهران'
def query(t):
    if t in ('/tasks','کارهای من','وظایف من','کارام','خلاصه','گزارش','چه کارهایی دارم','کارام چیه'):return 'all'
    for k,phrases in [('later',['پس فردا','پسفردا']),('next',['فردا']),('today',['امروز','/today']),('late',['عقب افتاده','عقب افتاد','تاخیر','گذشته','عقب مونده','معوق']),('hot',['فوری','اولویت بالا','مهم']),('doing',['در حال انجام','در دست اقدام']),('all',['کارهای من','کارام','کار دارم','وظایفم','وظیفه دارم'])]:
        if any(p in t for p in phrases):return k
    if len(t)<24:
        score,k=max((SequenceMatcher(None,t,w).ratio(),key) for w,key in [('امروز','today'),('کارهای من','all'),('عقب افتاده','late'),('فردا','next'),('فوری ها','hot')])
        if score>=.83:return k
def answer(c,uid,t,tasks):
    result=schedule(c,uid,t)
    if result:return result
    detail=re.fullmatch(r'(?:جزئیات |شماره )?(اولی|دومی|سومی|[0-9]{1,3})(?: چی)?',t)
    if detail:
        prev=c.execute("SELECT e.text FROM events e WHERE e.uid=%s AND e.side IN ('bale','web') AND e.ts>%s AND "+ua.EVENT_CONTEXT_SQL+" ORDER BY e.id DESC LIMIT 1 OFFSET 1",(uid,int(dt.datetime.now().timestamp())-900)).fetchone()
        t=norm(prev['text']) if prev else ''
    k=query(t)
    if not k:return 'برای شروع «کارهای من» را بزنید یا بپرسید «فردا چه کاری دارم؟»\nبرای یادآوری بنویسید «یادم بنداز فردا ساعت ۹ گزارش».\nبرای مرور گفتگو «تاریخچه» را بزنید.'
    today=dt.datetime.now(TZ).date()
    date=(today+dt.timedelta(days={'next':1,'later':2}.get(k,0))).isoformat()
    tasks=sorted((x for x in tasks if k=='all' or (k=='hot' and x['level']>=1) or (k=='doing' and x['state']==1) or (k=='late' and x['due'] and x['due']<date) or (k in ('today','next','later') and x['due']==date)),key=lambda x:(x['due'] or '9999',-x['level']))
    if detail:
        i={'اولی':1,'دومی':2,'سومی':3}.get(detail[1]) or int(detail[1])
        if not 1<=i<=len(tasks):return 'این شماره در فهرست فعلی نیست.'
        x=tasks[i-1]
        status=['برای انجام','در حال انجام','انجام شده'][x['state']]
        # Read the authenticated user's own task metadata, never another scope.
        try:
            import task_core
            meta=task_core.get(c,{'id':uid},task_id=x['id'])['tasks']
            if meta:status=meta[0].get('status_label') or status
        except (ValueError,PermissionError):pass
        return '\n'.join([x['title'],status,'اولویت '+['عادی','بالا','فوری'][x['level']],'مهلت '+(x['due'] or 'تعیین نشده'),x.get('body') or ''])[:3000]
    label=dict(all='کارهای باز من',later='پس‌فردا',next='فردا',today='امروز',hot='اولویت بالا و فوری',late='عقب‌افتاده',doing='در حال انجام')[k]
    if not tasks:return label+' • کاری ندارید.'
    if t in ('خلاصه','گزارش'):return f"{len(tasks)} کار باز • {sum(x['state']==1 for x in tasks)} در حال انجام • {sum(bool(x['due']) and x['due']<date for x in tasks)} عقب‌افتاده"
    lines=[f"{label} • {len(tasks)} مورد"]
    for i,x in enumerate(tasks[:15],1):lines.append(f"{i}. {x['title'][:140]}  {x['due'] or ''}")
    if len(tasks)>15:lines.append('۱۵ مورد اول • ادامه در سیمبا')
    return '\n'.join(lines+['برای جزئیات، شمارهٔ کار را بفرستید.'])

CAPABILITY_HELP=(
    'سیمبا برای مدیریت کارهای فردی و تیمی است:\n'
    '• ثبت و پیگیری کارها، مسئول، مهلت و وضعیت\n'
    '• مدیریت پروژه‌ها و مشاهده تقویم و گزارش پیشرفت\n'
    '• ثبت یادآوری شخصی یا پروژه‌ای\n'
    '• نگهداری اسناد و ساخت کاربرگ برای اطلاعات و جدول‌ها\n'
    '• جست‌وجو در اطلاعات مجاز تیم\n'
    'امکانات قابل مشاهده و تغییر هر کاربر به نقش و دسترسی او بستگی دارد. '
    'تغییرات پیشنهادی دستیار پس از تأیید شما انجام می‌شوند.'
)

def capability_question(q):
    # General, read-only help. Anchor complete utterances; do not capture
    # actual task-list questions, task creation, or text mentioning a command.
    # A short greeting or "دوستان" sometimes appears in Vosk transcripts.
    q=re.sub(r'^(?:(?:سلام(?: و وقت بخیر)?|درود|دوستان(?: عزیز)?|الان|حالا|لطفا|لطفاً)[ ،,:]+)+','',q)
    subject=r'(?:این سامانه|سامانه(?: سیمبا)?|سیمبا|این برنامه|برنامه سیمبا)'
    scope=r'(?:با|در|داخل|تو|توی) '+subject
    what=r'(?:چه کار(?:ها|هایی| هایی|ایی| ایی|ی)?|چی کار|چیکار)'
    modal=r'(?:می ?ش(?:ه|ود)|می ?توان(?:م|یم|د)?|می ?تون(?:م|یم|ه))'
    action=r'(?:انجام (?:داد|دهیم|بدیم|بدم|دهم|بدهد|بده)|کرد|کنیم|کنم|کنه)'
    sections=r'(?:بخش|ماژول|منو)(?: ?ها(?:یی|ی)?)?'
    patterns=(
        rf'(?:{subject} )?(?:چه|کدام) {sections}(?: (?:در|داخل|تو|توی) {subject})? (?:داری|داریم|دارد|داره|هست|هستند|هستن|وجود داره|وجود دارد)',
        rf'{sections} {subject} (?:چیه|چیست|چیا(?: هستن| هستند)?|چه هستند|کدامند|کدومان)',
        rf'(?:{scope} )?{what} (?:{scope} )?{modal} (?:{scope} )?{action}(?: {scope})?',
        rf'{subject} {what} {modal} {action}',
        rf'(?:{subject} )?چه (?:چیز(?:هایی| هایی)?|امکاناتی|قابلیت(?:هایی| هایی))(?: (?:تو|توی|داخل|در|با) {subject})? (?:داری|داریم|دارد|داره|هست|وجود دارد|وجود داره)',
        rf'(?:امکانات|قابلیت(?:های| های)|کاربرد) {subject}(?: چیه| چیست)?',
        rf'(?:چطور|چگونه) (?:از )?{subject} (?:استفاده (?:کنم|کنیم|کنیم|کرد)|کار می ?کن(?:د|ه))',
        rf'راهنما(?:ی {subject})?'
    )
    return any(re.fullmatch(pattern,q) for pattern in patterns)

def local_intent(text,now=None):
    raw=' '.join(str(text).strip().split())
    # Strip only the displayed transcript label, never a claimed sender identity.
    raw=re.sub(r'^(?:🎙️? *)?متن ویس شما *: *','',raw)
    q=re.sub(r'^سلام(?: و وقت بخیر)? ','',norm(raw))
    # Vosk sometimes merges «چه شیت‌هایی» into «چشید هایی»; only repair the explicit list question.
    q=re.sub(r'^(?:چشید|چشیت|چه شید) ?هایی(?= (?:داخل|تو|توی|در) (?:سامانه|سیمبا) (?:داریم|داری|دارم|هست))','چه شیت هایی',q)
    now=now or dt.datetime.now(TZ)
    def reply(t):return ('chat.reply',{'text':t})
    from calendar_tools import answer as calendar_answer
    calendar_result=calendar_answer(raw,now)
    if calendar_result is not None:return reply(calendar_result)
    if q in ('سلام','درود','سلام خوبی','وقت بخیر'):return reply('سلام {{user_name}}! درباره کارها، پروژه‌ها و یادآوری‌ها از من بپرسید.')
    if capability_question(q):return ('system.capabilities',{})
    if re.fullmatch(r'(?:امروز )?(?:چندمه|چندم است|تاریخ چنده|تاریخ امروز چیه|تاریخ امروز چیست|چه روزیه|چه روزی است)',q):
        import flow
        return reply('امروز '+flow.display_date(now.date().isoformat())+' است.')
    if re.fullmatch(r'(?:الان )?ساعت (?:چنده|چند است|چند شده|چیست)',q):return reply('ساعت '+now.strftime('%H:%M')+' به وقت تهران است.')
    if re.fullmatch(r'(?:چه|کدام) (?:جدول(?:ها| هایی|هایی)?|جداول|شیت(?:ها|هایی| ها| هایی)?|کاربرگ(?: ها| هایی)?)(?: (?:تو|توی|داخل|در) (?:سامانه|سیمبا))? (?:داری|داریم|دارم|هست|وجود دارد|وجود داره)|(?:فهرست|لیست) (?:کاربرگ ها|شیت ها|جداول)',q):return ('workbook.list',{})
    if q in ('گزارش پروژه ها','گزارش پروژه','پروژه های من','وضعیت پروژه هام','وضعیت پروژه های من'):return ('project.summary',{})
    if q in ('یادآوری ها','یادآوری های من','/reminders','چه یادآوری هایی دارم','یادآوری هام چیه'):return ('reminder.list',{})
    if q in ('کارهای من','وظایف من','کارام','امروز','فردا','عقب افتاده','فوری ها','در حال انجام','کارام چیه','چه کارهایی دارم','/tasks','/today') or (re.search(r'(?:چه|کدام|چند|چیه|دارم)',q) and re.search(r'(?:کار|وظیف)',q) and not re.search(r'(?:ثبت|بساز|ایجاد|تعریف|ویرایش|حذف|تنظیم|بده|بگذار|بذار|اضافه|شروع کن|تمام کن)',q)):
        k=query(q)
        if k in ('all','today','next','late','hot','doing'):return ('task.list',{'filter':k})
    if re.match(r'^(?:لطفا )?(?:یادم (?:بنداز|بینداز)|یادآوری(?: کن)?|ثبت یادآوری|یاد آوری کن)\b',q):
        z=re.sub(r'^(?:لطفاً? )?(?:یادم (?:بنداز|بینداز)|یادآوری(?: کن)?|ثبت یادآوری|یاد آوری کن) *','',raw)
        t=norm(z);words={'یک':'1','دو':'2','سه':'3','چهار':'4','پنج':'5','شش':'6','هفت':'7','هشت':'8','نه':'9','ده':'10','یازده':'11','دوازده':'12'}
        t=re.sub(r'(?<=ساعت )\b(?:'+'|'.join(words)+r')\b',lambda m:words[m[0]],t)
        t=re.sub(r'^('+'|'.join(words)+r')(?= (?:دقیقه|ساعت|روز))',lambda m:words[m[0]],t)
        m=re.fullmatch(r'(?:(?:تا|بعد از) )?(\d{1,5}) (دقیقه|ساعت|روز)(?: (?:بعد|دیگه|دیگر))? (.+)',t)
        clock=re.fullmatch(r'(امروز|فردا|پس فردا) ساعت (\d{1,2})(?::(\d{2}))?(?: (صبح|شب|عصر))? (.+)',t)
        if m and int(m[1])>0:
            when=now+dt.timedelta(minutes=int(m[1])*{'دقیقه':1,'ساعت':60,'روز':1440}[m[2]])
            title=' '.join(z.split()[-len(m[3].split()):])
        elif clock:
            day,h,minute,ap,desc=clock.groups();h=int(h);minute=int(minute or 0)
            if h>23 or minute>59 or (ap and not 1<=h<=12):return reply('زمان نامعتبر است؛ ساعت را مثل ۱۸:۳۰ بنویسید.')
            if ap:h=h%12+(12 if ap!='صبح' else 0)
            when=now.replace(hour=h,minute=minute,second=0,microsecond=0)+dt.timedelta(days=['امروز','فردا','پس فردا'].index(day))
            title=' '.join(z.split()[-len(desc.split()):])
        else:return None
        if not now<when<=now+dt.timedelta(days=366):return reply('زمان یادآوری باید در آینده باشد.')
        return ('reminder.create',dict(title=title,when=when.isoformat()))
    m=re.fullmatch(r'(?:لطفاً? )?(?:کار جدید(?:ی)?|وظیفه(?: جدید)?) با عنوان (.+?)(?: برای (امروز|فردا|پس‌فردا|پس فردا))?(?: (?:بساز|ثبت کن|ایجاد کن|تعریف کن))?',raw)
    if m and not re.search(r'(?:ساعت|مسئول|پروژه|ارجاع|برای (?!امروز|فردا|پس.?فردا))',m[1]):
        due=(now.date()+dt.timedelta(days={'امروز':0,'فردا':1,'پس‌فردا':2,'پس فردا':2}[m[2]])).isoformat() if m[2] else ''
        return ('task.create',dict(title=m[1].strip(),due=due))
    m=re.fullmatch(r'(?:کار|وظیفه) (.+?) را (شروع کن|تمام کن|انجام شده کن|تکمیل کن)',raw)
    if m:return ('task.start' if m[2]=='شروع کن' else 'task.done',dict(title=m[1].strip()))
    return None
