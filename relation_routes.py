"""Server adapter for universal relations; root registers ROUTES/WRITES."""
import json
from urllib.parse import parse_qs,urlsplit
import relation_engine as rel
ROUTES={'/relations','/relation-types','/relation-search','/relation-graph','/relation-impact','/relation-action'}
WRITES={'/relation-action'}
def handle(h,c,u,path,d):
    q=parse_qs(urlsplit(h.path).query,keep_blank_values=True);arg=lambda k,default=None:q.get(k,[default])[0]
    endpoint=lambda:dict(kind=arg('kind'),id=arg('id'),scope=arg('scope',''))
    try:
        if h.command=='GET':
            if path=='/relations':
                out=rel.links(c,u,endpoint(),q=arg('q',''),kind=arg('filter_kind',''),type_id=arg('type',''),offset=arg('offset',0),limit=arg('limit',60),archived=arg('archived')=='1')
            elif path=='/relation-types':out={'items':rel.types(c,u,include_native=arg('native')=='1')}
            elif path=='/relation-search':out=rel.search(c,u,arg('q',''),arg('kind'),arg('offset',0),arg('limit',40),names_only=arg('names_only')=='1')
            elif path=='/relation-graph':
                ids=json.loads(arg('types','null'))
                out=rel.graph(c,u,endpoint(),depth=arg('depth',2),limit=arg('limit',150),type_ids=ids)
            elif path=='/relation-impact':out=rel.impact(c,u,endpoint())
            else:return h.send(None,404)
            return h.send(out)
        if h.command!='POST' or path not in WRITES:return h.send(None,404)
        with c.transaction():out=rel.action(c,u,d)
        c.commit();return h.send(out)
    except PermissionError:
        c.rollback();return h.send({'error':'مورد در دسترس نیست یا مجوز لازم را ندارید.'},403)
    except rel.ConflictError as e:
        c.rollback();return h.send({'error':str(e)},409)
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        c.rollback();return h.send({'error':'اطلاعات نامعتبر است؛ ورودی را بررسی کنید.'},400)
