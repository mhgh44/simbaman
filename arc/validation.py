import datetime,re
class Bad(Exception):pass
def check(ok,status=400):
    if not ok: raise Bad(status)
def validstr(x,n):return isinstance(x,str) and 0<len(x.strip())<=n
def with_keys(obj):
    for sheet in obj['sheets']:
        for k,axis in [('rowIds','rows'),('colIds','cols')]:
            if k not in sheet:sheet[k]=[axis[0]+str(i) for i in range(len(sheet[axis]))]
    return obj

def checkstate(obj,old,role,db):
    previous={v['id']:v for v in old['sheets']}
    check(isinstance(obj,dict) and set(obj)=={'tasks','docs','sheets'})
    ids={}
    for kind,items in obj.items():
        check(isinstance(items,list))
        ids[kind]=set()
        for x in items:
            check(isinstance(x,dict) and re.fullmatch('[a-zA-Z0-9_-]{1,64}',x['id']) and validstr(x['title'],300))
            ids[kind].add(x['id'])
            if kind=='sheets':
                check(isinstance(x['cols'],list) and x['cols'] and all(validstr(c,120) for c in x['cols']))
                check(isinstance(x['rows'],list) and all(isinstance(r,list) and len(r)==len(x['cols']) and all(isinstance(v,str) for v in r) for r in x['rows']))
                for key,axis in [('rowIds','rows'),('colIds','cols')]:
                    prior_sheet=previous.get(x['id'],{})
                    if key not in x:
                        check(key not in prior_sheet,409)
                        continue
                    keys=x[key]
                    check(isinstance(keys,list) and len(keys)==len(x[axis]) and all(isinstance(z,str) and re.fullmatch('[a-zA-Z0-9_-]{1,64}',z) for z in keys) and len(set(keys))==len(keys))
                    if role=='member' and prior_sheet:
                        prior_keys=prior_sheet.get(key,[axis[0]+str(i) for i in range(len(prior_sheet[axis]))])
                        check(set(prior_keys)<=set(keys),403)
                types=x.get('formats',[])
                check(isinstance(types,list) and len(types)<=len(x['cols']) and all(t in ('number','text','url') for t in types))
                for r in x['rows']:
                    for t,v in zip(types,r):
                        if v and t=='number':check(re.fullmatch(r'[+-]?\d+(?:[.]\d+)?',v))
                        if v and t=='url':check(re.fullmatch(r'https?://[^\s]+',v))
            else:check(isinstance(x['body'],str))
        check(len(ids[kind])==len(items))
        if role=='member':
            for x in old[kind]:
                check(x['id'] in ids[kind],403)
                if kind=='sheets':
                    new=next(y for y in items if y['id']==x['id'])
                    check(len(new['rows'])>=len(x['rows']) and len(new['cols'])>=len(x['cols']),403)
    prior={x['id']:x.get('uid') for x in old['tasks']}
    for x in obj['tasks']:
        check(isinstance(x.get('steps',''),str) and len(x.get('steps',''))<=5000)
        check(isinstance(x.get('tags',''),str) and len(x.get('tags',''))<=200)
        check(x.get('project','')=='' or db.execute('SELECT id FROM projects WHERE id::text=%s',(str(x['project']),)).fetchone())
        check(x['state'] in (0,1,2) and x['level'] in (0,1,2) and isinstance(x['owner'],str))
        check(x['doc'] in ids['docs']|{''} and x['sheet'] in ids['sheets']|{''})
        if x['due']:check(datetime.date.fromisoformat(x['due']).isoformat()==x['due'])
        uid=x.get('uid')
        if uid is not None:
            check(type(uid)==int and (uid==prior.get(x['id']) or db.execute('SELECT id FROM users WHERE id=%s AND active=1',(uid,)).fetchone()))
