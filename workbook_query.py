"""Bounded, parameterized row query for Simba workbooks (PostgreSQL 16).

Authorization of the exact sheet must be checked by the caller before invoking.
Field ordinals are 1-based; only trusted field IDs may be used in conditions.
All data values are binds, never interpolated into SQL. Conditions and sorts
operate on physical cells; a caller serving virtual computed fields must resolve
their values separately if it wishes to sort/filter them.
"""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import re

MAX_PAGE = 200
MAX_FILTERS = 100
MAX_DEPTH = 8
MAX_FIELDS = 500
MAX_SORT = 10
MAX_GROUP = 5
MAX_GROUP_RESULTS = 200
_NUMERIC = {'number', 'currency', 'percentage', 'duration', 'auto_number'}
_DATE = {'date'}
_DATETIME = {'datetime', 'created_at', 'updated_at'}
_CHECK = {'checkbox'}
_TRANS_FROM = '۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩يىك٫٬'
_TRANS_TO = '01234567890123456789ییک.,'
_TRANSLATE = str.maketrans(_TRANS_FROM, _TRANS_TO)

def _text(x):
    if x is None:
        return ''
    if isinstance(x, (str, bool, int, float, Decimal)):
        s = str(x)
        if len(s) > 4000:
            raise ValueError('filter value too long')
        return s
    raise ValueError('invalid filter value')

def normalize_text(x):
    return _text(x).translate(_TRANSLATE).lower()

def _norm_sql(raw):
    return f"lower(translate(coalesce({raw},''),'{_TRANS_FROM}','{_TRANS_TO}'))"

def _field_map(fields):
    if not isinstance(fields, list) or not fields or len(fields) > MAX_FIELDS:
        raise ValueError('invalid fields')
    result, ords = {}, set()
    for f in fields:
        if not isinstance(f, dict):
            raise ValueError('invalid field')
        key, ordinal = f.get('id'), f.get('ordinal')
        if not isinstance(key, str) or not key or len(key) > 64 or type(ordinal) is not int or not 1 <= ordinal <= MAX_FIELDS:
            raise ValueError('invalid field id or ordinal')
        if key in result or ordinal in ords:
            raise ValueError('duplicate field')
        result[key] = (ordinal, f.get('type', 'text'))
        ords.add(ordinal)
    return result

def _get(field_id, fields):
    if not isinstance(field_id, str) or field_id not in fields:
        raise ValueError('unknown field')
    return fields[field_id]

def _raw(f):
    return f"(cells->>{f[0]-1})"

def _typed(f):
    raw = _raw(f)
    t = f[1]
    normal = _norm_sql(raw)
    if t in _NUMERIC:
        # Guard malformed legacy strings and huge values before casting.
        # Canonical typed data uses "." and no separators. Accept Persian digits.
        return f"(CASE WHEN length({normal})<=100 AND {normal} ~ '^[+-]?[0-9]+([.][0-9]+)?$' THEN ({normal})::numeric END)"
    if t in _DATE:
        return f"(CASE WHEN {normal} ~ '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}$' AND pg_input_is_valid({normal},'date') THEN ({normal})::date END)"
    if t in _DATETIME:
        return f"(CASE WHEN {normal} ~ '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}t[0-9]{{2}}:[0-9]{{2}}' AND pg_input_is_valid({raw},'timestamp with time zone') THEN ({raw})::timestamptz END)"
    if t in _CHECK:
        return f"(CASE WHEN {normal} IN ('true','1','yes','بله') THEN true WHEN {normal} IN ('false','0','no','خیر') THEN false END)"
    return f"nullif({_norm_sql(raw)},'')"

def _value(f,value):
    t=f[1]
    if t in _NUMERIC:
        try:
            s=normalize_text(value).strip().replace(',','')
            n=Decimal(s)
            if not n.is_finite() or n.adjusted()>100 or n.adjusted()<-100 or len(s)>100:
                raise ValueError
            return n
        except (InvalidOperation, ValueError):
            raise ValueError('invalid number filter') from None
    if t in _DATE:
        try: return date.fromisoformat(normalize_text(value))
        except ValueError: raise ValueError('invalid date filter') from None
    if t in _DATETIME:
        try:
            dt=datetime.fromisoformat(_text(value).translate(_TRANSLATE).replace('Z','+00:00'))
            if dt.tzinfo is None: raise ValueError
            return dt
        except ValueError: raise ValueError('invalid datetime filter') from None
    if t in _CHECK:
        if value is True or normalize_text(value) in ('true','1','yes','بله'): return True
        if value is False or normalize_text(value) in ('false','0','no','خیر'): return False
        raise ValueError('invalid checkbox filter')
    return normalize_text(value)

