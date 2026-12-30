"""Deterministic, read-only civil calendar arithmetic for Simba.

No model calls, eval, network access, user data or mutation. All dates are
validated using the existing Jalali break-table implementation. Events are
versioned data with fixed-date or weekday recurrence rules, not question rules.
"""
from __future__ import annotations

import calendar
import datetime as dt
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo
from workbook_types import jalali_to_gregorian, gregorian_to_jalali

TZ = ZoneInfo("Asia/Tehran")
UTC = dt.timezone.utc
JMONTHS = ("فروردین","اردیبهشت","خرداد","تیر","مرداد","شهریور","مهر","آبان","آذر","دی","بهمن","اسفند")
GMONTHS = ("ژانویه","فوریه","مارس","آوریل","مه","ژوئن","ژوئیه","اوت","سپتامبر","اکتبر","نوامبر","دسامبر")
WEEKDAYS = ("دوشنبه","سه‌شنبه","چهارشنبه","پنجشنبه","جمعه","شنبه","یکشنبه")
_FARSI = str.maketrans("0123456789","۰۱۲۳۴۵۶۷۸۹")
MAX_DAYS = 36500
MAX_TEXT = 1000
class CalendarError(ValueError):
    pass

def norm(text):
    if not isinstance(text,str):
        raise CalendarError("متن تاریخ معتبر نیست.")
    # Keep date separators and signed UTC offsets; remove only conversational punctuation.
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩يك", "01234567890123456789یک"))
    text = re.sub(r"[\u064b-\u065f\u0670]", "", text).replace("\u200c"," ").replace("\u200f"," ").replace("\u200e"," ")
    text = re.sub(r"[؟?!،,؛]+", " ", text.lower()).replace("٫",":")
    return " ".join(text.strip(" .").split())

def fa(value):
    return str(value).translate(_FARSI)

def now_tehran(now=None):
    if now is None:
        return dt.datetime.now(TZ)
    if not isinstance(now,dt.datetime):
        raise CalendarError("زمان مرجع معتبر نیست.")
    if now.tzinfo is None:
        return now.replace(tzinfo=TZ)
    return now.astimezone(TZ)

def jparts(d):
    try:
        return tuple(map(int,gregorian_to_jalali(d).split("-")))
    except (ValueError,TypeError,OverflowError):
        raise CalendarError("این تاریخ خارج از محدودهٔ پشتیبانی تقویم شمسی است.") from None

def make_date(y,m,d,cal):
    try:
        x=jalali_to_gregorian(y,m,d) if cal=="jalali" else dt.date(y,m,d)
        jparts(x)
        return x
    except CalendarError:
        raise
    except (ValueError,TypeError,OverflowError):
        raise CalendarError("تاریخ معتبر نیست؛ سال، ماه و روز را بررسی کنید.") from None

def parts(d,cal):
    return jparts(d) if cal=="jalali" else (d.year,d.month,d.day)

def month_len(y,m,cal):
    if not 1<=m<=12:
        raise CalendarError("ماه معتبر نیست.")
    if cal=="gregorian":
        try:return calendar.monthrange(y,m)[1]
        except (ValueError,OverflowError):raise CalendarError("سال معتبر نیست.") from None
    if m<=6:return 31
    if m<=11:return 30
    return (make_date(y+1,1,1,cal)-make_date(y,12,1,cal)).days

def describe_day(d):
    y,m,day=jparts(d)
    return f"{WEEKDAYS[d.weekday()]} {fa(day)} {JMONTHS[m-1]} {fa(y)} (میلادی: {d.isoformat()})"

def clock_text(moment):
    return moment.astimezone(TZ).strftime("%H:%M")

def describe_ref(ref):
    result=describe_day(ref.day)
    if ref.moment is not None:
        result += "، ساعت "+fa(clock_text(ref.moment))+" به وقت تهران"
    if ref.label:
        result = ref.label+"؛ "+result
    return result

@dataclass(frozen=True)
class DateRef:
    day: dt.date
    moment: dt.datetime|None = None
    label: str = ""
    note: str = ""
    calendar: str = "jalali"
    event: bool = False

_SMALL = {"صفر":0,"یک":1,"یه":1,"دو":2,"سه":3,"چهار":4,"پنج":5,"شش":6,"هفت":7,"هشت":8,"نه":9,"ده":10,"یازده":11,"دوازده":12,"سیزده":13,"چهارده":14,"پانزده":15,"شانزده":16,"هفده":17,"هجده":18,"نوزده":19,"بیست":20,"سی":30,"چهل":40,"پنجاه":50,"شصت":60,"هفتاد":70,"هشتاد":80,"نود":90,"صد":100,"یکصد":100,"دویست":200,"سیصد":300,"چهارصد":400,"پانصد":500,"ششصد":600,"هفتصد":700,"هشتصد":800,"نهصد":900}
def integer(value,cap=MAX_DAYS):
    s=norm(str(value))
    if re.fullmatch(r"[0-9]{1,6}",s):
        n=int(s)
    else:
        tokens=s.split()
        if not tokens or len(tokens)>9 or tokens[0]=="و" or tokens[-1]=="و":
            raise CalendarError("عدد را روشن و به‌صورت صحیح بفرستید.")
        total=cur=0; prev=None; thousands=False; last_value=None
        for word in tokens:
            if word=="و":
                if prev=="و":raise CalendarError("عدد معتبر نیست.")
                prev=word;continue
            if word=="هزار":
                if thousands:raise CalendarError("عدد معتبر نیست.")
                if prev=='و':raise CalendarError('عدد معتبر نیست.')
                total+=(cur or 1)*1000;cur=0;thousands=True;prev=word;last_value=None;continue
            if word not in _SMALL:raise CalendarError("عدد را روشن و به‌صورت صحیح بفرستید.")
            value=_SMALL[word]
            if prev is not None and prev!='و' or last_value is not None and value>=last_value:raise CalendarError('عدد را روشن و به‌صورت صحیح بفرستید.')
            cur+=value;last_value=value;prev=word
        n=total+cur
    if not 0<=n<=cap:raise CalendarError("بازهٔ عددی بیش از محدودهٔ پشتیبانی است.")
    return n

