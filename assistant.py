import re,datetime as dt
from difflib import SequenceMatcher
from zoneinfo import ZoneInfo
TZ=ZoneInfo('Asia/Tehran')
KEYS=[['گزارش پروژه‌ها'],['کارهای من','امروز','فردا'],['عقب‌افتاده','فوری‌ها','خلاصه'],['یادآوری‌ها','ثبت یادآوری'],['تاریخچه','اتصال ChatGPT','راهنما']]
def menu_keyboard():
    return {'keyboard':[[{'text':x} for x in row] for row in KEYS],'resize_keyboard':True,'is_persistent':True}
def markup(note,text='',task=None):
    m=re.search(r'تا ۱۰ دقیقه بفرستید «(تأیید [0-9]{6})» یا «انصراف»\.$',text)
    if m and text.startswith(('🤖 پاسخ دستیار\n📋 پیش‌نمایش عملیات','ایجاد برای خودم','اتمام •','شروع •','پیشنهاد یادآوری •')):
        code=m[1].split()[-1]
        return {'inline_keyboard':[[{'text':'✅ تأیید','callback_data':'confirm:'+code},{'text':'❌ انصراف','callback_data':'cancel:'+code}]]}
    if text.startswith('با فعال‌سازی،') and 'برای موافقت بنویسید' in text:return {'inline_keyboard':[[{'text':'فعال کردن GPT','callback_data':'enable'},{'text':'انصراف','callback_data':'cancel'}]]}

    if note:return {'inline_keyboard':[[{'text':'مشاهده در سیمبا','url':'https://simba.example.invalid/#'+('task='+task if task else 'alerts')}]]}
    if text.startswith(('حساب بله به سیمبا متصل شد.','منوی سیمبا •')):
        return menu_keyboard()
    return None
def callback_action(value):
    if not isinstance(value,str):return None
    if value=='cancel':return 'انصراف'
    m=re.fullmatch(r'cancel:([0-9]{6})',value)
    if m:return 'انصراف '+m[1]
    if value=='enable':return 'فعال کردن GPT'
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
    c.execute('INSERT INTO reminders(uid,text,ts) VALUES(%s,%s,%s)',(uid,title,int(when.timestamp())))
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
        prev=c.execute("SELECT text FROM events WHERE uid=%s AND side IN ('bale','web') AND ts>%s ORDER BY id DESC LIMIT 1 OFFSET 1",(uid,int(dt.datetime.now().timestamp())-900)).fetchone()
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
        return '\n'.join([x['title'],['برای انجام','در حال انجام'][x['state']],'اولویت '+['عادی','بالا','فوری'][x['level']],'مهلت '+(x['due'] or 'تعیین نشده'),x.get('body') or ''])[:3000]
    label=dict(all='کارهای باز من',later='پس‌فردا',next='فردا',today='امروز',hot='اولویت بالا و فوری',late='عقب‌افتاده',doing='در حال انجام')[k]
    if not tasks:return label+' • کاری ندارید.'
    if t in ('خلاصه','گزارش'):return f"{len(tasks)} کار باز • {sum(x['state']==1 for x in tasks)} در حال انجام • {sum(bool(x['due']) and x['due']<date for x in tasks)} عقب‌افتاده"
    lines=[f"{label} • {len(tasks)} مورد"]
    for i,x in enumerate(tasks[:15],1):lines.append(f"{i}. {x['title'][:140]}  {x['due'] or ''}")
    if len(tasks)>15:lines.append('۱۵ مورد اول • ادامه در سیمبا')
    return '\n'.join(lines+['برای جزئیات، شمارهٔ کار را بفرستید.'])