def _conditions(node,fields,params,count,depth=0):
    count[0]+=1
    if count[0]>MAX_FILTERS or depth>MAX_DEPTH:
        raise ValueError('filter too complex')
    if isinstance(node,list):
        node={'op':'and','conditions':node}
    if not isinstance(node,dict):
        raise ValueError('invalid filter')
    op=node.get('op',node.get('operator'))
    if op in ('and','or'):
        children=node.get('conditions')
        if not isinstance(children,list) or len(children)>MAX_FILTERS:
            raise ValueError('invalid filter group')
        if not children:
            return 'TRUE' if op=='and' else 'FALSE'
        return '('+(' AND ' if op=='and' else ' OR ').join(_conditions(x,fields,params,count,depth+1) for x in children)+')'
    f=_get(node.get('field',node.get('field_id')),fields)
    raw=_raw(f)
    norm=_norm_sql(raw)
    expr=_typed(f)
    empty=f"coalesce({raw},'') IN ('','[]')"
    if op in ('empty','not_empty'):
        return f"({empty})" if op=='empty' else f"(NOT ({empty}))"
    value=node.get('value')
    if op in ('contains','not_contains','starts_with','ends_with'):
        s=normalize_text(value)
        if not s:
            raise ValueError('empty search filter')
        params.append(s)
        if op=='contains':
            return f"(strpos({norm},%s)>0)"
        if op=='not_contains':
            return f"(strpos({norm},%s)=0)"
        # strpos/reverse avoid untrusted LIKE metacharacters.
        if op=='starts_with':
            return f"(strpos({norm},%s)=1)"
        return f"(strpos(reverse({norm}),reverse(%s))=1)"
    symbols={'eq':'=','ne':'<>','gt':'>','gte':'>=','lt':'<','lte':'<='}
    if op in symbols:
        if value is None or value=='':
            if op in ('eq','ne'):
                return f"({empty})" if op=='eq' else f"(NOT ({empty}))"
            raise ValueError('empty comparison value')
        params.append(_value(f,value))
        # NULL/invalid legacy values are neither equal nor unequal to a value;
        # use explicit empty/not_empty to include empty cells.
        return f"({expr} {symbols[op]} %s)"
    if op in ('in','not_in'):
        if not isinstance(value,list) or not 1<=len(value)<=MAX_FILTERS:
            raise ValueError('invalid selection values')
        if f[1] in ('multiple_select','relation'):
            # Values are JSON arrays in the compatible string layout.
            # Guard old/non-JSON values before casting. ?| tests exact IDs.
            safe=f"(CASE WHEN pg_input_is_valid({raw},'jsonb') THEN ({raw})::jsonb END)"
            params.append([_text(v) for v in value])
            match=f"coalesce(({safe} ?| %s::text[]),false)"
            return f"({match})" if op=='in' else f"(NOT ({match}))"
        params.append([_value(f,v) for v in value])
        return f"({expr} {'= ANY' if op=='in' else '<> ALL'}(%s))"
    raise ValueError('unknown filter operator')

def _int(value, minimum, maximum, name):
    if type(value) is not int or not minimum<=value<=maximum:
        raise ValueError(f'invalid {name}')
    return value

