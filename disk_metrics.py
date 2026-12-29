import json,time
from pathlib import Path
def read(db):
    result=json.loads(Path('/var/lib/simba-measure/status.json').read_text())
    history=result.pop('history')
    result['trend']=list({x[0]//86400:x for x in history}.values())
    result['stale']=time.time()-result['ts']>2000
    result['database']=db.execute('select pg_database_size(current_database()) as bytes').fetchone()['bytes']
    result['tables']=db.execute("""select relname,pg_total_relation_size(relid) as bytes,pg_indexes_size(relid) as idx,n_live_tup as rows from pg_stat_user_tables where schemaname='public' order by bytes desc""").fetchall()
    result['projects']=db.execute("""select coalesce(p.title,'بدون پروژه') as name,count(*) as items,sum(octet_length(e.payload::text))::bigint as bytes from entities e left join projects p on p.id::text=e.payload->>'project' group by p.id,p.title order by bytes desc""").fetchall()
    result['documents']=db.execute('''SELECT e.title,coalesce(p.title,'بدون پروژه') AS project,
            coalesce(pg_column_size(n.blocks),0)::bigint AS native,
            coalesce(pg_column_size(l.blocks),0)::bigint AS legacy
        FROM entities e LEFT JOIN projects p ON p.id::text=e.payload->>'project'
        LEFT JOIN native_doc_blocks n ON n.doc=e.id LEFT JOIN editor_documents l ON l.doc=e.id
        WHERE e.kind='docs' AND (n.doc IS NOT NULL OR l.doc IS NOT NULL)
        ORDER BY coalesce(pg_column_size(n.blocks),0)::bigint+coalesce(pg_column_size(l.blocks),0) DESC LIMIT 25''').fetchall()
    return result