_MONTHS = {norm(x):("jalali",i+1) for i,x in enumerate(JMONTHS)}
for i,x in enumerate(GMONTHS):
    _MONTHS[norm(x)]=("gregorian",i+1)
for x,i in {"ژانوری":1,"ژانوریه":1,"فوریوری":2,"اپریل":4,"آپریل":4,"می":5,"ژوین":6,"جون":6,"ژوییه":7,"جولای":7,"ژولای":7,"آگوست":8,"اگست":8,"اوت":8,"january":1,"february":2,"march":3,"april":4,"may":5,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12}.items():
    _MONTHS[norm(x)]=("gregorian",i)
_MONTH_RE="|".join(re.escape(x) for x in sorted(_MONTHS,key=len,reverse=True))
_WEEK = {norm(x):i for i,x in enumerate(WEEKDAYS)}
_WEEK.update({"یک شنبه":6,"دو شنبه":0,"سه شنبه":1,"چهار شنبه":2,"پنج شنبه":3})
_WEEK_RE="|".join(re.escape(x) for x in sorted(_WEEK,key=len,reverse=True))
_YEAR_REL={"امسال":0,"سال جاری":0,"سال فعلی":0,"سال آینده":1,"سال بعد":1,"سال بعدی":1,"پارسال":-1,"سال قبل":-1,"سال گذشته":-1}
_CAL_WORDS={"شمسی":"jalali","خورشیدی":"jalali","هجری شمسی":"jalali","میلادی":"gregorian","gregorian":"gregorian","jalali":"jalali"}
_CAL_RE="|".join(re.escape(x) for x in sorted(_CAL_WORDS,key=len,reverse=True))

def explicit_calendar(s,default=None):
    # A calendar marker may appear at either end; never reinterpret an explicit marker.
    a=re.match(r"^(?:(?:تاریخ|تقویم) )?("+_CAL_RE+r")\s+",s)
    b=re.search(r"\s+("+_CAL_RE+r")$",s)
    if a and b and _CAL_WORDS[a[1]]!=_CAL_WORDS[b[1]]:
        raise CalendarError("تقویم شمسی یا میلادی را یک‌بار و روشن مشخص کنید.")
    if a and b:return s[a.end():b.start()],_CAL_WORDS[a[1]]
    if a:return s[a.end():],_CAL_WORDS[a[1]]
    if b:return s[:b.start()],_CAL_WORDS[b[1]]
    if s.startswith("j:"):return s[2:],"jalali"
    if s.startswith("g:"):return s[2:],"gregorian"
    return s,default

def infer_calendar(year,explicit=None):
    if explicit:return explicit
    if 1200<=year<1700:return "jalali"
    if 1700<=year<=3796:return "gregorian"
    raise CalendarError("این سال می‌تواند شمسی یا میلادی باشد؛ نوع تقویم را مشخص کنید.")

def year_for(value,cal,today,required=True):
    s=norm(str(value or ""))
    if s in _YEAR_REL:return parts(today,cal)[0]+_YEAR_REL[s]
    if re.fullmatch(r"(?:سال )?[0-9]{4}",s):
        return int(s.replace("سال ",""))
    if not s and not required:return parts(today,cal)[0]
    raise CalendarError("سال را هم مشخص کنید؛ مثلاً ۸ دی ۱۴۰۵.")

def move_month(d,amount,cal):
    y,m,day=parts(d,cal);y,m0=divmod(y*12+m-1+amount,12);m=m0+1
    max_day=month_len(y,m,cal);new_day=min(day,max_day)
    return make_date(y,m,new_day,cal),("روز مشابه در ماه مقصد وجود ندارد؛ آخرین روز ماه در نظر گرفته شد." if new_day!=day else "")

def make_local(day,h,minute,second=0,zone=TZ):
    if not 0<=h<=23 or not 0<=minute<=59 or not 0<=second<=59:
        raise CalendarError("ساعت معتبر نیست؛ از قالب ۲۴ساعته مانند ۱۸:۳۰ استفاده کنید.")
    naive=dt.datetime.combine(day,dt.time(h,minute,second))
    a=naive.replace(tzinfo=zone,fold=0);b=naive.replace(tzinfo=zone,fold=1)
    if a.astimezone(UTC).astimezone(zone).replace(tzinfo=None)!=naive:
        raise CalendarError("این ساعت محلی در تاریخ انتخاب‌شده وجود ندارد؛ ساعت دیگری مشخص کنید.")
    if a.utcoffset()!=b.utcoffset():
        raise CalendarError("این ساعت محلی مبهم است؛ اختلاف ساعت با UTC را مشخص کنید.")
    return a

