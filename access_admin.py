"""Owner-only group management and role definitions; no permission activation."""
import user_access as ua
def overview(c,u):
    a=ua.owner(c,u)
    data=ua.overview(c,a)
    data['policy_activation']=False
    data['role_assignment']=True
    data['certified_actions']=sorted(CERTIFIED)
    data['certified_bases']=sorted(CERTIFIED_BASE)
    data['rules']=[dict(r) for r in c.execute("SELECT kind,entity,action,subject_kind,subject,effect FROM simba_access_rule ORDER BY kind,entity,action,subject_kind,subject LIMIT 2000")]
    data['scopes']=[dict(r) for r in c.execute("SELECT kind,entity,action,restricted FROM simba_access_scope ORDER BY kind,entity,action LIMIT 2000")]
    data['users']=[dict(r) for r in c.execute("SELECT id,name,role,active FROM users ORDER BY name,id")]
    return data
def action(c,u,d):
    a=ua.owner(c,u)
    if not isinstance(d,dict):raise ValueError('invalid')
    kind=d.get('kind');op=d.get('op')
    if kind=='role' and op=='assign_preview':return role_preview(c,u,d.get('uid'),d.get('role_id'))
    if kind=='role' and op=='assign':return role_assign(c,u,d)
    c.execute('SELECT id FROM workspace WHERE id=1 FOR UPDATE')
    if kind=='role':
        # Definitions can be prepared, but assignment/activation is disabled
        # until every module route has a fully tested operation contract.
        if op not in ('create','edit','disable','enable'):raise PermissionError('فعال‌سازی نقش سفارشی هنوز مجاز نیست.')
        if op!='create':
            rid=ua.key(d.get('id'))
            if c.execute('SELECT 1 FROM simba_access_role_user WHERE role_id=%s',(rid,)).fetchone() or c.execute("SELECT 1 FROM simba_access_rule WHERE subject_kind='role' AND subject=%s",(rid,)).fetchone():
                raise PermissionError('نقش دارای مجوز فعال است.')
        out=ua.role_action(c,a,d)
    elif kind=='group':
        if op not in ('create','edit','disable','enable','add_member','remove_member'):raise ValueError('invalid')
        # A group with granular rules can change data disclosure; don't expose
        # its lifecycle yet. Assignment-only group edits are independently safe.
        if op!='create':
            gid=ua.key(d.get('id'))
            r=c.execute('SELECT revision FROM simba_access_group WHERE id=%s FOR UPDATE',(gid,)).fetchone()
            if not r or type(d.get('revision')) is not int or r['revision']!=d['revision']:raise ValueError('نسخه گروه تغییر کرده است.')
            if c.execute("SELECT 1 FROM simba_access_rule WHERE subject_kind='group' AND subject=%s",(gid,)).fetchone():
                raise PermissionError('گروه دارای مجوز فعال است.')
        if op in ('add_member','remove_member'):
            uid=ua._uid(c,d.get('uid'))
            if uid['role'] in ('owner','admin'):raise PermissionError('حساب مدیریتی محفوظ است.')
            if op=='add_member':
                ua.require(uid['active']==1)
                c.execute('INSERT INTO simba_access_group_member(group_id,uid) VALUES(%s,%s) ON CONFLICT DO NOTHING',(gid,uid['id']))
            else:c.execute('DELETE FROM simba_access_group_member WHERE group_id=%s AND uid=%s',(gid,uid['id']))
            c.execute('UPDATE simba_access_group SET revision=revision+1 WHERE id=%s',(gid,))
            ua.audit(c,a['id'],'group.'+op,'group',gid,changes={'uid':uid['id']})
            out=dict(c.execute('SELECT id,name,description,manager,active,revision FROM simba_access_group WHERE id=%s',(gid,)).fetchone())
        else:out=ua.group_action(c,a,d)
    else:raise PermissionError('فعال‌سازی سیاست عمومی هنوز مجاز نیست.')
    c.execute('UPDATE workspace SET rev=rev+1 WHERE id=1')
    return out
def effective(c,u,uid):
    ua.owner(c,u)
    a=ua.actor(c,uid)
    r=c.execute("""SELECT r.id,r.name,r.active,r.actions,r.base_role FROM simba_access_role_user x
      JOIN simba_access_role r ON r.id=x.role_id WHERE x.uid=%s""",(uid,)).fetchone()
    group_ids=ua.groups(c,uid)
    group_names=[dict(x) for x in c.execute('SELECT id,name FROM simba_access_group WHERE id=ANY(%s) ORDER BY name',(list(group_ids),))]
    decisions={k:ua.decision(c,a,'workspace','workspace',k,base_allowed=True) for k in sorted(ua.ACTIONS)}
    return dict(uid=uid,native_role=a['role'],custom_role=dict(r) if r else None,groups=group_names,workspace=decisions,policy_activation=False)
