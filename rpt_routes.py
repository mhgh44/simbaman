"""Report HTTP seam. Every route validates native and granular source permissions."""
import rpt_dashboards as dash,rpt_query as qry,rpt_templates as presets
ROUTES={'/rpt','/rpt-schedule'}
def handle(h,c,u,path,d):
    if path=='/rpt-schedule':
        try:import rpt_delivery
        except ImportError:return h.send({'error':'زمان‌بندی هنوز در دسترس نیست.'},503)
        result=rpt_delivery.handle(c,u,d if h.command!='GET' else {'op':'list'})
        c.commit();return h.send(result)
    if h.command=='GET':
        out=dash.list_all(c,u);out['templates']=presets.templates();out['dashboard_templates']=presets.dashboard_templates();return h.send(out)
    if h.command!='POST':return h.send(None,405)
    op=d.get('op')
    if op=='field_impact':return h.send(dash.field_impact(c,u,d['sheet'],d['field']))
    if op=='dashboard_template':result=dash.dashboard_template(c,u,d)
    elif op=='report_save':result=dash.report_save(c,u,d)
    elif op=='dashboard_save':result=dash.dashboard_save(c,u,d)
    elif op in ('archive','restore','clone','share'):result=dash.control(c,u,d)
    elif op in ('run','drill','export'):
        action='export' if op=='export' else 'view'
        if d.get('report'):
            r,spec=dash.saved_spec(c,u,d['report'],action,d.get('dashboard'),d.get('common'))
            title=r['title']
            report_rev=r['rev']
            if d.get('report_rev') is not None and d['report_rev']!=report_rev:return h.send({'error':'گزارش تغییر کرده است؛ ابتدا دوباره اجرا کنید.'},409)
            dashboard_rev=None
            if d.get('dashboard'):
                db=dash._get(c,u,d['dashboard'],'dashboard',action)
                dashboard_rev=db['rev']
                if d.get('dashboard_rev') is not None and d['dashboard_rev']!=dashboard_rev:return h.send({'error':'داشبورد تغییر کرده است؛ ابتدا دوباره اجرا کنید.'},409)
        else:
            spec=d['spec'];title=spec.get('title','گزارش سیمبا')
        args={'drill':d.get('drill')} if op=='drill' else {}
        if op!='export':args.update(limit=d.get('limit',100),offset=d.get('offset',0))
        result=qry.run(c,u,spec,action=action,**args)
        if d.get('report'):
            result['report_rev']=report_rev
            result['dashboard_rev']=dashboard_rev
        if op=='export':
            try:import rpt_exports
            except ImportError:return h.send({'error':'خروجی هنوز در دسترس نیست.'},503)
            kind=rpt_exports.normalize_kind(d['kind'])
            raw=rpt_exports.export_report(result,kind,filters=spec.get('filters'),title=title,chart=d.get('chart'))
            return h.send(raw,200,rpt_exports.CONTENT_TYPES[kind],extra_headers={'Content-Disposition':rpt_exports.content_disposition(kind,title)})
        return h.send(result)
    else:raise ValueError('عملیات گزارش نامعتبر')
    c.commit();return h.send(result)
