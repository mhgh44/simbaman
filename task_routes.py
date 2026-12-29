"""Authenticated professional-task HTTP API."""
from urllib.parse import parse_qs,urlsplit
import task_filter as tf
import task_core as core,task_schedule as schedule,task_planning as planning,task_discussion as discussion,task_runtime as runtime
ROUTES={'/task-filter-meta','/task-filter-query','/task-filter-presets','/task-core','/task-core-action','/task-discussion','/task-discussion-thread','/task-comment-history','/task-timeline','/task-attachment','/task-mentions','/task-time','/task-recurrence','/task-active-timer','/task-fields','/task-field-defs','/task-plan','/project-planning','/task-template','/task-template-preview','/task-template-apply'}
WRITES={'/task-filter-query','/task-filter-presets','/task-core-action','/task-discussion','/task-time','/task-recurrence','/task-fields','/task-field-defs','/task-plan','/project-planning','/task-template','/task-template-preview','/task-template-apply'}

def _taskaudit(c,u,task,kind,before,after):
    if before==after:return
    t=runtime.authorize(c,u,task)
    p=str(t.get('project') or '')
    discussion.audit_event(c,task,p,p,u['id'],'web',kind,{'value':{'before':before,'after':after}})

def handle(h,c,u,path,d):
    q=parse_qs(urlsplit(h.path).query,keep_blank_values=True)
    arg=lambda k,default=None:q.get(k,[default])[0]
    task=arg('task')
    try:
        if h.command=='GET':
            if path=='/task-filter-meta':out=tf.metadata(c,u)
            elif path=='/task-filter-presets':out=tf.presets(c,u)
            elif path=='/task-core':out=core.get(c,u,project=(None if arg('project') in (None,'all') else arg('project')),task_id=arg('id'),time_totals=schedule.totals)
            elif path=='/task-discussion':out=discussion.get(c,u,task,before_thread=arg('before_thread'),before_event=arg('before_event'))
            elif path=='/task-discussion-thread':out=discussion.thread_page(c,u,task,arg('thread'),after=arg('after'),limit=int(arg('limit',50)))
            elif path=='/task-comment-history':out=discussion.comment_history(c,u,task,arg('thread'),arg('comment'))
            elif path=='/task-timeline':out=discussion.audit_timeline(c,u,task,before=arg('before'),limit=int(arg('limit',50)),deleted=arg('deleted')=='1')
            elif path=='/task-attachment':
                result=discussion.file(c,u,task,arg('file'),inline=arg('inline')=='1')
                headers={k:v for k,v in result['headers'].items() if k.lower()!='cache-control'}
                return h.send(result['body'],kind=result['content_type'],extra_headers=headers)
            elif path=='/task-mentions':out=discussion.mention_candidates(c,u,task,arg('q',''),limit=int(arg('limit',20)))
            elif path=='/task-time':out=schedule.time_get(c,u,task,authorize=runtime.authorize,limit=int(arg('limit',100)),offset=int(arg('offset',0)))
            elif path=='/task-active-timer':out=schedule.time_active(c,u,authorize=runtime.authorize)
            elif path=='/task-recurrence':out=schedule.recurrence_get(c,u,task,authorize=runtime.authorize)
            elif path=='/task-fields':out=planning.get_task_fields(c,u,task)
            elif path=='/task-field-defs':out=planning.list_fields(c,u,arg('project'),include_archived=arg('archived')=='1')
            elif path=='/task-plan':out=planning.get_task_plan(c,u,task) if task else planning.list_task_plans(c,u,arg('project','all'),after=arg('after'),limit=int(arg('limit',500)))
            elif path=='/project-planning':out=planning.read_project(c,u,arg('project'),task_metrics=runtime.metrics)
            elif path=='/task-template':out=planning.get_template(c,u,arg('id'),include_archived=arg('archived')=='1') if arg('id') else planning.list_templates(c,u,arg('project'),include_archived=arg('archived')=='1')
            else:return h.send(None,404)
            return h.send(out)
        if h.command!='POST' or path not in WRITES:return h.send(None,404)
        with c.transaction():
            if path=='/task-filter-query':out=tf.query(c,u,d)
            elif path=='/task-filter-presets':out=tf.preset_action(c,u,d)
            elif path=='/task-core-action':
                out=runtime.core_action(c,u,d)
                if d.get('op') in ('parent_set','parent_move','detach','dependency_add','dependency_remove','temporal_add','temporal_update','temporal_remove','people_set','follow','project_move'):
                    import relation_lifecycle as rel_life
                    rel_life.refresh(c)
            elif path=='/task-discussion':
                runtime.authorize(c,u,d.get('task'),True)
                out=discussion.action(c,u,d,channel='web')
            elif path=='/task-time':
                tid=d.get('task')
                before=schedule.totals(c,tid) if tid and runtime.authorize(c,u,tid,True) else None
                out=schedule.time_act(c,u,d,authorize=runtime.authorize)
                if before is not None:_taskaudit(c,u,tid,'task_time',before,{'totals':schedule.totals(c,tid),'operation':d.get('action')})
            elif path=='/task-recurrence':
                tid=d.get('task')
                before=schedule.recurrence_get(c,u,tid,authorize=runtime.authorize)
                out=schedule.recurrence_act(c,u,d,authorize=runtime.authorize)
                _taskaudit(c,u,tid,'task_recurrence',before,out)
            elif path=='/task-fields':
                tid=d.get('task')
                before=planning.get_task_fields(c,u,tid)
                out=planning.set_task_fields(c,u,tid,d.get('values'),d.get('rev'),require_all=d.get('require_all') is True)
                _taskaudit(c,u,tid,'task_custom_fields',before,out)
            elif path=='/task-field-defs':out=planning.field_action(c,u,d)
            elif path=='/task-plan':
                tid=d.get('task')
                before=planning.get_task_plan(c,u,tid)
                out=planning.set_task_plan(c,u,d)
                _taskaudit(c,u,tid,'task_plan',before,out)
            elif path=='/project-planning':out=planning.project_action(c,u,d)
            elif path=='/task-template':out=planning.template_action(c,u,d)
            elif path=='/task-template-preview':out=planning.preview_template(c,u,d)
            elif path=='/task-template-apply':out=planning.instantiate_template(c,u,d,runtime.instantiate)
        c.commit()
        return h.send(out)
    except core.TaskError as e:
        c.rollback();return h.send({'error':e.message},e.status)
    except (planning.ConflictError,discussion.ConflictError) as e:
        c.rollback();return h.send({'error':'داده تغییر کرده یا پروژه آرشیو است؛ صفحه را به‌روزرسانی کنید.'},409)
    except PermissionError:
        c.rollback();return h.send({'error':'دسترسی ندارید یا مورد در دسترس نیست.'},403)
    except (TypeError,KeyError,ValueError,OverflowError,RecursionError):
        c.rollback();return h.send({'error':'اطلاعات نامعتبر است؛ ورودی را بررسی کنید.'},400)