# Only actions with an audited native operation path can be assigned.
# This is not a promise that every module exposes all these actions.
CERTIFIED={'view','download','export','create','edit','assign','status'}
CERTIFIED_BASE={'manager','member','viewer'}
LIMITATIONS=['نمایش و تغییر کارهای مجاز در مسیرهای آزموده‌شده',
 'فقط فیلدهای ساده و مجاز کاربرگ؛ فرمول‌ها و داده‌های مشتق‌شده محدودند',
 'دستیار آزاد، اجرای خودکار، تقویم/PWA و مسیرهای بررسی‌نشده برای حساب محدود غیرفعال‌اند',
 'مجوز موجودیت و پروژه خصوصی و محدوده ارجاع همچنان اعمال می‌شود']
def role_preview(c,u,uid,rid,lock=False):
    a=ua.owner(c,u)
    ua.require(type(uid) is int and uid>0)
    target=c.execute('SELECT id,name,role,active FROM users WHERE id=%s'+(' FOR UPDATE' if lock else ''),(uid,)).fetchone()
    if not target or target['active']!=1 or target['role'] in ('owner','admin') or (rid is not None and target['role'] not in CERTIFIED_BASE):raise PermissionError('حساب برای نقش فعال مجاز نیست.')
    current=c.execute('SELECT role_id FROM simba_access_role_user WHERE uid=%s',(uid,)).fetchone()
    current_id=current['role_id'] if current else None
    if rid is None:
        role=None;actions=ua.CEILING[target['role']]
    else:
        rid=ua.key(rid)
        role=c.execute("SELECT id,name,base_role,actions,revision,active FROM simba_access_role WHERE id=%s"+(' FOR SHARE' if lock else ''),(rid,)).fetchone()
        if not role or not role['active'] or role['base_role']!=target['role']:raise PermissionError('نقش با نقش پایه فعلی سازگار نیست.')
        actions=set(role['actions'])
        if 'view' not in actions or not actions<=CERTIFIED or not actions<=ua.CEILING[target['role']]:
            raise PermissionError('این نقش دارای مجوزهای بررسی‌نشده است و فعلاً قابل تخصیص نیست.')
        if actions&{'assign','status'} and 'edit' not in actions:raise ValueError('ارجاع و وضعیت به مجوز ویرایش نیاز دارند.')
    # Existing group/entity policy may further narrow actual rights; never
    # claim that these global actions bypass a denied record or project.
    subjects={('user',str(uid)),('role',target['role'])}|{('group',g) for g in ua.groups(c,uid)}
    if rid:subjects.add(('role',rid))
    effective={}
    for k in sorted(ua.ACTIONS):
        needed={'view',k};okay=needed<=set(actions)
        reason='native_and_role' if okay else 'role_ceiling'
        if okay:
            for perm in needed:
                matching=[r for r in c.execute("SELECT subject_kind,subject,effect FROM simba_access_rule WHERE kind='workspace' AND entity='workspace' AND action=%s",(perm,)) if (r['subject_kind'],r['subject']) in subjects]
                restricted=c.execute("SELECT restricted FROM simba_access_scope WHERE kind='workspace' AND entity='workspace' AND action=%s",(perm,)).fetchone()
                if any(r['effect']=='deny' for r in matching):okay=False;reason='explicit_deny';break
                if restricted and restricted['restricted'] and not any(r['effect']=='allow' for r in matching):okay=False;reason='restricted';break
        effective[k]={'allowed':okay,'reason':reason}
    return dict(uid=uid,user=target['name'],base_role=target['role'],current_role=current_id,
      role_id=rid,role_name=role['name'] if role else 'نقش پایه',
      role_revision=role['revision'] if role else None,actions=sorted(actions),
      effective=effective,limitations=LIMITATIONS if role else ['نقش پایه بازمی‌گردد؛ محدودیت‌های گروه، پروژه، موجودیت و ارجاع همچنان معتبرند.'],custom=bool(role),requires_relogin=True)
def role_assign(c,u,d):
    ua.owner(c,u)
    if d.get('confirmed') is not True:raise ValueError('تأیید صریح لازم است.')
    # Lock account before the workspace: current web/worker transactions
    # already hold account locks before canonical workspace mutations.
    uid=d.get('uid');ua.require(type(uid) is int and uid>0)
    c.execute('SELECT id FROM users WHERE id=%s FOR UPDATE',(uid,))
    c.execute('SELECT id FROM workspace WHERE id=1 FOR UPDATE')
    pre=role_preview(c,u,uid,d.get('role_id'),lock=True)
    if set(d)-{'kind','op','uid','role_id','expected_role','role_revision','confirmed'}:raise ValueError('invalid')
    if 'expected_role' not in d or 'role_revision' not in d:raise ValueError('preview required')
    if d['expected_role']!=pre['current_role'] or d['role_revision']!=pre['role_revision']:raise ValueError('نقش یا حساب پس از پیش‌نمایش تغییر کرده است.')
    if pre['current_role']==pre['role_id']:return dict(ok=True,changed=False)
    ua.role_action(c,u,dict(op='assign',uid=pre['uid'],role_id=pre['role_id']))
    c.execute('UPDATE workspace SET rev=rev+1 WHERE id=1')
    return dict(ok=True,changed=True)