def read_clock(s):
    s=norm(s);zone=TZ
    z=re.search(r"(?:\s+به وقت (تهران|ایران|utc|gmt)|\s+(utc|gmt)|\s+([+-][0-9]{2}:[0-9]{2}))$",s)
    if z:
        mark=z[1] or z[2] or z[3];s=s[:z.start()].strip()
        if mark in ("utc","gmt"):zone=UTC
        elif mark and mark[0] in "+-":
            sign=-1 if mark[0]=="-" else 1;hh,mm=map(int,mark[1:].split(":"))
            if hh>14 or mm>59 or hh==14 and mm:raise CalendarError("اختلاف ساعت با UTC معتبر نیست.")
            zone=dt.timezone(dt.timedelta(minutes=sign*(hh*60+mm)))
    ap=re.search(r"\s+(صبح|قبل از ظهر|ظهر|بعد از ظهر|بعدازظهر|عصر|شب)$",s)
    if ap:s=s[:ap.start()].strip()
    if re.search(r"\s+و نیم$",s):hour=integer(s[:-len(" و نیم")],23);minute=30
    elif re.search(r"\s+و ربع$",s):hour=integer(s[:-len(" و ربع")],23);minute=15
    else:
        m=re.fullmatch(r"([0-9]{1,2})(?::([0-9]{2})(?::([0-9]{2}))?)?",s)
        if m:hour=int(m[1]);minute=int(m[2] or 0);second=int(m[3] or 0)
        else:
            m=re.fullmatch(r"(.+?) و (.+?) دقیقه",s)
            if m:hour=integer(m[1],23);minute=integer(m[2],59)
            else:hour=integer(s,23);minute=0
    second=locals().get("second",0)
    if ap:
        if not 1<=hour<=12:raise CalendarError("برای صبح یا عصر، ساعت بین ۱ تا ۱۲ باشد.")
        hour=hour%12+(12 if ap[1] in ("ظهر","بعد از ظهر","بعدازظهر","عصر","شب") and not (hour==12 and ap[1]=="شب") else 0)
    if not 0<=hour<=23 or not 0<=minute<=59 or not 0<=second<=59:
        raise CalendarError("ساعت معتبر نیست؛ مانند ۰۹:۳۰ یا ۱۸:۳۰ بنویسید.")
    return hour,minute,second,zone

@lru_cache(maxsize=1)
def event_data():
    path=Path(__file__).with_name("calendar_events.json")
    try:
        if path.stat().st_size>64000:raise ValueError("registry size")
        data=json.loads(path.read_text(encoding="utf-8"))
        if data.get("version")!=1 or not isinstance(data.get("events"),list) or len(data["events"])>200:raise ValueError("registry schema")
        seen=set();rows=[]
        for x in data["events"]:
            ident=x["id"];cal=x["calendar"];rule=x["rule"];aliases=x["aliases"]
            if not isinstance(ident,str) or not re.fullmatch(r"[a-z0-9_]{1,80}",ident) or ident in seen or cal not in ("jalali","gregorian") or not isinstance(x["label"],str) or not isinstance(aliases,list) or not aliases or len(aliases)>40:raise ValueError("registry item")
            seen.add(ident)
            if rule.get("kind")=="fixed":
                if type(rule.get("month")) is not int or type(rule.get("day")) is not int or not 1<=rule["month"]<=12 or not 1<=rule["day"]<=31:raise ValueError("registry date")
            elif rule.get("kind")=="weekday_before_year_end":
                if type(rule.get("weekday")) is not int or not 0<=rule["weekday"]<=6 or type(rule.get("offset_days")) is not int or not -6<=rule["offset_days"]<=0:raise ValueError("registry weekday")
            else:raise ValueError("registry rule")
            for alias in aliases:
                if not isinstance(alias,str) or not alias.strip() or len(alias)>120:raise ValueError("registry alias")
                rows.append((norm(alias),x))
        specials=[]
        for key in ("ambiguous","variable"):
            for x in data.get(key,[]):
                if not isinstance(x.get("message"),str) or not isinstance(x.get("aliases"),list):raise ValueError("registry special")
                for a in x["aliases"]:specials.append((norm(a),x["message"]))
        return sorted(rows,key=lambda x:len(x[0]),reverse=True),sorted(specials,key=lambda x:len(x[0]),reverse=True)
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return [],[]

def event_occurrence(event,y):
    cal=event["calendar"];rule=event["rule"]
    if rule["kind"]=="fixed":return make_date(y,rule["month"],rule["day"],cal)
    last=make_date(y+1,1,1,cal)-dt.timedelta(days=1)
    day=last-dt.timedelta(days=(last.weekday()-rule["weekday"])%7)+dt.timedelta(days=rule["offset_days"])
    if parts(day,cal)[0]!=y:raise CalendarError("قاعدهٔ رویداد خارج از سال است.")
    return day

def event_qualifier(s,alias):
    if s==alias:return ""
    q=None
    if s.startswith(alias+" "):q=s[len(alias)+1:]
    elif s.endswith(" "+alias):q=s[:-len(alias)-1]
    if q is None:return None
    if q in _YEAR_REL or q in ("بعدی","آینده","قبلی","گذشته") or re.fullmatch(r"(?:سال )?[0-9]{4}",q):return q
    return None