def query_rows(db, sheet, fields, *, search='', filters=None, sort=None, group=None, limit=100, offset=0, viewer_id=None, privileged=False, resolved=False):
    """Return bounded authorized rows and exact filtered count.

    Filters: {op:'and'|'or', conditions:[ ... ]}, with leaves
    {field:stable-id, op:'eq'|'ne'|'contains'|'not_contains'|'starts_with'|
    'ends_with'|'gt'|'gte'|'lt'|'lte'|'empty'|'not_empty'|'in'|'not_in', value}.
    Sort: [{field:stable-id,direction:'asc'|'desc'}]. Group: ordered stable IDs.
    Group summaries include count and numeric summaries for first ten numeric
    fields (as string decimals, preserving precision); max 200 combinations.
    Caller must authorize the exact sheet before invoking.
    """
    if not isinstance(sheet,str) or not sheet or len(sheet)>64:
        raise ValueError('invalid sheet')
    table='pg_temp.wb_resolved' if resolved else 'sheet_records'
    fmap=_field_map(fields)
    limit=_int(limit,1,MAX_PAGE,'limit')
    offset=_int(offset,0,10_000_000,'offset')
    if not isinstance(search,str) or len(search)>500:
        raise ValueError('invalid search')
    params=[sheet]
    conditions=['sheet=%s']
    if type(privileged) is not bool:
        raise ValueError('invalid privileged flag')
    if viewer_id is not None:
        if type(viewer_id) is not int or not 1<=viewer_id<=9223372036854775807:
            raise ValueError('invalid viewer')
        if not privileged:
            # Records without metadata retain their previous visible behavior.
            # A private row is visible only to its creator or explicit grantees.
            # Applying this at the WHERE level constrains count, page and groups.
            conditions.append('''NOT EXISTS (
                SELECT 1 FROM wb_record wr
                WHERE wr.sheet=sheet_records.sheet AND wr.row_key=sheet_records.row_key
                AND coalesce(wr.private,false)
                AND wr.created_by IS DISTINCT FROM %s
                AND NOT EXISTS (SELECT 1 FROM wb_record_access a
                    WHERE a.sheet=wr.sheet AND a.row_key=wr.row_key AND a.uid=%s)
            )''')
            params.extend([viewer_id,viewer_id])
    if search.strip():
        params.append(normalize_text(search.strip()))
        conditions.append("EXISTS (SELECT 1 FROM jsonb_array_elements_text(cells) AS c(v) WHERE strpos("+_norm_sql('c.v')+",%s)>0)")
    if filters is not None:
        conditions.append(_conditions(filters,fmap,params,[0]))
    where=' AND '.join('('+c+')' for c in conditions)
    if group is None: group=[]
    if not isinstance(group,list) or len(group)>MAX_GROUP:
        raise ValueError('invalid group')
    groups_specs=[_get(g,fmap) for g in group]
    if len(set(group))!=len(group):
        raise ValueError('duplicate group')
    if sort is None: sort=[]
    if not isinstance(sort,list) or len(sort)>MAX_SORT:
        raise ValueError('invalid sort')
    order=[]
    seen=set()
    # Group key ordering keeps records adjacent in the paginated grid.
    for key,f in zip(group,groups_specs):
        order.append(_typed(f)+' ASC NULLS LAST')
        # Raw tie-breaker keeps distinct labels with equal normalized values adjacent.
        order.append(_raw(f)+' ASC NULLS LAST')
        seen.add(key)
    for entry in sort:
        if not isinstance(entry,dict):
            raise ValueError('invalid sort entry')
        key=entry.get('field',entry.get('field_id'))
        f=_get(key,fmap)
        direction=entry.get('direction',entry.get('dir','asc'))
        if direction not in ('asc','desc'):
            raise ValueError('invalid sort direction')
        if key in seen: continue
        seen.add(key)
        order.append(_typed(f)+' '+direction.upper()+' NULLS LAST')
    order.extend(['ordinal ASC','row_key ASC'])
    total=db.execute(f'SELECT count(*) AS total FROM {table} AS sheet_records WHERE {where}',params).fetchone()['total']
    rows=list(db.execute(f"""
        SELECT row_key AS id, ordinal, cells AS "values"
        FROM {table} AS sheet_records WHERE {where}
        ORDER BY {', '.join(order)} LIMIT %s OFFSET %s
        """,[*params,limit,offset]))
    result={'rows':rows,'total':total,'groups':[],'groups_truncated':False}
    if groups_specs:
        group_exprs=[_raw(f) for f in groups_specs]
        group_select=', '.join(f'{raw} AS g{i}' for i,raw in enumerate(group_exprs))
        aggregates=[(k,f) for k,f in fmap.items() if f[1] in _NUMERIC][:10]
        agg_select=[]
        for i,(_,f) in enumerate(aggregates):
            typed=_typed(f)
            agg_select.extend(f'{func}({typed}) AS a{i}_{func}' for func in ('sum','min','max','avg'))
        select=', '.join([group_select,'count(*) AS count',*agg_select])
        q=f'SELECT {select} FROM {table} AS sheet_records WHERE {where} GROUP BY '+', '.join(group_exprs)+' ORDER BY '+', '.join(f'g{i} NULLS LAST' for i in range(len(group_exprs)))+' LIMIT %s'
        raw_groups=list(db.execute(q,[*params,MAX_GROUP_RESULTS+1]))
        result['groups_truncated']=len(raw_groups)>MAX_GROUP_RESULTS
        for g in raw_groups[:MAX_GROUP_RESULTS]:
            summary={}
            for i,(k,_) in enumerate(aggregates):
                summary[k]={fn:str(g[f'a{i}_{fn}']) if g[f'a{i}_{fn}'] is not None else None for fn in ('sum','min','max','avg')}
            result['groups'].append({'values':[g[f'g{i}'] for i in range(len(group_exprs))], 'count':g['count'], 'summary':summary})
    return result
