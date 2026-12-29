"""Finite Tehran calendar slots. Calendar intervals and Jalali months, no code or network."""
import datetime
from zoneinfo import ZoneInfo
import workbook_types as wt
TZ=ZoneInfo('Asia/Tehran')
def require(ok):
    if not ok:raise ValueError('invalid schedule')
def validate(s):
    allowed={'hour','minute','days','monthly_end','workday','interval_days','anchor','month_day','clamp'}
    require(isinstance(s,dict) and {'hour','minute','days'}<=set(s)<=allowed)
    require(type(s['hour']) is int and 0<=s['hour']<24 and type(s['minute']) is int and 0<=s['minute']<60)
    require(isinstance(s['days'],list) and 0<len(s['days'])<=7 and len(set(s['days']))==len(s['days']) and all(type(i) is int and 0<=i<=6 for i in s['days']))
    require(all(type(s.get(k,False)) is bool for k in ('monthly_end','workday','clamp')))
    if 'interval_days' in s:
        require(type(s['interval_days']) is int and 1<=s['interval_days']<=366)
        anchor=s.get('anchor');require(isinstance(anchor,str) and datetime.date.fromisoformat(anchor).isoformat()==anchor)
    else:require('anchor' not in s)
    if 'month_day' in s:require(type(s['month_day']) is int and 1<=s['month_day']<=31)
    else:require('clamp' not in s)
    require(sum(('interval_days' in s,'month_day' in s,s.get('monthly_end',False)))<=1)
def month_match(day,s):
    y,m,d=map(int,wt.gregorian_to_jalali(day).split('-'))
    end=wt.jalali_to_gregorian(y+(m==12),1 if m==12 else m+1,1)-datetime.timedelta(days=1)
    if s.get('monthly_end'):return day==end
    if 'month_day' in s:
        last=int(wt.gregorian_to_jalali(end).split('-')[2])
        return d==(min(last,s['month_day']) if s.get('clamp') else s['month_day'])
    return True
def slot(c,s,now,activated):
    now=now.astimezone(TZ);day=now.date()
    if now.weekday() not in s['days'] or not month_match(day,s):return None
    if 'interval_days' in s:
        delta=(day-datetime.date.fromisoformat(s['anchor'])).days
        if delta<0 or delta%s['interval_days']:return None
    if s.get('workday'):
        import automation_adapters
        if not automation_adapters.workday(c,day):return None
    start=now.replace(hour=s['hour'],minute=s['minute'],second=0,microsecond=0)
    if now<start or activated.astimezone(TZ)>start:return None
    return 'slot:'+day.isoformat()
