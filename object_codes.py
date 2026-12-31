"""Human-readable, server-assigned display codes; internal identifiers remain canonical."""
from pathlib import Path

def ensure(db):
    # Already installed migrations do not reacquire global DDL locks during routine restarts.
    if db.execute("""SELECT count(*)=2 AS installed FROM pg_trigger
          WHERE NOT tgisinternal AND ((tgname='simba_project_code_insert_trg' AND tgrelid='public.projects'::regclass)
          OR (tgname='simba_entity_code_write_trg' AND tgrelid='public.entities'::regclass))""").fetchone()['installed']:
        return
    db.execute(Path(__file__).with_name('object_codes.sql').read_text(encoding='utf-8'))

def state_maps(db,projects,obj):
    """Only call after the normal ACL-projected state is built; never return historical aliases."""
    pids=[int(p['id']) for p in projects]
    pmap={str(r['project']):r['code'] for r in db.execute(
        'SELECT project,code FROM simba_project_code WHERE project=ANY(%s::bigint[])',(pids,))}
    result={'docs':{},'sheets':{}}
    for kind in result:
        wanted={x['id']:pmap.get(str(x.get('project') or ''),'GEN') for x in obj.get(kind,[])
                if not x.get('project') or str(x['project']) in pmap}
        if not wanted:continue
        for r in db.execute('SELECT entity_id,prefix,code FROM simba_entity_code WHERE kind=%s AND entity_id=ANY(%s::text[])',
                (kind,list(wanted))):
            if wanted.get(r['entity_id'])==r['prefix']:
                result[kind][r['entity_id']]=r['code']
    return pmap,result
