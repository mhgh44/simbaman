"""Authenticated profile/session and owner-only audit read routes.
Policy/role activation intentionally withheld until all native entrypoints
enforce the central gate. Never accept a client claimed entity scope.
"""
from urllib.parse import parse_qs,urlsplit
import user_access as ua
import user_lifecycle
import task_assignment
import access_admin
ROUTES={'/user-sessions','/user-activity','/user-transfer','/assignment-targets','/assignment-policy','/access-admin','/access-effective'}
def handle(h,c,u,path,d,current_token):
    if path=='/access-effective' and h.command=='GET':
        q=parse_qs(urlsplit(h.path).query,keep_blank_values=True)
        return h.send(access_admin.effective(c,u,int(q.get('uid',['0'])[0])))
    if path=='/access-admin':
        if h.command=='GET':return h.send(access_admin.overview(c,u))
        if h.command=='POST':
            result=access_admin.action(c,u,d);c.commit();return h.send(result)
        return h.send(None,404)
    if path=='/assignment-policy':
        if h.command=='GET':return h.send(task_assignment.overview(c,u))
        if h.command=='POST':
            result=task_assignment.configure(c,u,d);c.commit();return h.send(result)
        return h.send(None,404)
    if path=='/assignment-targets' and h.command=='GET':
        q=parse_qs(urlsplit(h.path).query,keep_blank_values=True)
        return h.send(task_assignment.effective(c,u,q.get('project',[''])[0],q.get('create',['0'])[0]=='1'))
    if path=='/user-transfer':
        if h.command=='GET':
            q=parse_qs(urlsplit(h.path).query,keep_blank_values=True);source=int(q.get('source',['0'])[0]);target=q.get('target',[''])[0]
            return h.send(user_lifecycle.preview(c,u,source,int(target) if target else None))
        if h.command=='POST':
            result=user_lifecycle.transfer(c,u,d);c.commit();return h.send(result)
        return h.send(None,404)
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
