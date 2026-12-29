"""Cell CAS within row locks, same field normalization as imports and paste."""
from . import store
import workbook as wb
import user_enforce as ue
def edit(c,u,d,strict=False):
    sid=wb.ident(d['sheet']);rid=wb.ident(d['row']);fid=wb.ident(d['field'])
    if u['role'] not in wb.WRITE:raise PermissionError()
    wb.scope(c,u,sid)
    if not wb.row_allowed(c,u,sid,rid):raise PermissionError()
    fields=wb.defs(c,sid);i,f=wb.fields_map(fields)[fid]
    if ue.engaged(c,u):
        # Unique checks can act as a hidden-row oracle; reference and computed
        # fields require complete source ACL validation before editing.
        if f['type'] not in ue.SIMPLE or f['settings'].get('unique') or not (ue.sheet(c,u,sid,'edit') and ue.record(c,u,sid,rid,'edit') and ue.column(c,u,sid,fid,'edit')):raise PermissionError()
    if f['type'] in wb.types.READONLY:raise ValueError()
    if f['settings'].get('unique') or f['type']=='relation':
        c.execute('SELECT pg_advisory_xact_lock(735128,hashtext(%s))',(sid+':'+fid,))
    row=c.execute('SELECT cells FROM sheet_records WHERE sheet=%s AND row_key=%s FOR UPDATE',(sid,rid)).fetchone()
    if not row:raise store.Conflict()
    current=store.version(c,'records',rid,sid)['version']
    old=row['cells'][i]
    if (strict and (type(d.get('version')) is not int or d['version']!=current)) or d.get('expected')!=old:raise store.Conflict(current,'cell_conflict')
    value=wb.normalized(f,d['value'])
    if f['settings'].get('required') and value=='':raise ValueError()
    if f['settings'].get('unique') and value!='' and c.execute('SELECT 1 FROM sheet_records WHERE sheet=%s AND row_key<>%s AND cells->>%s=%s LIMIT 1',(sid,rid,i,value)).fetchone():raise ValueError()
    wb.validate_reference(c,u,sid,f,value)
    if f['type']=='relation':
        rows=((r['row_key'],r['cells']) for r in c.execute("SELECT row_key,cells FROM sheet_records WHERE sheet=%s",(sid,))) if f['settings'].get('cardinality') in ('one_to_one','one_to_many') else ()
        wb.relation_check(c,u,sid,f,value,rid,rows,fields)
    if old!=value:
        c.execute("UPDATE sheet_records SET cells=jsonb_set(cells,ARRAY[%s::text],to_jsonb(%s::text),false) WHERE sheet=%s AND row_key=%s",(i,value,sid,rid))
        wb.audit(c,sid,rid,fid,u,old,value)
        rev=store.bump(c)
    else:rev=c.execute('SELECT rev FROM workspace WHERE id=1').fetchone()['rev']
    return dict(ok=True,rows=[],version=store.version(c,'records',rid,sid)['version'],rev=rev,normalization=[] if value==d['value'] else [dict(row=rid,field=fid,value=value)])