def event_ref(s,today,default_next=True,default_past=False):
    events,specials=event_data()
    # Longest exact/qualified alias wins; overlapping short aliases never capture unrelated prose.
    matches=[]
    for alias,event in events:
        q=event_qualifier(s,alias)
        if q is not None:matches.append((alias,event,q))
    for alias,message in specials:
        if event_qualifier(s,alias) is not None and not any(len(a)>len(alias) for a,_,_ in matches):
            raise CalendarError(message)
    if not matches:return None
    top=max(len(x[0]) for x in matches);matches=[x for x in matches if len(x[0])==top]
    ids={x[1]["id"] for x in matches}
    if len(ids)>1:raise CalendarError("نام رویداد چند معنا دارد؛ دقیق‌تر مشخص کنید.")
    alias,event,q=matches[0];cal=event["calendar"];y=parts(today,cal)[0]
    if q in _YEAR_REL or re.fullmatch(r"(?:سال )?[0-9]{4}",q or ""):
        year=year_for(q,cal,today)
        try:d=event_occurrence(event,year)
        except CalendarError:raise CalendarError("این رویداد در سال مشخص‌شده تاریخ معتبر ندارد.") from None
    else:
        previous=q in ("قبلی","گذشته") or (not q and default_past)
        step=-1 if previous else 1
        for i in range(12):
            try:d=event_occurrence(event,y+i*step)
            except CalendarError:continue
            if (previous and d<=today) or (not previous and d>=today):break
            if not default_next and not default_past and not q:break
        else:raise CalendarError("تاریخ این رویداد در محدودهٔ محاسبه یافت نشد.")
    return DateRef(d,label=event["label"],calendar=cal,event=True)
def parse_base(s,now,*,upcoming=False,past=False,depth=0,explicit=None):
    if depth>2:raise CalendarError("عبارت تاریخ بیش از حد پیچیده است.")
    raw=norm(s);today=now.date()
    event=event_ref(raw,today,default_next=upcoming,default_past=past)
    if event:return event
    s,cal=explicit_calendar(raw,explicit)
    if not s:raise CalendarError("تاریخ مقصد را مشخص کنید.")
    if s in ("الان","اکنون","همین الان"):
        return DateRef(today,now,calendar=cal or "jalali")
    simple={"امروز":0,"فردا":1,"پس فردا":2,"پسفردا":2,"دیروز":-1,"پریروز":-2,"پارس دیروز":-2}
    if s in simple:return DateRef(today+dt.timedelta(days=simple[s]),calendar=cal or "jalali")
    # Repeatable event names/aliases are resolved by the registry, not utterance rules.
    event=event_ref(s,today,default_next=upcoming,default_past=past)
    if event:
        if cal and event.calendar!=cal:raise CalendarError("تقویم مشخص‌شده با تقویم رویداد یکسان نیست.")
        return event
    m=re.fullmatch(r"("+_WEEK_RE+r")(?: (این هفته|آینده|بعدی|بعد|قبلی|گذشته|قبل))?",s)
    if m:
        weekday=_WEEK[m[1]];which=m[2] or ""
        if which=="این هفته":d=today-dt.timedelta(days=(today.weekday()+2)%7)+dt.timedelta(days=(weekday+2)%7)
        elif which in ("قبلی","گذشته","قبل"):d=today-dt.timedelta(days=(today.weekday()-weekday)%7 or 7)
        else:d=today+dt.timedelta(days=(weekday-today.weekday())%7 or (7 if which else 0))
        return DateRef(d,calendar=cal or "jalali")
    m=re.fullmatch(r"(?:اول|ابتدا|ابتدای|شروع|آغاز|آخر|آخرین روز|پایان|انتهای) (?:این )?(?:ماه|سال|هفته)(?: (?:جاری|فعلی|آینده|بعد|بعدی|گذشته|قبل|پیش))?",s)
    if m:
        end=bool(re.match(r"^(?:آخر|پایان|انتهای)",s));unit=re.search(r"\b(ماه|سال|هفته)\b",s)[1]
        step=1 if re.search(r"\b(?:آینده|بعد|بعدی)$",s) else -1 if re.search(r"\b(?:گذشته|قبل|پیش)$",s) else 0
        cal=cal or "jalali"
        if unit=="هفته":
            d=today-dt.timedelta(days=(today.weekday()+2)%7)+dt.timedelta(days=step*7+(6 if end else 0))
        else:
            y,mo,_=parts(today,cal)
            if unit=="سال":
                y+=step;d=make_date(y+1,1,1,cal)-dt.timedelta(days=1) if end else make_date(y,1,1,cal)
            else:
                y,mo0=divmod(y*12+mo-1+step,12);mo=mo0+1
                d=make_date(y,mo,month_len(y,mo,cal) if end else 1,cal)
        return DateRef(d,calendar=cal,label=("پایان " if end else "آغاز ")+unit+(" آینده" if step==1 else " گذشته" if step==-1 else " جاری"))
    # Relative quantities, optionally relative to another explicitly parsed date.
    m=re.fullmatch(r"(.+?) (روز|هفته|ماه|سال|ساعت|دقیقه|ثانیه) (دیگر|دیگه|بعد|آینده|قبل|پیش|گذشته)(?: از (.+))?",s)
    if m:
        amount=integer(m[1],MAX_DAYS);unit=m[2];sign=-1 if m[3] in ("قبل","پیش","گذشته") else 1
        base=parse_ref(m[4],now,upcoming=False,depth=depth+1) if m[4] else DateRef(today,now,calendar=cal or "jalali")
        cal=cal or base.calendar
        if unit in ("ساعت","دقیقه","ثانیه"):
            moment=base.moment or make_local(base.day,0,0)
            secs=amount*{"ساعت":3600,"دقیقه":60,"ثانیه":1}[unit]*sign
            if abs(secs)>MAX_DAYS*86400:raise CalendarError("بازه زمانی بیش از حد مجاز است.")
            moment=(moment.astimezone(UTC)+dt.timedelta(seconds=secs)).astimezone(TZ)
            return DateRef(moment.date(),moment,calendar=cal)
        if unit in ("روز","هفته"):
            days=amount*(7 if unit=="هفته" else 1)*sign
            if abs(days)>MAX_DAYS:raise CalendarError("بازه تاریخی بیش از حد مجاز است.")
            return DateRef(base.day+dt.timedelta(days=days),calendar=cal)
        months=amount*(12 if unit=="سال" else 1)*sign
        if abs(months)>1200:raise CalendarError("بازه ماه یا سال بیش از حد مجاز است.")
        d,note=move_month(base.day,months,cal)
        return DateRef(d,note=note,calendar=cal)
    s=re.sub(r"^(?:تاریخ|روز) (?=[0-9])","",s)
    m=re.fullmatch(r"([0-9]{4})[-/]([0-9]{1,2})[-/]([0-9]{1,2})",s)
    if m:
        y,mo,d=map(int,m.groups());cal=infer_calendar(y,cal)
        return DateRef(make_date(y,mo,d,cal),calendar=cal)
    # Named month date with explicit or relative year; no ambiguous MM/DD order.
    m=re.fullmatch(r"(?:روز )?(.+?) ("+_MONTH_RE+r")(?: (.+))?",s)
    if m:
        day=1 if m[1] in ("اول","یکم") else integer(m[1],31)
        named_cal,mo=_MONTHS[m[2]]
        if cal and cal!=named_cal:raise CalendarError("نام ماه با تقویم مشخص‌شده سازگار نیست.")
        cal=named_cal
        if m[3]:y=year_for(m[3],cal,today);d=make_date(y,mo,day,cal)
        elif upcoming or past:
            y=parts(today,cal)[0]
            for i in range(12):
                try:d=make_date(y+(-i if past else i),mo,day,cal)
                except CalendarError:continue
                if (past and d<=today) or (upcoming and d>=today):break
            else:raise CalendarError("تاریخ معتبری در سال‌های آینده یافت نشد.")
        else:raise CalendarError("سال این تاریخ را هم بفرستید؛ مثلاً ۸ دی ۱۴۰۵.")
        return DateRef(d,calendar=cal)
    raise CalendarError("تاریخ یا رویداد مقصد روشن نیست. نام رویداد یا تاریخ دقیق سال/ماه/روز را مشخص کنید.")

