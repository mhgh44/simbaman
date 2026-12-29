"""Authenticated profile/session and owner-only audit read routes.
Policy/role activation intentionally withheld until all native entrypoints
enforce the central gate. Never accept a client claimed entity scope.
"""
from urllib.parse import parse_qs,urlsplit
import user_access as ua
ROUTES={'/user-sessions','/user-activity'}
def handle(h,c,u,path,d,current_token):
    if path=='/user-sessions':
        if h.command=='GET':return h.send({'sessions':ua.sessions(c,u,current_token)})
        elif h.command=='POST':
            result=ua.session_action(c,u,current_token,d);c.commit();return h.send(result)
        else:return h.send(None,404)
    if path=='/user-activity' and h.command=='GET':
        q=parse_qs(urlsplit(h.path).query,keep_blank_values=True)
        arg=lambda k:q.get(k,[None])[0]
        return h.send({'events':ua.activity(c,u,limit=int(arg('limit') or 50),before=int(arg('before')) if arg('before') else None,actor_id=int(arg('actor')) if arg('actor') else None,kind=arg('kind') or None)})
    return h.send(None,404)
