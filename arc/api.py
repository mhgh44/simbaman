import user_enforce as ue
"""Versioned JSON command surface, authenticated by the existing session middleware."""
import re
from . import store,tasks,cells
from .validation import check,checkstate
import workbook as wb
def narrow(path,d):
    return (path=='/workbook-action' and d.get('action')=='cell') or (path.startswith('/api/v1/tasks/') and d.get('action')=='patch') or path.startswith('/api/v1/cells/')
def lock(c,path,d):
    c.execute('SELECT pg_advisory_xact_lock_shared(735126)' if narrow(path,d) else 'SELECT pg_advisory_xact_lock(735126)')
def sheet(c,u,x,d,get):
    check(u['role'] in wb.WRITE,403)
    v=store.version(c,'sheets',x)
    action='read' if get else d['action']
    if action=='create':
        if v:raise store.Conflict(None,'reserved_id')
        check(d['version']==0)
        cols=d['cols']
        check(isinstance(cols,list) and 1<=len(cols)<=200)
        s=dict(id=x,title=d['title'],project=d.get('project',''),rows=[],rowIds=[],cols=cols,colIds=[wb.new_id() for _ in cols],formats=['text']*len(cols))
    elif action=='restore':
        check(u['role'] in wb.DELETE,403)
        check(v and v['deleted_at'] and v['archived'] and 'rows' in v['archived'],404)
        s=v['archived']
    else:
        wb.scope(c,u,x)
        if get:
            fields=wb.defs(c,x)
            if ue.engaged(c,u):fields,_=ue.project_fields(c,u,x,fields)
            return dict(id=x,version=v['version'],fields=fields,title=wb.scope(c,u,x)['title'])
        s=store.one(c,'sheets',x)
    check(tasks.visible(c,u,s),403)
    if type(d['version']) is not int or (v and v['version']!=d['version']):raise store.Conflict(v and v['version'])
    if action=='delete':
        check(u['role'] in wb.DELETE,403)
        if c.execute('SELECT 1 FROM task_index WHERE sheet=%s',(x,)).fetchone():raise store.Conflict(None,'linked')
        wb.guard_legacy(c,u,{'sheets':[s]},{'sheets':[]})
        import relation_lifecycle as rel_life
        rel_life.before_delete(c,'sheets',x,u)
        c.execute("DELETE FROM entities WHERE kind='sheets' AND id=%s",(x,))
        rel_life.refresh(c)
        c.execute("UPDATE arc.objects SET archived=%s WHERE kind='sheets' AND scope='' AND id=%s",(store.Jsonb(s),x))
        rev=store.bump(c)
    else:
        check(action in ('create','rename','restore'))
        if action=='rename':s['title']=d['title']
        if action=='restore':c.execute("DELETE FROM wb_sheet_tombstone WHERE sheet=%s",(x,))
        if action=='create':wb.guard_legacy(c,u,{'sheets':[]},{'sheets':[s]})
        checkstate(dict(tasks=[],docs=[],sheets=[s]),dict(tasks=[],docs=[],sheets=[]),u['role'],c)
        rev=store.save_one(c,'sheets',s)
    return dict(ok=True,rev=rev,id=x,version=store.version(c,'sheets',x)['version'])
def route(app,c,u,path,d):
    get=app.command=='GET'
    check(get or app.command=='POST',404)
    parts=path.split('/')[3:]
    check(len(parts)>=2 and all(re.fullmatch('[a-zA-Z0-9_-]{1,64}',s) for s in parts),404)
    kind,x,*args=parts
    def call():
        if kind=='tasks' and not args:
            return tasks.read(c,u,x) if get else tasks.mutate(c,u,x,d)
        if kind=='cells' and len(args)==2 and not get:
            return cells.edit(c,u,dict(d,sheet=x,row=args[0],field=args[1]),True)
        if kind=='records' and not get and len(args)<=1:
            wb.scope(c,u,x)
            if args:
                rid=args[0]
                check(wb.row_allowed(c,u,x,rid),403)
                meta=store.version(c,'records',rid,x)
                check(meta and not meta['deleted_at'],404)
                if type(d.get('version')) is not int or meta['version']!=d['version']:raise store.Conflict(meta['version'])
                check(d['action']=='delete')
                answer=wb.action(c,u,dict(sheet=x,row=rid,action='deleterow'))
            else:
                check(d['action']=='create')
                meta=store.version(c,'sheets',x)
                if type(d.get('version')) is not int or meta['version']!=d['version']:raise store.Conflict(meta['version'])
                answer=wb.action(c,u,dict(sheet=x,action='addrow',values=d.get('values',{})))
                if not answer.get('error'):rid=answer['rows'][0]
            if answer.get('error'):raise store.Conflict(None,'linked_or_invalid')
            return dict(id=rid,ok=True,version=store.version(c,'records',rid,x)['version'],rev=answer['rev'])
        if kind=='records' and len(args)==1 and get:
            return dict(wb.record_details(c,u,x,args[0]),version=store.version(c,'records',args[0],x)['version'])
        if kind=='sheets' and not args:return sheet(c,u,x,d,get)
        check(False,404)
    result=call() if get else store.once(c,u,path,d,call)
    c.commit()
    return app.send(result)