def parse_ref(text,now,*,upcoming=False,past=False,depth=0):
    if not isinstance(text,str) or len(text)>200:raise CalendarError("عبارت تاریخ بیش از حد طولانی است.")
    s=norm(text)
    # ISO datetime with explicit offset or Z is accepted without local-time ambiguity.
    iso=re.fullmatch(r"([0-9]{4}-[0-9]{2}-[0-9]{2})[t ]([0-9]{2}:[0-9]{2}(?::[0-9]{2})?)(z|[+-][0-9]{2}:[0-9]{2})",s)
    if iso:
        try:moment=dt.datetime.fromisoformat(iso[1]+"T"+iso[2]+("+00:00" if iso[3]=="z" else iso[3])).astimezone(TZ)
        except ValueError:raise CalendarError("تاریخ و ساعت میلادی معتبر نیست.") from None
        jparts(moment.date());return DateRef(moment.date(),moment,calendar="gregorian")
    clock=re.search(r"(?:^| )ساعت (.+)$",s)
    if clock and not re.fullmatch(r'(?:دیگر|دیگه|بعد|آینده|قبل|پیش|گذشته)(?: از .+)?',clock[1]):
        base=s[:clock.start()].strip();h,minute,seconds,zone=read_clock(clock[1])
        ref=parse_base(base,now,upcoming=upcoming,past=past,depth=depth) if base else DateRef(now.astimezone(zone).date())
        # A time-only countdown refers to its next occurrence, not an invented date.
        moment=make_local(ref.day,h,minute,seconds,zone)
        if not base and upcoming and moment.astimezone(UTC)<now.astimezone(UTC):
            moment=make_local(ref.day+dt.timedelta(days=1),h,minute,seconds,zone)
        moment=moment.astimezone(TZ)
        return DateRef(moment.date(),moment,label=ref.label,note=ref.note,calendar=ref.calendar,event=ref.event)
    return parse_base(s,now,upcoming=upcoming,past=past,depth=depth)

