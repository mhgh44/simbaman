"""Bounded no-SQL query DSL; identical fresh ACL/filter pipeline for all channels."""
import math,datetime,re,statistics,unicodedata
from decimal import Decimal
import rpt_sources as src
OPS={'eq','ne','gt','ge','lt','le','range','contains','in','empty','present'}
AGG={'count','count_distinct','count_true','sum','avg','min','max','median','p90','p95','progress_count','progress_estimate','progress_manual','progress_weight','progress_subtasks','progress_milestones','on_time_rate'}
CHARTS={'kpi','table','bar','stacked','line','donut','heatmap','cumulative','comparison'}
PROGRESS={'progress_count':'پیشرفت تعداد','progress_estimate':'پیشرفت وزنی تخمین','progress_manual':'میانگین پیشرفت دستی','progress_weight':'پیشرفت وزنی','progress_subtasks':'پیشرفت زیرکارها','progress_milestones':'پیشرفت نقاط عطف','on_time_rate':'نرخ تکمیل به‌موقع'}
KEY=re.compile(r'[A-Za-z0-9_:-]{1,128}\Z')
def req(ok,message='تعریف گزارش نامعتبر است.'):
    if not ok:raise ValueError(message)
def text(v):
    req(isinstance(v,str) and len(v)<=4000)
    return ' '.join(unicodedata.normalize('NFKC',v).translate(str.maketrans('يك۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک01234567890123456789')).replace('\u200c',' ').casefold().split())
def val(v,t):
    if v is None:return None
    if t=='text':return text(v)
    if t=='bool':req(type(v) is bool);return v
    if t=='date':req(isinstance(v,str) and datetime.date.fromisoformat(v).isoformat()==v);return v
    if t=='number':req(type(v) in (int,float) and math.isfinite(v) and abs(v)<=1e18);return Decimal(str(v))
    raise ValueError()
def checked(s,spec):
    req(isinstance(spec,dict) and set(spec)<={'source','project','sheet','columns','filters','group','metrics','period','sort','chart','title'})
    source=spec.get('source');req(source in src.LABELS)
    p=spec.get('project')
    if p is not None:req(isinstance(p,str) and p.isdigit() and int(p)>0);s.require_project(p)
    sid=spec.get('sheet');req(source=='sheet' and isinstance(sid,str) or source!='sheet' and sid is None)
    fields=src.source_fields(s,source,sid)
    def field(k):req(k in fields,'فیلد حذف شده یا مجاز نیست.');return fields[k][1]
    cols=spec.get('columns',list(fields)[:6]);req(isinstance(cols,list) and 1<=len(cols)<=24 and len(set(cols))==len(cols))
    for k in cols:field(k)
    group=spec.get('group',[]);req(isinstance(group,list) and len(group)<=2 and len(set(group))==len(group))
    for k in group:field(k)
    filters=spec.get('filters',[]);req(isinstance(filters,list) and len(filters)<=24)
    for f in filters:
        req(isinstance(f,dict) and f.get('op') in OPS);t=field(f.get('field'));op=f['op']
        req(set(f)==({'field','op'} if op in ('empty','present') else {'field','op','value','upper'} if op=='range' else {'field','op','value'}))
        if op in ('gt','ge','lt','le','range'):req(t in ('number','date'))
        if op=='contains':req(t=='text' and bool(val(f['value'],t)))
        if op=='in':
            req(isinstance(f['value'],list) and 0<len(f['value'])<=100)
            for x in f['value']:val(x,t)
        elif op not in ('empty','present'):
            x=val(f['value'],t)
            if op in ('gt','ge','lt','le','range'):req(x is not None)
            if op=='range':req(val(f['upper'],t) is not None and x<=val(f['upper'],t))
    period=spec.get('period'); 
    if period:
        req(isinstance(period,dict) and set(period)=={'field','from','to'} and field(period['field'])=='date')
        req(val(period['from'],'date') and val(period['to'],'date') and period['from']<=period['to'])
    metrics=spec.get('metrics',[]);req(isinstance(metrics,list) and len(metrics)<=12)
    ids=set()
    for m in metrics:
        req(isinstance(m,dict) and set(m)<={'id','op','field','label'} and m.get('op') in AGG)
        id_=m.get('id');req(isinstance(id_,str) and KEY.fullmatch(id_) and id_ not in ids and id_ not in fields);ids.add(id_)
        if 'label' in m:req(isinstance(m['label'],str) and 0<len(m['label'])<=100)
        op=m['op']
        if op in PROGRESS:
            req('field' not in m and (source=='milestones' and op=='progress_milestones' or source=='tasks' and op!='progress_milestones'))
        elif op!='count':
            t=field(m.get('field'));req(op=='count_distinct' or op=='count_true' and t=='bool' or op in ('sum','avg','min','max','median','p90','p95') and t=='number')
        else:req('field' not in m)
    req(not group or bool(metrics))
    chart=spec.get('chart','table');req(chart in CHARTS)
    sort=spec.get('sort')
    if sort:req(isinstance(sort,dict) and set(sort)=={'field','dir'} and sort['dir'] in ('asc','desc') and sort['field'] in (set(group)|ids if group else fields))
    if 'title' in spec:req(isinstance(spec['title'],str) and len(spec['title'])<=120)
    return fields,cols,group,filters,period,metrics,chart,sort
