"""Bounded typed predicates. Record values are used in memory, never copied into automation logs."""
import datetime,decimal,re,unicodedata
FIELDS={'state':'enum','level':'enum','uid':'integer','has_doc':'bool','due':'date',
        'record.text':'text','record.number':'decimal','record.date':'date','record.bool':'bool'}
OPS={'eq','ne','gt','ge','lt','le','range','contains','starts_with','empty','present','changed'}
def require(ok):
    if not ok:raise ValueError('invalid condition')
def norm_text(v):
    require(isinstance(v,str) and len(v)<=2048)
    return ' '.join(unicodedata.normalize('NFKC',v).translate(str.maketrans('يك۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','یک01234567890123456789')).replace('\u200c',' ').casefold().split())
def operand(typ,v):
    if v is None:return None
    if typ=='enum':require(type(v) is int and v in (0,1,2));return v
    if typ=='integer':require(type(v) is int and 0<v<2**63);return v
    if typ=='bool':require(type(v) is bool);return v
    if typ=='date':
        require(isinstance(v,str) and datetime.date.fromisoformat(v).isoformat()==v);return v
    if typ=='text':return norm_text(v)
    if typ=='decimal':
        require(type(v) in (str,int) and re.fullmatch(r'-?[0-9]{1,24}(?:\.[0-9]{1,12})?',str(v)))
        return decimal.Decimal(str(v))
    raise ValueError()
def condition(v,depth=0,counter=None):
    if counter is None:counter=[0]
    counter[0]+=1;require(counter[0]<=64 and depth<=4 and isinstance(v,dict))
    if not v:
        require(depth==0);return
    if set(v) in ({'and'},{'or'}):
        items=next(iter(v.values()));require(isinstance(items,list) and 0<len(items)<=16)
        for a in items:condition(a,depth+1,counter)
        return
    require(v.get('field') in FIELDS and v.get('op') in OPS)
    op=v['op'];typ=FIELDS[v['field']]
    expected={'field','op'}|({'value','old'} if op=='changed' else {'value','upper'} if op=='range' else set() if op in ('empty','present') else {'value'})
    require(set(v)==expected)
    if op in ('contains','starts_with'):require(typ=='text')
    if op in ('lt','le','gt','ge','range'):require(typ in ('enum','integer','decimal','date'))
    if op not in ('empty','present'):
        val=operand(typ,v['value']);require(val is not None or op in ('eq','ne','changed'))
        if op in ('contains','starts_with'):require(bool(val))
        if op=='range':require(operand(typ,v['upper']) is not None and val<=operand(typ,v['upper']))
        if op=='changed':operand(typ,v['old'])
def fields(v):
    if not v:return set()
    if 'and' in v:return set().union(*(fields(x) for x in v['and']))
    if 'or' in v:return set().union(*(fields(x) for x in v['or']))
    return {v['field']}
def evaluate(v,before,after):
    if not v:return True
    if 'and' in v:return all(evaluate(x,before,after) for x in v['and'])
    if 'or' in v:return any(evaluate(x,before,after) for x in v['or'])
    f=v['field'];typ=FIELDS[f];op=v['op']
    if f not in after:return False
    try:
        x=operand(typ,after[f]);y=operand(typ,v.get('value'))
        if op=='eq':return x==y
        if op=='ne':return x!=y
        if op=='empty':return x is None or x==''
        if op=='present':return x is not None and x!=''
        if op=='changed':return f in before and operand(typ,before[f])==operand(typ,v['old']) and x==y and x!=operand(typ,v['old'])
        if x is None:return False
        if op=='contains':return y in x
        if op=='starts_with':return x.startswith(y)
        if op=='gt':return x>y
        if op=='ge':return x>=y
        if op=='lt':return x<y
        if op=='le':return x<=y
        if op=='range':return y<=x<=operand(typ,v['upper'])
    except (ValueError,TypeError,decimal.InvalidOperation,OverflowError):return False
    return False
def field_kind(wbtype):
    if wbtype in ('text','long_text','single_select'):return 'record.text'
    if wbtype in ('number','currency','percentage','duration'):return 'record.number'
    if wbtype=='checkbox':return 'record.bool'
    if wbtype=='date':return 'record.date'
    return None
def cast_cell(f,v):
    if v in (None,''):return None
    if f=='record.bool':
        require(v in ('true','false','1','0'));return v in ('true','1')
    operand(FIELDS[f],v)
    return v
def record_context(c,u,r,wanted):
    """Read the exact canonical audit record only after caller revalidates ACL."""
    if not any(k.startswith('record.') for k in wanted):return {},{}
    require(r['subject_kind']=='record' and r['field'] and r['event'].startswith('cell:'))
    import user_access as ua,workbook
    if not ua.allowed(c,u,'column',r['field'],action='view',project=r['project'],sheet=r['subject_scope'],base_allowed=True):raise PermissionError()
    hid=r['event'].split(':',1)[1];require(hid.isdigit() and int(hid)<2**63)
    row=c.execute("SELECT before_value,after_value FROM wb_history WHERE id=%s AND sheet=%s AND row_key=%s AND field=%s",(int(hid),r['subject_scope'],r['subject_id'],r['field'])).fetchone()
    require(row is not None)
    f=next((x for x in workbook.defs(c,r['subject_scope']) if x['id']==r['field']),None)
    require(f is not None)
    k=field_kind(f['type'])
    if k not in wanted:return {},{}
    return {k:cast_cell(k,row['before_value'])},{k:cast_cell(k,row['after_value'])}
