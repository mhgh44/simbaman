"""User session-only proposal controls. No model-facing mutation endpoint."""
from urllib.parse import parse_qs,urlsplit
import ai_tools as tools
ROUTES={'/assistant-proposals','/assistant-proposal','/assistant-proposal-action'}
WRITES={'/assistant-proposal-action'}
def handle(h,c,u,path,d):
    q=parse_qs(urlsplit(h.path).query);arg=lambda k,default=None:q.get(k,[default])[0]
    try:
        if h.command=='GET':
            if path=='/assistant-proposals':out={'items':tools.list_proposals(c,u['id'])}
            elif path=='/assistant-proposal':out=tools.get(c,u['id'],arg('id'),int(arg('offset',0)),int(arg('limit',10)))
            else:return h.send(None,404)
            return h.send(out)
        if h.command!='POST' or path not in WRITES:return h.send(None,404)
        op=d.get('op')
        with c.transaction():
            if op=='approve':
                tools._shape(d,('op','id','rev','code'),('selected',))
                out=tools.approve(c,u['id'],d['id'],d['rev'],d['code'],d.get('selected'),channel='web')
            elif op=='reject':
                tools._shape(d,('op','id','rev','code'))
                out=tools.reject(c,u['id'],d['id'],d['rev'],d['code'])
            elif op=='revise':
                tools._shape(d,('op','id','rev','code','operations'))
                out=tools.revise(c,u['id'],d['id'],d['rev'],d['code'],d['operations'])
            else:raise ValueError('عملیات نامعتبر.')
        c.commit();return h.send(out)
    except PermissionError:
        c.rollback();return h.send({'error':'پیشنهاد در دسترس نیست یا مجوز کافی ندارید.'},403)
    except tools.Conflict as e:
        c.rollback();return h.send({'error':str(e)},409)
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        c.rollback();return h.send({'error':'درخواست نامعتبر است.'},400)
