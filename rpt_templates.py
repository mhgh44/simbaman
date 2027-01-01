"""Starter definitions. No synthetic data or inflated metrics."""
def m(id,op,field=None,label=None):
    v={'id':id,'op':op}
    if field:v['field']=field
    if label:v['label']=label
    return v
TASK_COL=['id','title','project','assignee','creator','workflow_state','due','done','overdue','estimate_hours','actual_hours']
TEAM=[m('assigned','count',label='تعداد کارها'),m('finished','count_true','done','تکمیل'),m('late','count_true','overdue','عقب‌افتاده'),m('missing_due','count_true','no_due','بدون موعد'),m('blocked_n','count_true','blocked','مانع مجاز'),m('estimated','sum','estimate_hours','تخمین ساعت'),m('actual','sum','actual_hours','ثبت ساعت'),m('ontime','on_time_rate')]
def task(group=None,filters=None,metrics=None,chart='bar'):
    return {'source':'tasks','columns':TASK_COL,'filters':filters or [],'group':group or [],'metrics':metrics or TEAM,'chart':chart}
def templates():
    return [
        {'id':'team','title':'تیم و توزیع کار','spec':task(['assignee']),'note':'گروه‌بندی بر نام؛ بدون رتبه‌بندی افراد.'},
        {'id':'project','title':'پیشرفت پروژه (اختیاری)','spec':task(['project'],metrics=[m('count_p','progress_count'),m('estimate_p','progress_estimate'),m('manual_p','progress_manual'),m('weight_p','progress_weight'),m('sub_p','progress_subtasks')]),'note':'روش‌ها مستقل و داده ناقص مشخص است.'},
        {'id':'analysis','title':'تحلیل؛ بر اساس برچسب','spec':task(['workflow_state'],[{'field':'tags','op':'contains','value':'تحلیل'}]),'note':'برچسب یا وضعیت باید معادل فرآیند واقعی تیم تنظیم شود.'},
        {'id':'dev','title':'توسعه؛ بر اساس برچسب','spec':task(['workflow_state'],[{'field':'tags','op':'contains','value':'توسعه'}]),'note':'قابل تغییر بر اساس گردش کار.'},
        {'id':'qa','title':'تست؛ بر اساس برچسب','spec':task(['workflow_state'],[{'field':'tags','op':'contains','value':'تست'}]),'note':'قابل تغییر بر اساس گردش کار.'},
        {'id':'bugs','title':'باگ و شدت؛ کاربرگ','requires_sheet':True,'note':'کاربرگ و ستون شدت واقعی را انتخاب کنید؛ داده نمونه ساخته نمی‌شود.'},
        {'id':'capacity','title':'ظرفیت اسپرینت','spec':{'source':'capacity','columns':['id','member','sprint','starts','ends','hours'],'group':['member'],'metrics':[m('cap','sum','hours','ساعت ظرفیت')],'chart':'bar'},'note':'فقط ظرفیت ثبت‌شده، نه رتبه یا برآورد عملکرد.'},
        {'id':'docs','title':'اسناد پروژه','spec':{'source':'docs','columns':['id','title','project','status','created'],'group':['project'],'metrics':[m('docs_n','count',label='اسناد مجاز')],'chart':'bar'}},
        {'id':'automation','title':'عملکرد اتوماسیون شخصی','spec':{'source':'automation','columns':['id','rule','status','created','duration'],'group':['status'],'metrics':[m('runs','count',label='اجراها'),m('avg_d','avg','duration','میانگین زمان ساعت')],'chart':'donut'}},
    ]

