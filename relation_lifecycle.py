"""Transactional lifecycle hooks for canonical Simba writes; no network."""
from psycopg.types.json import Jsonb
import relation_engine as rel
from arc import store
NATIVE_LOCK=735129
def installed(c):
    return bool(c.execute("SELECT to_regclass('public.rel_edge') IS NOT NULL AS ok").fetchone()['ok'])
def current_actor(c):
    uid=c.execute("SELECT current_setting('simba.actor',true) AS uid").fetchone()['uid']
    if not uid or not uid.isdigit() or int(uid)<=0:raise PermissionError('حذف مورد دارای ارتباط نیازمند هویت معتبر است.')
    return {'id':int(uid)}
def _refs_with_links(c,refs):
    if not installed(c):return []
    return [r for r in refs if c.execute("""SELECT 1 FROM rel_edge WHERE NOT native AND state='active' AND
      ((source_kind,source_scope,source_id)=(%s,%s,%s) OR (target_kind,target_scope,target_id)=(%s,%s,%s)) LIMIT 1""",(*r,*r)).fetchone()]
def before_delete(c,kind,id_,actor=None,archive=False):
    if not installed(c):return
    r={'kind':{'tasks':'task','docs':'document','sheets':'sheet','project':'project'}[kind],'id':str(id_)}
    if not _refs_with_links(c,rel.child_refs(c,r)):return
    try:rel.prepare_delete_tree(c,actor or current_actor(c),r,archive=archive)
    except rel.ConflictError:raise store.Conflict(None,'relation_restrict')
def before_removed(c,kind,scope,ids,actor=None):
    if not ids or not installed(c):return
    refs=_refs_with_links(c,[(kind,scope,i) for i in ids])
    if not refs:return
    user=actor or current_actor(c)
    for r in refs:
        try:rel.prepare_delete(c,user,rel.obj(r))
        except rel.ConflictError:raise store.Conflict(None,'relation_restrict')
def before_sheet_write(c,s):
    if not installed(c):return False
    sid=s['id'];existing={r['row_key'] for r in c.execute('SELECT row_key FROM sheet_records WHERE sheet=%s',(sid,))}
    ids=set(s.get('rowIds',['r'+str(i) for i in range(len(s.get('rows',[])))]))
    before_removed(c,'record',sid,existing-ids)
    # Any full update of a sheet with native relation fields can change projection.
    return bool(c.execute("SELECT 1 FROM wb_field WHERE sheet=%s AND type='relation' UNION ALL SELECT 1 FROM rel_edge WHERE native AND source_kind='record' AND source_scope=%s AND state='active' LIMIT 1",(sid,sid)).fetchone())
def before_blocks(c,doc,blocks):
    if not installed(c):return False
    old=rel.doc_knowledge.native_blocks(c,doc) or []
    ids=lambda seq:{b['id'] for b in seq if isinstance(b,dict) and isinstance(b.get('id'),str)}
    before_removed(c,'block',doc,ids(old)-ids(blocks))
    return any(isinstance(b,dict) and b.get('type')=='embeddedSheet' for b in old+blocks)
def before_doc_tree(c,u,nodes,node,op):
    if not installed(c) or op not in ('archive','trash'):return
    stack=[node['id']];seen=set()
    while stack:
        i=stack.pop()
        if i in seen:continue
        seen.add(i);n=nodes.get(i)
        if n and n['kind']=='document':before_delete(c,'docs',i,u,archive=True)
        stack.extend(x['id'] for x in nodes.values() if x.get('parent')==i)
def changed_native(before,after,kind):
    if before is None or after is None:return True
    keys=('project','uid','doc','sheet') if kind=='tasks' else ('project',)
    return any(before.get(k)!=after.get(k) for k in keys)
def refresh(c):
    if not installed(c):return
    # Serial projection lock distinct from canonical advisory lock; never
    # upgrade the shared 735126 lock held by independent narrow edits.
    c.execute('SELECT pg_advisory_xact_lock(%s)',(NATIVE_LOCK,))
    return rel.migrate_native(c,locked=True)