def predicate(row,f,fields):
    op=f['op'];k=f['field'];t=fields[k][1]
    try:x=val(row.get(k),t)
    except ValueError:return False
    if op=='empty':return x is None or x==''
    if op=='present':return x is not None and x!=''
    if op=='in':return x in [val(v,t) for v in f['value']]
    y=val(f['value'],t)
    if op=='eq':return x==y
    if op=='ne':return x is not None and x!=y
    if x is None:return False
    if op=='contains':return y in x
    if op=='lt':return x<y
    if op=='le':return x<=y
    if op=='gt':return x>y
    if op=='ge':return x>=y
    if op=='range':return y<=x<=val(f['upper'],t)
    return False
def select_rows(rows,fields,filters,period):
    return [r for r in rows if all(predicate(r,f,fields) for f in filters) and (not period or r.get(period['field']) is not None and period['from']<=r[period['field']]<=period['to'])]
def quantile(v,p):
    vs=sorted(v);i=Decimal(str(p))*(len(vs)-1);j=int(i)
    return vs[j]+(vs[min(j+1,len(vs)-1)]-vs[j])*(i-j)
def metric(rows,m,fields):
    op=m['op'];field=m.get('field');n=len(rows);known=n;value=None;reason=None;unit='تعداد';label=m.get('label') or (PROGRESS.get(op) or (fields[field][0]+' '+op if field else 'تعداد'))
    if op=='count':value=n
    elif op in PROGRESS:
        unit='درصد'
        if op=='progress_subtasks':rows=[r for r in rows if r.get('is_subtask')];n=len(rows)
        if op in ('progress_count','progress_subtasks','progress_milestones'):
            known=n;value=100*sum(r['done'] for r in rows)/n if n else None
        elif op=='on_time_rate':
            rows=[r for r in rows if r.get('done')];n=len(rows);v=[r['on_time'] for r in rows if r.get('on_time') is not None];known=len(v)
            value=100*sum(v)/known if known else None
            if known<n:reason='فقط تکمیل‌های دارای تاریخچه و موعد معتبر'
        elif op=='progress_manual':
            v=[Decimal(str(r['manual_progress'])) for r in rows if r.get('manual_progress') is not None];known=len(v)
            if known==n and n:value=sum(v)/n
            elif n:reason='پیشرفت دستی همه رکوردها ثبت نشده است'
        else:
            k='estimate_hours' if op=='progress_estimate' else 'weight'
            v=[(Decimal(str(r[k])),bool(r['done'])) for r in rows if r.get(k) is not None and r[k]>=0];known=len(v)
            denom=sum(x for x,_ in v)
            if known==n and denom>0:value=100*sum(x for x,b in v if b)/denom
            elif n:reason='مخرج صفر یا داده وزنی ناقص'
        if value is None and not reason:reason='مخرج صفر یا داده کافی نیست'
    else:
        raw=[r.get(field) for r in rows if r.get(field) is not None]
        known=len(raw)
        if op=='count_distinct':value=len(set(raw))
        elif op=='count_true':value=sum(x is True for x in raw)
        else:
            v=[Decimal(str(x)) for x in raw];unit=fields[field][0]
            if v:
                if op=='sum':value=sum(v)
                elif op=='avg':value=sum(v)/len(v)
                elif op=='min':value=min(v)
                elif op=='max':value=max(v)
                elif op=='median':value=quantile(v,.5)
                elif op=='p90':value=quantile(v,.9)
                elif op=='p95':value=quantile(v,.95)
            else:reason='داده معتبر موجود نیست'
    if isinstance(value,Decimal):value=float(value)
    return dict(id=m['id'],label=label,value=value,unit=unit,coverage=dict(known=known,total=n),reason=reason)
def sorted_rows(rows,key,desc=False):
    a=[x for x in rows if x.get(key) is not None];b=[x for x in rows if x.get(key) is None]
    return sorted(a,key=lambda x:x[key],reverse=desc)+b
