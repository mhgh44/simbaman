"""Starter definitions. No synthetic data or inflated metrics."""
def m(id,op,field=None,label=None):
    v={'id':id,'op':op}
    if field:v['field']=field
    if label:v['label']=label
    return v
TASK_COL=['id','title','project','assignee','workflow_state','due','done','overdue','estimate_hours','actual_hours']
TEAM=[m('assigned','count',label='تعداد وظایف'),m('finished','count_true','done','تکمیل'),m('late','count_true','overdue','عقب‌افتاده'),m('missing_due','count_true','no_due','بدون موعد'),m('blocked_n','count_true','blocked','مانع مجاز'),m('estimated','sum','estimate_hours','تخمین ساعت'),m('actual','sum','actual_hours','ثبت ساعت'),m('ontime','on_time_rate')]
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
