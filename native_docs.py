"""Native block documents; original legacy editor data remains intact."""
import hashlib,json,re
from psycopg.types.json import Jsonb
TYPES={'paragraph','header','list','code','table','delimiter','checklist','quote','attachment'}
def ensure(c):
    c.execute('CREATE TABLE IF NOT EXISTS native_doc_blocks(doc TEXT PRIMARY KEY, rev BIGINT NOT NULL, blocks JSONB NOT NULL)')
def fingerprint(doc):
    return hashlib.sha256(json.dumps([doc['title'],doc['body']],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def get(c,doc):
    native=c.execute('SELECT rev,blocks FROM native_doc_blocks WHERE doc=%s',(doc['id'],)).fetchone()
    legacy=c.execute('SELECT rev,blocks FROM editor_documents WHERE doc=%s',(doc['id'],)).fetchone()
    return dict(rev=native['rev'] if native else 0,legacy_rev=legacy['rev'] if legacy else 0,base=fingerprint(doc),title=doc['title'],body=doc['body'],blocks=native['blocks'] if native else None,legacy=legacy['blocks'] if legacy and not native else None)
def validate(blocks):
    if not isinstance(blocks,list) or len(blocks)>5000:return False
    for b in blocks:
        if not isinstance(b,dict) or b.get('type') not in TYPES or not isinstance(b.get('data'),dict):return False
        if b['type']=='attachment':
            a=b['data'];data=a.get('url','')
            if not isinstance(data,str) or len(data)>7000000 or data and not re.fullmatch(r'data:[a-zA-Z0-9.+/-]+;base64,[A-Za-z0-9+/=]+',data):return False
            if not isinstance(a.get('name',''),str) or len(a.get('name',''))>255:return False
    return True
def archive(c,doc,actor):
    # Reuse the canonical JSONB in PostgreSQL so binary attachments remain intact.
    c.execute('''INSERT INTO simba_document_history(doc,project,source,rev,title,blocks,content,replaced_by,ts)
        SELECT e.id,coalesce(e.payload->>'project',''),
          CASE WHEN n.doc IS NOT NULL THEN 'native' WHEN l.doc IS NOT NULL THEN 'legacy' ELSE 'plain' END,
          coalesce(n.rev,l.rev,0),e.title,coalesce(n.blocks,l.blocks),coalesce(s.content,e.payload->>'body',''),%s,extract(epoch from now())::bigint
        FROM entities e LEFT JOIN native_doc_blocks n ON n.doc=e.id LEFT JOIN editor_documents l ON l.doc=e.id
        LEFT JOIN document_search s ON s.doc=e.id AND ((s.source='native' AND s.rev=n.rev) OR (n.doc IS NULL AND s.source='legacy' AND s.rev=l.rev))
        WHERE e.kind='docs' AND e.id=%s''',(actor,doc['id']))

def save(c,doc,d,check):
    state=get(c,doc)
    check(type(d.get('rev')) is int and d['rev']==state['rev'] and d.get('base')==state['base'] and d.get('legacy_rev')==state['legacy_rev'],409)
    blocks=d.get('blocks');title=d.get('title');plain=d.get('plain')
    check(validate(blocks) and isinstance(title,str) and 0<len(title.strip())<=300 and isinstance(plain,str) and len(plain)<=2000000)
    row=c.execute('SELECT body FROM workspace WHERE id=1 FOR UPDATE').fetchone();obj=json.loads(row['body']);target=next((x for x in obj['docs'] if x['id']==doc['id']),None);check(target,404)
    check(fingerprint(target)==state['base'],409)
    target['title']=title.strip();target['body']=plain[:50000]
    rev=state['rev']+1
    c.execute('INSERT INTO native_doc_blocks(doc,rev,blocks) VALUES(%s,%s,%s) ON CONFLICT(doc) DO UPDATE SET rev=excluded.rev,blocks=excluded.blocks',(doc['id'],rev,Jsonb(blocks)))
    c.execute('UPDATE workspace SET rev=rev+1,body=%s WHERE id=1',(json.dumps(obj,ensure_ascii=False),))
    return dict(rev=rev,legacy_rev=state['legacy_rev'],base=fingerprint(target))