_UNIT_RE="روز|هفته|ساعت|دقیقه|ثانیه"
_SUFFIX=r"(?: (?:مانده|مونده|باقی مانده|باقی مونده|باقی است|باقیست|باقی مانده است|باقی مونده است|دیگه مونده|دیگر مانده|دیگه باقی مونده|دیگر باقی مانده|فاصله است|فاصله داریم|وقت داریم|وقت هست|دیگه داریم|دیگر داریم|دیگه مانده|گذشته|گذشته است|می شود|میشه|است|هست|داریم))?"
_UNITS={"روز":"day","هفته":"week","ساعت":"hour","دقیقه":"minute","ثانیه":"second","چقدر":"day"}
def interval_text(a,b,unit,*,countdown=False,elapsed=False,now=None):
    if unit in ("day","week"):
        delta=(b.day-a.day).days;absolute=abs(delta)
        if unit=="week":n=f"{fa(absolute//7)} هفته"+(f" و {fa(absolute%7)} روز" if absolute%7 else "")
        else:n=f"{fa(absolute)} روز"
        if countdown:
            lead=(f"{n} تا {b.label or 'تاریخ مقصد'} مانده است." if delta>0 else f"{b.label or 'تاریخ مقصد'} امروز است؛ فاصله ۰ روز." if delta==0 else f"{n} از {b.label or 'تاریخ مقصد'} گذشته است.")
            return lead+"\nامروز: "+describe_day(a.day)+"\nمقصد: "+describe_ref(b)+"\nمبنای محاسبه: اختلاف روزهای تقویمی به وقت تهران."
        if elapsed:
            lead=(f"{n} گذشته است." if delta>=0 else f"تاریخ موردنظر هنوز نرسیده است؛ {n} فاصله دارد.")
            return lead+"\nتاریخ مبنا: "+describe_ref(a)+"\nامروز: "+describe_day(b.day)
        lead=f"فاصلهٔ دو تاریخ {n} است."+( " (تاریخ دوم پیش از تاریخ اول است.)" if delta<0 else "")
        return lead+"\nاز: "+describe_ref(a)+"\nتا: "+describe_ref(b)
    # For elapsed time, date-only references mean midnight, explicitly stated.
    x=a.moment or make_local(a.day,0,0);y=b.moment or make_local(b.day,0,0)
    seconds=int((y.astimezone(UTC)-x.astimezone(UTC)).total_seconds());absolute=abs(seconds)
    if unit=="hour":n=f"{fa(absolute//3600)} ساعت و {fa((absolute%3600)//60)} دقیقه"
    elif unit=="minute":n=f"{fa(absolute//60)} دقیقه و {fa(absolute%60)} ثانیه"
    else:n=f"{fa(absolute)} ثانیه"
    if countdown:lead=(f"{n} تا مقصد مانده است." if seconds>=0 else f"{n} از مقصد گذشته است.")
    elif elapsed:lead=(f"{n} گذشته است." if seconds>=0 else f"مقصد هنوز نرسیده؛ {n} فاصله دارد.")
    else:lead=f"فاصلهٔ زمانی {n} است."+( " (زمان دوم پیش از اول است.)" if seconds<0 else "")
    details="\nاز: "+describe_day(x.astimezone(TZ).date())+"، "+fa(clock_text(x))+"\nتا: "+describe_day(y.astimezone(TZ).date())+"، "+fa(clock_text(y))
    if a.moment is None or b.moment is None:details+="\nبرای تاریخِ بدون ساعت، شروع روز (۰۰:۰۰ به وقت تهران) مبناست."
    if (a.event and a.moment is None) or (b.event and b.moment is None):details+=" این زمان، لحظهٔ نجومی یا ساعت واقعی برگزاری رویداد نیست."
    return lead+details

def calculate(operation,*,target=None,start=None,end=None,unit="day",now=None):
    """Finite validated operations; no arbitrary expression execution."""
    now=now_tehran(now)
    if operation not in ("date","countdown","elapsed","interval") or unit not in ("day","week","hour","minute","second"):
        raise CalendarError("نوع محاسبه معتبر نیست.")
    if operation=="date":
        r=parse_ref(target,now,upcoming=True)
        return describe_ref(r)+("\n"+r.note if r.note else "")
    if operation=="countdown":
        r=parse_ref(target,now,upcoming=True)
        return interval_text(DateRef(now.date(),now),r,unit,countdown=True,now=now)
    if operation=="elapsed":
        r=parse_ref(target,now,upcoming=False,past=True)
        return interval_text(r,DateRef(now.date(),now),unit,elapsed=True,now=now)
    a=parse_ref(start,now,upcoming=False);b=parse_ref(end,now,upcoming=False)
    return interval_text(a,b,unit,now=now)

def month_or_leap(q,now):
    today=now.date()
    m=re.fullmatch(r"(?:آیا )?(?:سال )?([0-9]{4}|امسال|پارسال|سال آینده|سال بعد|سال گذشته)(?: (شمسی|میلادی))? (?:سال )?(?:کبیسه (?:است|هست|بود|می شود|میشه)|چند روز (?:دارد|داره)|چند روزه)",q)
    if m:
        explicit=_CAL_WORDS.get(m[2]);cal=infer_calendar(int(m[1]),explicit) if m[1].isdigit() else explicit or "jalali";y=year_for(m[1],cal,today)
        length=(make_date(y+1,1,1,cal)-make_date(y,1,1,cal)).days
        return f"سال {fa(y)} {'شمسی' if cal=='jalali' else 'میلادی'} {'کبیسه است' if length==366 else 'کبیسه نیست'} و {fa(length)} روز دارد."
    m=re.fullmatch(r"("+_MONTH_RE+r")(?: (.+?))? چند روز(?:ه| دارد| داره| است)",q)
    if m:
        cal,mo=_MONTHS[m[1]];y=year_for(m[2],cal,today,required=False);days=month_len(y,mo,cal)
        return f"{m[1]} {fa(y)} ({'شمسی' if cal=='jalali' else 'میلادی'}) {fa(days)} روز دارد."
    m=re.fullmatch(r"(?:این ماه|ماه جاری|ماه فعلی)(?: (شمسی|میلادی))? چند روز(?:ه| دارد| داره| است)",q)
    if m:
        cal=_CAL_WORDS.get(m[1],"jalali");y,mo,_=parts(today,cal);return f"ماه {(JMONTHS if cal=='jalali' else GMONTHS)[mo-1]} {fa(y)} {fa(month_len(y,mo,cal))} روز دارد."
    return None