# Dashboard packs are definitions only; creation explicitly requested by the actor.
DASH_NAMES={
 'team':('تیم و توزیع کار','تعداد، تکمیل، تأخیر و زمان بر اساس مسئول؛ بدون رتبه‌بندی.'),
 'project':('پروژه‌ها و پیشرفت','روش‌های شمارش و تخمین جداگانه؛ اطلاعات برنامه و نقاط عطف ثبت‌شده.'),
 'analysis':('نیازمندی و تحلیل','کارها بر اساس برچسب قابل تنظیم تیم؛ کار بدون موعد و مانع.'),
 'dev':('توسعه','کارها توسعه بر اساس برچسب قابل تنظیم و زمان ثبت‌شده.'),
 'qa':('تست و پذیرش','کارها تست بر اساس برچسب قابل تنظیم و وضعیت.'),
 'bugs':('باگ‌ها و تأخیر','کارهای عقب‌افتاده و مانع؛ انتخاب اختیاری کاربرگ واقعی و ستون شدت.'),
 'capacity':('ظرفیت اعضا','ظرفیت اسپرینت ثبت‌شده و تخمین/زمان ثبت‌شده به تفکیک عضو.'),
 'docs':('مستندات و دانش','اسناد مجاز بر اساس پروژه و وضعیت با جزئیات.'),
 'automation':('اجرای اتوماسیون','فقط اجرای مجاز قوانین خود کاربر و وضعیت/زمان اجرا.'),
}
def dashboard_templates():
    return [{'id':k,'title':v[0],'note':v[1],'tag':{'analysis':'تحلیل','dev':'توسعه','qa':'تست'}.get(k),'sheet_optional':k=='bugs'} for k,v in DASH_NAMES.items()]
def simple(source,columns,group,metrics,chart='bar'):
    return {'source':source,'columns':columns,'group':group,'metrics':metrics,'chart':chart}
def dashboard_pack(key,tag=None,sheet=None,field=None):
    if key not in DASH_NAMES:raise ValueError('قالب نامعتبر است.')
    count=[m('n','count')]
    bystate=task(['workflow_state'],metrics=count)
    overdue=task(['assignee'],filters=[{'field':'overdue','op':'eq','value':True}],metrics=count)
    blocked=task(['assignee'],filters=[{'field':'blocked','op':'eq','value':True}],metrics=count)
    time=task(['assignee'],metrics=[m('estimate','sum','estimate_hours'),m('actual','sum','actual_hours')])
    if key=='team':return [('کار بر حسب مسئول',task(['assignee'])),('تأخیر بر حسب مسئول',overdue),('تخمین و زمان واقعی',time)]
    if key=='project':
        return [('پیشرفت بر حسب پروژه',task(['project'],metrics=[m('count_p','progress_count'),m('estimate_p','progress_estimate'),m('manual_p','progress_manual'),m('weight_p','progress_weight'),m('sub_p','progress_subtasks')],chart='table')),('پروژه و تاریخ برنامه',simple('projects',['title','planned_start','planned_end','archived'],[],count,'table')),('نقاط عطف',simple('milestones',['title','project','due','done'],['project'],[m('milestone_p','progress_milestones')],'bar'))]
    if key in ('analysis','dev','qa'):
        if not isinstance(tag,str) or not tag.strip() or len(tag)>80:raise ValueError('برچسب تیم را تعیین کنید.')
        f=[{'field':'tags','op':'contains','value':tag.strip()}]
        return [('وضعیت کارها · '+tag,task(['workflow_state'],f,count)),('مسئولان · '+tag,task(['assignee'],f)),('عقب‌افتاده · '+tag,task(['assignee'],f+[{'field':'overdue','op':'eq','value':True}],count))]
    if key=='bugs':
        out=[('کارها عقب‌افتاده (کل دامنه)',overdue),('کارها دارای مانع (کل دامنه)',blocked)]
        if sheet and field:out.append(('باگ‌ها بر اساس ستون انتخابی',dict(simple('sheet',['id',field],[field],count,'table'),sheet=sheet)))
        return out
    if key=='capacity':return [('ظرفیت اعضا',simple('capacity',['member','sprint','starts','ends','hours'],['member'],[m('cap','sum','hours')])),('تخمین و زمان ثبت‌شده',time)]
    if key=='docs':return [('اسناد بر اساس پروژه',simple('docs',['title','project','status','created'],['project'],count)),('اسناد بر اساس وضعیت',simple('docs',['title','project','status','created'],['status'],count,'donut'))]
    return [('اجرای قوانین بر اساس وضعیت',simple('automation',['rule','status','created','duration'],['status'],count,'donut')),('اجرا و میانگین مدت هر قانون',simple('automation',['rule','status','created','duration'],['rule'],[m('n','count'),m('avg_d','avg','duration')],'table'))]
