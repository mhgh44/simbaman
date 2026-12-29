"""Typed workbook values. Only validates values/settings; authorization is the caller's job.
No dynamic execution, network lookup, or filesystem access. Dates and numerics have
lossless, locale-independent storage. Text/rich text remains untrusted on rendering.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import json
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

TYPES = frozenset('text long_text rich_text number currency percentage date datetime duration checkbox single_select multiple_select user attachment image url email phone formula relation lookup rollup auto_number created_by created_at updated_by updated_at'.split())
READONLY = frozenset('formula lookup rollup auto_number created_by created_at updated_by updated_at'.split())
ALIASES = {'select':'single_select','person':'user','progress':'percentage','longtext':'long_text','richtext':'rich_text','date_time':'datetime','boolean':'checkbox','single-select':'single_select','multi_select':'multiple_select','multiple-select':'multiple_select','auto-number':'auto_number','created-by':'created_by','created-at':'created_at','updated-by':'updated_by','updated-at':'updated_at'}
DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬٪−','01234567890123456789.,%-')
ID_RE = re.compile(r'[A-Za-z0-9_-]{1,128}\Z')
EMAIL_RE = re.compile(r'[^@\s]{1,64}@[^@\s]{1,189}\Z')
DURATION_RE = re.compile(r'P(?:(\d{1,8})D)?(?:T(?:(\d{1,8})H)?(?:(\d{1,8})M)?(?:(\d{1,8})S)?)?\Z', re.I)
MAX_TEXT = 100000

class FieldError(ValueError):
    """Invalid or incompatible field value."""
    pass

def _fail(msg):
    raise FieldError(msg)

def kind(type_):
    if not isinstance(type_, str):
        _fail('نوع فیلد نامعتبر است.')
    t=type_.strip().lower().replace(' ','_')
    t=ALIASES.get(t,t)
    if t not in TYPES:
        _fail('نوع فیلد ناشناخته است.')
    return t

def latin(v):
    return str(v).translate(DIGITS)

def empty(v):
    return v is None or v=='' or v==[] or v=={}

def _text(v, length=MAX_TEXT, trim=False):
    if not isinstance(v,str):
        _fail('مقدار متنی لازم است.')
    if '\x00' in v or len(v)>length or any(0xD800<=ord(c)<=0xDFFF for c in v):
        _fail('متن بیش از اندازه یا دارای نویسه نامعتبر است.')
    return v.strip() if trim else v

def _id(v):
    if isinstance(v,int) and not isinstance(v,bool):
        v=str(v)
    if not isinstance(v,str) or not ID_RE.fullmatch(v):
        _fail('شناسهٔ معتبر لازم است.')
    return v

def _boolean(v):
    if isinstance(v,bool):return v
    if isinstance(v,int) and v in (0,1):return bool(v)
    if isinstance(v,str):
        s=latin(v).strip().lower()
        if s in ('1','true','yes','بله','درست','checked','✓'):return True
        if s in ('0','false','no','خیر','نه','نادرست','unchecked'):return False
    _fail('مقدار باید بله یا خیر باشد.')

def _number(v, cfg=None, percent=False):
    cfg=cfg or {}
    if isinstance(v,bool) or not isinstance(v,(str,int,float,Decimal)):
        _fail('عدد معتبر لازم است.')
    s=latin(v).strip()
    if percent and s.endswith('%'):s=s[:-1].strip()
    # Allow valid thousands separators, not a typo such as 12,3.
    if ',' in s:
        if not re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?',s,re.ASCII):
            _fail('جداکنندهٔ عدد نامعتبر است.')
        s=s.replace(',','')
    if not re.fullmatch(r'[+-]?(?:\d{1,18}(?:\.\d{1,12})?|\.\d{1,12})',s,re.ASCII):
        _fail('عدد معتبر لازم است (حداکثر ۱۸ رقم صحیح و ۱۲ رقم اعشار).')
    try:
        n=Decimal(s)
        if 'precision' in cfg:
            with localcontext() as ctx:
                ctx.prec=40
                n=n.quantize(Decimal(1).scaleb(-cfg['precision']),rounding=ROUND_HALF_UP)
        if 'min' in cfg and n<Decimal(cfg['min']):_fail('عدد کمتر از حداقل مجاز است.')
        if 'max' in cfg and n>Decimal(cfg['max']):_fail('عدد بیشتر از حداکثر مجاز است.')
        if n==0:n=abs(n)
        if 'precision' in cfg:return format(n,'f')
        out=format(n,'f')
        return out.rstrip('0').rstrip('.') if '.' in out else out
    except (InvalidOperation,OverflowError):
        _fail('عدد معتبر لازم است.')

def _jalali_year_start(jy):
    # Break-table algorithm for the official modern Iranian calendar.
    breaks=(-61,9,38,199,426,686,756,818,1111,1181,1210,1635,2060,2097,2192,2262,2324,2394,2456,3178)
    if not 1<=jy<3178:_fail('سال شمسی خارج از محدوده است.')
    gy=jy+621; leap_j=-14; jp=breaks[0]
    for jm in breaks[1:]:
        jump=jm-jp
        if jy<jm:break
        leap_j+=(jump//33)*8+(jump%33)//4
        jp=jm
    n=jy-jp
    leap_j+=(n//33)*8+((n%33)+3)//4
    if jump%33==4 and jump-n==4:leap_j+=1
    leap_g=gy//4-((gy//100+1)*3)//4-150
    return date(gy,3,20+leap_j-leap_g)

def jalali_to_gregorian(y,m,d):
    if not (1<=y<3177 and 1<=m<=12 and 1<=d<=31):
        _fail('تاریخ شمسی نامعتبر است.')
    start=_jalali_year_start(y)
    length=31 if m<=6 else 30 if m<=11 else (_jalali_year_start(y+1)-start).days-336
    if d>length:_fail('روز شمسی نامعتبر است.')
    return start+timedelta(days=(m-1)*31 if m<=6 else 186+(m-7)*30)+timedelta(days=d-1)

def gregorian_to_jalali(value):
    dt=date.fromisoformat(value) if isinstance(value,str) else value
    y=dt.year-621
    if not 2<=y<3177:_fail('تاریخ خارج از محدودهٔ تبدیل شمسی است.')
    if dt<_jalali_year_start(y):y-=1
    offset=(dt-_jalali_year_start(y)).days
    m=offset//31+1 if offset<186 else (offset-186)//30+7
    d=offset%31+1 if offset<186 else (offset-186)%30+1
    return f'{y:04d}-{m:02d}-{d:02d}'

def _date(v, cfg):
    v=latin(_text(v,30,True)).replace('/','-')
    m=re.fullmatch(r'(?:(j|g):)?(\d{1,4})-(\d{1,2})-(\d{1,2})',v,re.I|re.ASCII)
    if not m:_fail('تاریخ را به شکل سال-ماه-روز وارد کنید.')
    prefix,y,mo,d=m.groups(); y,mo,d=map(int,(y,mo,d))
    # Jalali display does not reinterpret existing modern Gregorian ISO values.
    try:
        if prefix and prefix.lower()=='j' or (not prefix and cfg.get('calendar')=='jalali' and y<1700):
            return jalali_to_gregorian(y,mo,d).isoformat()
        return date(y,mo,d).isoformat()
    except (ValueError,OverflowError):
        _fail('تاریخ نامعتبر است.')

def _datetime(v,cfg):
    v=latin(_text(v,100,True))
    # Require explicit time, seconds optional.
    m=re.fullmatch(r'((?:[jg]:)?\d{1,4}[-/]\d{1,2}[-/]\d{1,2})[T ](\d{1,2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2})?)',v,re.I|re.ASCII)
    if not m:_fail('تاریخ و ساعت معتبر لازم است.')
    d=_date(m.group(1),cfg)
    s=m.group(2)
    if len(s)>=2 and s[1]==':':s='0'+s
    if s.endswith(('Z','z')):s=s[:-1]+'+00:00'
    try:
        dt=datetime.fromisoformat(d+'T'+s)
        if dt.tzinfo is None:
            tz=ZoneInfo(cfg.get('timezone','Asia/Tehran'))
            candidate=dt.replace(tzinfo=tz)
            if candidate.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)!=dt:
                _fail('ساعت محلی در این منطقهٔ زمانی معتبر نیست.')
            if candidate.utcoffset()!=dt.replace(tzinfo=tz,fold=1).utcoffset():
                _fail('ساعت محلی مبهم است؛ اختلاف ساعت با UTC را نیز وارد کنید.')
            dt=candidate
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError,OverflowError,ZoneInfoNotFoundError):
        _fail('تاریخ، ساعت، یا منطقهٔ زمانی نامعتبر است.')

def _duration(v):
    if isinstance(v,int) and not isinstance(v,bool):
        secs=v
    elif isinstance(v,str):
        s=latin(v).strip()
        if re.fullmatch(r'\d{1,12}',s,re.ASCII):secs=int(s)
        elif re.fullmatch(r'\d{1,8}:\d{2}(?::\d{2})?',s,re.ASCII):
            p=list(map(int,s.split(':')))
            if any(x>59 for x in p[1:]):_fail('دقیقه و ثانیه باید بین صفر و ۵۹ باشند.')
            secs=p[0]*3600+p[1]*60+(p[2] if len(p)==3 else 0)
        else:
            m=DURATION_RE.fullmatch(s)
            if not m or not any(m.groups()):_fail('مدت زمان معتبر لازم است؛ مثلاً 02:30:00.')
            d,h,mi,se=(int(x or 0) for x in m.groups());secs=d*86400+h*3600+mi*60+se
    else:_fail('مدت زمان معتبر لازم است.')
    if not 0<=secs<=9999999999:_fail('مدت زمان خارج از محدوده است.')
    return secs

def _options(settings):
    opts=settings.get('options',[])
    if not isinstance(opts,list) or len(opts)>1000:_fail('فهرست گزینه‌ها نامعتبر است.')
    result=[]; ids=set(); labels=set()
    for option in opts:
        if isinstance(option,str):
            label=_text(option,120,True); ident=label
            # Legacy options may use text directly; no HTML interpolation allowed.
            if not label:_fail('نام گزینه لازم است.')
            obj={'id':ident,'label':label}
        elif isinstance(option,dict):
            ident=_text(option.get('id'),120,True); label=_text(option.get('label'),120,True)
            if not ident:_fail('شناسهٔ گزینه لازم است.')
            if not label:_fail('نام گزینه لازم است.')
            obj={'id':ident,'label':label}
            if 'color' in option:
                color=option['color']
                if not isinstance(color,str) or not re.fullmatch(r'#[0-9A-Fa-f]{6}',color):_fail('رنگ گزینه نامعتبر است.')
                obj['color']=color
        else:_fail('گزینه نامعتبر است.')
        if ident in ids or label in labels:_fail('گزینهٔ تکراری مجاز نیست.')
        result.append(obj);ids.add(ident);labels.add(label)
    return result

def _select(v,cfg):
    if not isinstance(v,str):_fail('گزینه باید متن یا شناسه باشد.')
    v=_text(v,120,True)
    opts=cfg.get('options',[])
    for o in opts:
        if o['id']==v:return o['id']
    for o in opts:
        if o['label']==v:return o['id']
    _fail('گزینه در فهرست تعریف‌شده وجود ندارد.')

def _items(v, *, split=True):
    if isinstance(v,(str,int)) and not isinstance(v,bool):
        v=[x.strip() for x in str(v).split(',')] if split else [v]
    if not isinstance(v,list) or len(v)>1000:_fail('فهرست مقدار نامعتبر است.')
    return v

def _unique_items(items):
    result=[];seen=set()
    for x in items:
        k=json.dumps(x,ensure_ascii=False,sort_keys=True)
        if k not in seen:seen.add(k);result.append(x)
    return result

def _rich(v):
    if isinstance(v,str):return _text(v)
    # Restricted structured text blocks; callers must render all text escaped.
    if not isinstance(v,dict) or set(v)!={'blocks'} or not isinstance(v['blocks'],list) or len(v['blocks'])>1000:
        _fail('متن غنی نامعتبر است.')
    out=[]
    for b in v['blocks']:
        if not isinstance(b,dict) or set(b)!={'type','text'} or b['type'] not in ('paragraph','heading','quote','code','list_item'):
            _fail('بلوک متن غنی نامعتبر است.')
        out.append({'type':b['type'],'text':_text(b['text'],20000)})
    if len(json.dumps(out,ensure_ascii=False))>MAX_TEXT:_fail('متن غنی بیش از اندازه است.')
    return {'blocks':out}

def _attachment(v,t):
    vals=_items(v,split=False);out=[]
    for x in vals:
        if isinstance(x,dict):
            if set(x)-{'id','name','mime'}:_fail('فرمت پیوست نامعتبر است.')
            y={'id':_id(x.get('id'))}
            if 'name' in x:y['name']=_text(x['name'],255)
            if 'mime' in x:
                mime=_text(x['mime'],120,True)
                if not re.fullmatch(r'[\w.+-]+/[\w.+-]+',mime,re.ASCII):_fail('نوع پیوست نامعتبر است.')
                if t=='image' and not mime.lower().startswith('image/'):_fail('نوع فایل باید تصویر باشد.')
                y['mime']=mime
            out.append(y)
        else:out.append({'id':_id(x)})
    # Actual upload/reference integrity and file access must be checked by the server.
    return _unique_items(out)

def _url(v):
    v=_text(v,2048,True)
    if any(c.isspace() or ord(c)<32 for c in v):_fail('پیوند نامعتبر است.')
    try:
        p=urlsplit(v)
        if p.scheme.lower() not in ('http','https') or not p.hostname or p.username or p.password or '\\' in v:
            _fail('پیوند باید یک نشانی HTTP یا HTTPS معتبر باشد.')
        p.port
    except ValueError:
        _fail('پیوند نامعتبر است.')
    return v

def _email(v):
    v=_text(v,254,True)
    if not EMAIL_RE.fullmatch(v) or '.' not in v.rsplit('@',1)[1] or any(c in '<>(),"\\' or ord(c)<32 for c in v):
        _fail('نشانی ایمیل نامعتبر است.')
    return v

def _phone(v):
    if not isinstance(v,str):_fail('شماره تلفن باید متن باشد تا صفر ابتدایی حفظ شود.')
    s=latin(_text(v,48,True))
    if not re.fullmatch(r'[+0-9() .\-]+',s,re.ASCII):_fail('شماره تلفن نامعتبر است.')
    s=re.sub(r'[() .\-]','',s)
    if not re.fullmatch(r'\+?\d{3,15}',s,re.ASCII):_fail('شماره تلفن نامعتبر است.')
    return s

def _coerce(t,v,cfg,internal=False):
    if t in READONLY and not internal:_fail('این فیلد محاسباتی یا سیستمی است و قابل ویرایش نیست.')
    if empty(v):
        if cfg.get('required') and t not in READONLY:_fail('تکمیل این فیلد الزامی است.')
        return None
    if t in ('text','long_text'):
        if not isinstance(v,str):
            if isinstance(v,(int,float,bool)):
                v=str(v).lower() if isinstance(v,bool) else str(v)
            else:_fail('مقدار متنی لازم است.')
        return _text(v,cfg.get('max_length',10000 if t=='text' else MAX_TEXT))
    if t=='rich_text':return _rich(v)
    if t in ('number','currency','percentage'):return _number(v,cfg,t=='percentage')
    if t=='date':return _date(v,cfg)
    if t=='datetime':return _datetime(v,cfg)
    if t=='duration':return _duration(v)
    if t=='checkbox':return _boolean(v)
    if t=='single_select':return _select(v,cfg)
    if t=='multiple_select':return _unique_items([_select(x,cfg) for x in _items(v)])
    if t in ('user','created_by','updated_by'):return _id(v)
    if t in ('attachment','image'):return _attachment(v,t)
    if t=='url':return _url(v)
    if t=='email':return _email(v)
    if t=='phone':return _phone(v)
    if t=='relation':
        vals=_unique_items([_id(x) for x in _items(v)])
        if cfg.get('cardinality') in ('one_to_one','many_to_one') and len(vals)>1:_fail('فقط یک رکورد مرتبط مجاز است.')
        return vals
    if t in ('created_at','updated_at'):return _datetime(v,{'timezone':'UTC'})
    if t=='auto_number':
        if type(v) is int and v>0:return v
        if isinstance(v,str) and re.fullmatch(r'[1-9]\d{0,14}',latin(v),re.ASCII):return int(latin(v))
        _fail('شناسه مسلسل نامعتبر است.')
    if t in ('formula','lookup','rollup'):
        # Values are produced internally by the compute engine, never accepted
        # through public update APIs. Limit size and reject non-JSON values.
        try:
            s=json.dumps(v,ensure_ascii=False,allow_nan=False)
            if len(s)>MAX_TEXT:_fail('نتیجهٔ محاسبه بیش از اندازه است.')
            return json.loads(s)
        except (ValueError,TypeError,OverflowError):_fail('نتیجهٔ محاسبه نامعتبر است.')
    _fail('نوع فیلد ناشناخته است.')

def validate_settings(type_,settings=None):
    """Validate metadata; preserve known independent settings and type-specific settings."""
    t=kind(type_)
    if settings is None:settings={}
    if not isinstance(settings,dict):_fail('تنظیمات فیلد نامعتبر است.')
    cfg={}
    for key in ('required','unique'):
        if key in settings:
            if type(settings[key]) is not bool:_fail('تنظیم الزامی یا یکتا نامعتبر است.')
            cfg[key]=settings[key]
    if 'description' in settings:cfg['description']=_text(settings['description'],1000)
    if t in ('text','long_text') and 'max_length' in settings:
        v=settings['max_length']
        if type(v) is not int or not 1<=v<=MAX_TEXT:_fail('حداکثر طول نامعتبر است.')
        cfg['max_length']=v
    if t in ('number','currency','percentage'):
        if 'precision' in settings:
            p=settings['precision']
            if type(p) is not int or not 0<=p<=12:_fail('دقت عدد باید بین صفر و دوازده باشد.')
            cfg['precision']=p
        for key in ('min','max'):
            if key in settings:cfg[key]=_number(settings[key])
        if 'min' in cfg and 'max' in cfg and Decimal(cfg['min'])>Decimal(cfg['max']):_fail('حداقل از حداکثر بزرگ‌تر است.')
        if t=='currency' and 'currency' in settings:
            cur=_text(settings['currency'],16,True)
            if not cur:_fail('واحد پول لازم است.')
            cfg['currency']=cur
    if t in ('date','datetime'):
        if 'calendar' in settings:
            if settings['calendar'] not in ('jalali','gregorian'):_fail('تقویم نامعتبر است.')
            cfg['calendar']=settings['calendar']
        if t=='datetime' and 'timezone' in settings:
            z=_text(settings['timezone'],64,True)
            try:ZoneInfo(z)
            except (ZoneInfoNotFoundError,ValueError):_fail('منطقهٔ زمانی نامعتبر است.')
            cfg['timezone']=z
    if t in ('single_select','multiple_select'):cfg['options']=_options(settings)
    if t=='formula' and 'formula' in settings:cfg['formula']=_text(settings['formula'],2000)
    if t=='relation':
        if 'target_sheet' in settings:cfg['target_sheet']=_id(settings['target_sheet'])
        if 'cardinality' in settings:
            c=settings['cardinality']
            if c not in ('one_to_one','one_to_many','many_to_one','many_to_many'):_fail('نوع ارتباط نامعتبر است.')
            cfg['cardinality']=c
        if 'on_delete' in settings:
            d=settings['on_delete']
            if d not in ('restrict','unlink'):_fail('قاعدهٔ حذف ارتباط نامعتبر است.')
            cfg['on_delete']=d
    if t in ('lookup','rollup'):
        for k in ('relation_field','target_field'):
            if k in settings:cfg[k]=_id(settings[k])
        if t=='rollup' and 'aggregate' in settings:
            a=settings['aggregate']
            if a not in ('count','sum','avg','min','max'):_fail('نوع تجمیع نامعتبر است.')
            cfg['aggregate']=a
        if 'filter' in settings:
            # The query engine checks filter grammar and field permissions.
            f=settings['filter']
            try:
                if not isinstance(f,dict) or len(json.dumps(f,ensure_ascii=False,allow_nan=False))>8000:_fail('فیلتر تجمیع نامعتبر است.')
                cfg['filter']=json.loads(json.dumps(f,allow_nan=False))
            except (TypeError,ValueError,RecursionError):_fail('فیلتر تجمیع نامعتبر است.')
    if t in READONLY and 'default' in settings:_fail('فیلد محاسباتی مقدار پیش‌فرض قابل تنظیم ندارد.')
    if 'default' in settings:
        # A required field may have no default; blank is still restricted on insert.
        cfg['default']=_coerce(t,settings['default'],{**cfg,'required':False})
    return cfg

def normalize(type_,value,settings=None,*,internal=False):
    t=kind(type_)
    return _coerce(t,value,validate_settings(t,settings),internal)

def default_value(type_,settings=None):
    return validate_settings(type_,settings).get('default')

def normalize_or_default(type_,value,settings=None,*,internal=False):
    t=kind(type_);cfg=validate_settings(t,settings)
    if value is None and 'default' in cfg:value=cfg['default']
    return _coerce(t,value,cfg,internal)

def conversion_preview(type_,values,settings=None):
    """No mutation. converted preserves index; errors specify every incompatible cell."""
    t=kind(type_);cfg=validate_settings(t,settings)
    converted=[];errors=[];seen={}
    for i,v in enumerate(values):
        try:
            # Computed fields are not conversion destinations for existing cells.
            if t in READONLY and not empty(v):_fail('تبدیل دادهٔ موجود به فیلد محاسباتی نیازمند تصمیم صریح است.')
            z=_coerce(t,v,cfg,internal=t in READONLY)
            if cfg.get('unique') and not empty(z):
                k=json.dumps(z,ensure_ascii=False,sort_keys=True)
                if k in seen:_fail('مقدار تکراری است (ردیف '+str(seen[k]+1)+').')
                seen[k]=i
            converted.append(z)
        except FieldError as exc:
            converted.append(None);errors.append({'index':i,'row':i+1,'message':str(exc)})
    return {'converted':converted,'errors':errors}

def validate_column(type_,values,settings=None):
    out=conversion_preview(type_,values,settings)
    if out['errors']:_fail(out['errors'][0]['message'])
    return out['converted']