def _split_interval(text,separator,now,unit):
    candidates=[]
    for m in re.finditer(re.escape(separator),text):
        a,b=text[:m.start()].strip(),text[m.end():].strip()
        if not a or not b:continue
        try:candidates.append(calculate("interval",start=a,end=b,unit=unit,now=now))
        except CalendarError:pass
    if len(candidates)==1:return candidates[0]
    if len(candidates)>1:raise CalendarError("دو تاریخ را با «از ... تا ...» دقیق‌تر جدا کنید.")
    raise CalendarError("هر دو تاریخ را روشن بفرستید؛ مثلاً از ۱۴۰۵/۱۰/۰۸ تا ۱۴۰۶/۰۱/۰۱.")


def clock_question(text,now=None):
    """Recognize a bounded, conversational clock countdown, never task actions."""
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_TEXT:return None
    q=norm(text).replace("ؤ","و")
    if re.search(r"\b(?:کار|کارها|وظیفه|تسک|پروژه|یادآوری|یادآور|یادم بنداز|یادم بینداز|ثبت کن|تعریف کن|ایجاد کن|بساز|حذف کن|انجام بده|شروع کن|ویرایش کن|تغییر بده|گزارش|فرمان|دستور|کد|جلسه|موعد|مهلت|قرار|برنامه)\b",q):return None
    # Strip conversational repair/greeting tokens and explicit negated help,
    # including abandoned incomplete time questions; retain all unknown words.
    filler=r"(?:سلام|درود|خوبی|خوب هستی|وقت بخیر|نه|ببین|بگو|لطفا|می کنم|میگم|می گم|سوالم|سوال(?: ها|ا)?(?:ی)?|این|اون|نبود|منظورم|بود|که|راهنمای (?:سیمبا|سامانه|تقویم)(?: رو| را)? (?:نمیخوام|نمی خوام|نمی خواهم)|چند (?:ساعت|دقیقه|ثانیه)(?: ی)? (?:دیگه|دیگر) ساعت (?:میشه|می شه|می شود)(?= چند ))"
    q=re.sub(r"^(?:"+filler+r" )+","",q)
    unit=r"(ساعت|دقیقه|ثانیه)"
    clock=r"(.+?)"
    patterns=(
      r"چند "+unit+r"(?: ی)? (?:دیگه|دیگر|بعد) (?:ساعت )?(?:میشه|می شه|می شود|بشه|شود|خواهد شد)(?: دارد)? (?:ساعت )?"+clock,
      r"چند "+unit+r"(?: ی)? (?:دیگه|دیگر|بعد) ساعت "+clock+r"(?: میشه| می شه| می شود| بشه| شود| خواهد شد)?",
      r"چند "+unit+r"(?: ی)? (?:دیگه |دیگر )?تا ساعت "+clock+_SUFFIX,
    )
    m=None
    for pattern in patterns:
        m=re.fullmatch(pattern,q)
        if m:break
    if m:unit_name,target=m[1],m[2]
    else:
        m=re.fullmatch(r"تا ساعت "+clock+r" چند "+unit+_SUFFIX,q)
        if not m:return None
        target,unit_name=m[1],m[2]
    target=target.strip()
    try:
        h,minute,seconds,zone=read_clock(target)
    except CalendarError:return None
    if not re.search(r"[:]|\b(?:صبح|ظهر|عصر|شب|بعدازظهر)\b",target) and 1<=h<=12:
        return "منظورتان ساعت "+fa(h)+" صبح یا عصر/شب است؟ ساعت را ۲۴ساعته هم می‌توانید بگویید."
    return calculate("countdown",target="ساعت "+target,unit=_UNITS[unit_name],now=now)