def run(c,u,spec,action='view',limit=None,offset=0,drill=None):
    req(action in ('view','export'));s=src.Scope(c,u,action)
    fields,cols,group,filters,period,metrics,chart,sort=checked(s,spec)
    source=spec['source'];p=spec.get('project')
    wanted=set(cols)|set(group)|{x['field'] for x in filters}|{x.get('field') for x in metrics}
    if period:wanted.add(period['field'])
    if sort:wanted.add(sort['field'])
    historical=bool(wanted&{'completed','lead_hours','cycle_hours','wait_hours','doing_hours','reopens','on_time','delay_days'} or any(x['op']=='on_time_rate' for x in metrics))
    rows=src.rows_for(s,source,p,spec.get('sheet'),historical)
    filtered=select_rows(rows,fields,filters,period)
    definition='رکوردهای دارای مجوز در زمان تولید؛ داده‌های تاریخچه ناقص حذف از شاخص زمانی، نه از تعداد.'
    if drill is not None:
        req(isinstance(drill,dict) and set(drill)==set(group) and group,'مسیر جزئیات نامعتبر.')
        for k,v in drill.items():val(v,fields[k][1])
        filtered=[r for r in filtered if all(r.get(k)==v for k,v in drill.items())]
        req(chart!='cumulative','جزئیات تجمعی به شمارش بازه کامل نیاز دارد.')
        group=[];chart='table'
    mv=[metric(filtered,m,fields) for m in metrics]
    if chart=='comparison':
        req(period and metrics and not group,'مقایسه دوره به بازه تاریخ و شاخص نیاز دارد.')
        end=datetime.date.fromisoformat(period['from'])-datetime.timedelta(days=1)
        span=datetime.date.fromisoformat(period['to'])-datetime.date.fromisoformat(period['from'])
        previous=dict(period,**{'from':(end-span).isoformat(),'to':end.isoformat()})
        before=select_rows(rows,fields,filters,previous)
        result=[{'period':'دوره فعلی',**{m['id']:m['value'] for m in mv}},{'period':'دوره قبل',**{m['id']:m['value'] for m in [metric(before,x,fields) for x in metrics]}}]
        outcols=[{'id':'period','label':'دوره','type':'text'}]+[{'id':m['id'],'label':m['label'],'type':'number'} for m in mv]
        definition+=' مقایسه با بازه قبل به همان تعداد روز. جزئیات دوره فعلی در گزارش جدولی همین فیلتر.'
    elif group:
        buckets={}
        for r in filtered:buckets.setdefault(tuple(r.get(k) for k in group),[]).append(r)
        req(len(buckets)<=5000,'تعداد گروه بیش از حد مجاز است.')
        result=[]
        for key,bucket in sorted(buckets.items(),key=lambda z:tuple('' if x is None else str(x) for x in z[0])):
            result.append(dict(zip(group,key),**{m['id']:m['value'] for m in [metric(bucket,x,fields) for x in metrics]}))
        outcols=src.describe({k:fields[k] for k in group})+[dict(id=m['id'],label=m['label'],type='number') for m in mv]
        if chart=='cumulative':
            req(len(group)==1 and fields[group[0]][1]=='date' and len(metrics)==1 and metrics[0]['op']=='count','نمودار تجمعی به یک تاریخ و تعداد نیاز دارد.')
            if any(r[group[0]] is None for r in result):raise ValueError('تاریخچه کافی برای نمودار تجمعی وجود ندارد.')
            n=0
            for r in sorted(result,key=lambda x:x[group[0]]):n+=r[metrics[0]['id']];r[metrics[0]['id']]=n
            definition+=' تجمع رکوردهای فعلی دارای تاریخ؛ برآورد تاریخی حجم کار نیست.'
    else:
        if sort and sort['field'] in fields:filtered=sorted_rows(filtered,sort['field'],sort['dir']=='desc')
        result=[{k:r.get(k) for k in cols} for r in filtered]
        outcols=src.describe({k:fields[k] for k in cols})
    if group and sort and sort['field'] in {x['id'] for x in outcols}:result=sorted_rows(result,sort['field'],sort['dir']=='desc')
    total=len(result);req(total*len(outcols)<=250000,'تعداد سلول بیش از حد مجاز؛ دامنه را محدود کنید.')
    req(type(offset) is int and 0<=offset<=10000)
    if action=='export':req(limit is None and offset==0,'خروجی باید کامل باشد.')
    if limit is not None:req(type(limit) is int and 1<=limit<=10000)
    page=result[offset:offset+limit] if limit is not None else result[offset:]
    return dict(source=source,columns=outcols,rows=page,total=total,metrics=mv,period=period,unit='رکوردهای مجاز',definition=definition,coverage=dict(known=len(filtered),total=len(filtered)),filtered_total=len(filtered),complete=len(page)==total,chart=chart,groups=group)