def answer(text,now=None):
    """Return a Persian read-only reply, or None for requests outside date questions."""
    if not isinstance(text,str) or not text.strip() or len(text)>MAX_TEXT:return None
    now=now_tehran(now);q=norm(text)
    clock=clock_question(text,now)
    if clock is not None:return clock
    q=re.sub(r"^(?:(?:سلام(?: وقت بخیر)?|درود|خسته نباشید|ببین|بگو|میخوام بدونم|می خواهم بدانم|لطفا|لطفاً) )+","",q)
    # Task/reminder/workflow commands are never captured by this read-only calculator.
    if re.search(r"\b(?:کار|کارها|وظیفه|تسک|پروژه|یادآوری|یادآور|یادم بنداز|یادم بینداز|ثبت کن|تعریف کن|ایجاد کن|بساز|حذف کن|انجام بده|شروع کن|ویرایش کن|تغییر بده|گزارش|فرمان|دستور|کد)\b",q):return None
    try:
        # Current civil date/time; the server's clock is always the source.
        if re.fullmatch(r"(?:الان |امروز )?(?:تاریخ و ساعت|ساعت و تاریخ)(?: دقیق)?(?: چنده| چند است| چند می شود| چیست| الان)?",q):
            return "امروز "+describe_day(now.date())+" است؛ ساعت "+fa(clock_text(now))+" به وقت تهران."
        if re.fullmatch(r"(?:الان |اکنون )?ساعت(?: دقیق)?(?: چنده| چند| چند است| چند شده| چقدر است| به وقت تهران)?",q):
            return "ساعت "+fa(clock_text(now))+" به وقت تهران است."
        if re.fullmatch(r"(?:تاریخ امروز|امروز|امروز چندمه|امروز چندمه است|امروز چند شنبه است|امروز چندشنبه است|امروز چه روزی است|امروز چه روزیه|امروز چه تاریخی است|امروز چه تاریخه|تاریخ امروز چنده|تاریخ امروز چیست|چه تاریخی است|امروز چندمه به شمسی|امروز چندم است)(?: به (?:شمسی|میلادی))?",q):
            return "امروز "+describe_day(now.date())+" است."
        specialized=month_or_leap(q,now)
        if specialized:return specialized
        # Workday counting requires an official holiday/work-schedule source, not a calendar guess.
        if re.search(r"چند روز کاری|تعداد روزهای کاری",q):
            return "برای روزهای کاری باید تعطیلات رسمی و روزهای کاری مجموعه مشخص باشد. می‌توانم فاصلهٔ روزهای تقویمی را دقیق محاسبه کنم."
        # Explicit intervals, both orderings. Target expressions are parsed under a finite grammar.
        m=re.fullmatch(r"از (.+) تا (.+?) چند ("+_UNIT_RE+r")"+_SUFFIX,q)
        if m:return calculate("interval",start=m[1],end=m[2],unit=_UNITS[m[3]],now=now)
        m=re.fullmatch(r"چند ("+_UNIT_RE+r") (?:فاصله )?از (.+) تا (.+?)"+_SUFFIX,q)
        if m:return calculate("interval",start=m[2],end=m[3],unit=_UNITS[m[1]],now=now)
        m=re.fullmatch(r"(?:بین|فاصله بین) (.+?) چند ("+_UNIT_RE+r")"+_SUFFIX,q)
        if m:return _split_interval(m[1]," و ",now,_UNITS[m[2]])
        m=re.fullmatch(r"چند ("+_UNIT_RE+r") (?:فاصله )?بین (.+?)"+_SUFFIX,q)
        if m:return _split_interval(m[2]," و ",now,_UNITS[m[1]])
        # Elapsed intervals from a known date/event, rather than a next-occurrence guess.
        m=re.fullmatch(r"(?:از (.+?) چند ("+_UNIT_RE+r") گذشته(?: است)?|چند ("+_UNIT_RE+r") از (.+?) گذشته(?: است)?)",q)
        if m:return calculate("elapsed",target=m[1] or m[4],unit=_UNITS[m[2] or m[3]],now=now)
        # Countdown patterns are generic: all date expressions and registry aliases use them.
        m=re.fullmatch(r"(?:چند ("+_UNIT_RE+r")|چقدر) (?:دیگه |دیگر )?(?:تا|به) (.+?)"+_SUFFIX,q)
        if m:return calculate("countdown",target=m[2],unit=_UNITS[m[1] or "چقدر"],now=now)
        m=re.fullmatch(r"تا (.+?) (?:چند ("+_UNIT_RE+r")|چقدر)"+_SUFFIX,q)
        if m:return calculate("countdown",target=m[1],unit=_UNITS[m[2] or "چقدر"],now=now)
        m=re.fullmatch(r"(?:تا )?(.+?) چند ("+_UNIT_RE+r") (?:دیگه|دیگر|مانده|مونده|باقی مانده|باقی مونده)(?: است| هست| میشه| می شود)?",q)
        if m:return calculate("countdown",target=m[1],unit=_UNITS[m[2]],now=now)
        m=re.fullmatch(r"چند ("+_UNIT_RE+r") (?:دیگه|دیگر) (.+?)(?: است| هست| میشه| می شود)",q)
        if m:return calculate("countdown",target=m[2],unit=_UNITS[m[1]],now=now)
        # Speech transcripts often omit the final verb. Only accept this
        # shorter form for a registry-recognized calendar event, not arbitrary prose.
        m=re.fullmatch(r"چند ("+_UNIT_RE+r") (?:دیگه|دیگر) (.+?)(?: (?:باشه|بشه|خواهد بود|میاد|می یاد|میرسه|می رسه|فرا می رسد))?",q)
        if m and event_ref(m[2],now.date(),default_next=True) is not None:
            return calculate("countdown",target=m[2],unit=_UNITS[m[1]],now=now)
        # Convert/describe a date; a calendar suffix here is output preference, not input reinterpretation.
        m=re.fullmatch(r"(?:تبدیل )?(?:تاریخ )?(.+?) به (شمسی|میلادی)(?: چند (?:است|می شود|میشه)| چیست| تبدیل کن| چندمه)?",q)
        if m:
            r=parse_ref(m[1],now,upcoming=False);return describe_ref(r)+("\n"+r.note if r.note else "")
        m=re.fullmatch(r"(.+?) (?:چه تاریخی (?:است|می شود|میشه)|چه تاریخه|چندمه|چه روزی (?:است|می شود|میشه)|چه روزیه|چندشنبه (?:است|می شود|میشه)|چند شنبه (?:است|می شود|میشه)|کیه|کی است|کی میشه|چه زمانی است)",q)
        if m:return calculate("date",target=m[1],now=now)
        m=re.fullmatch(r"تاریخ (.+?) (?:چند است|چنده|چیست)",q)
        if m:return calculate("date",target=m[1],now=now)
        # A recognized explicit calendar/date expression without a question marker.
        # Avoid intercepting unqualified free-text events or arbitrary prose.
        if re.fullmatch(r"(?:تاریخ )?(?:[jg]:)?[0-9]{4}[-/][0-9]{1,2}[-/][0-9]{1,2}(?: (?:شمسی|میلادی))?",q):
            return calculate("date",target=q,now=now)
        return None
    except CalendarError as exc:
        return str(exc)
    except (ValueError,TypeError,OverflowError,RecursionError):
        return "تاریخ یا بازهٔ زمانی معتبر نیست. تاریخ‌ها را به شکل سال/ماه/روز و ساعت را دقیق مشخص کنید."
