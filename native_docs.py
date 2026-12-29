"""Native block documents with explicit canonical-body conflict resolution."""
import hashlib,json,re
import doc_compat,doc_assets
from psycopg.types.json import Jsonb
TYPES=doc_compat.NATIVE_TYPES

def ensure(c):
    c.execute('CREATE TABLE IF NOT EXISTS native_doc_blocks(doc TEXT PRIMARY KEY, rev BIGINT NOT NULL, blocks JSONB NOT NULL)')
    # Existing editors and old table layouts remain compatible. The hash is
    # tied to the exact source/revision, not the current workspace version.
    c.execute("""CREATE TABLE IF NOT EXISTS simba_document_bases(
        doc TEXT NOT NULL, source TEXT NOT NULL CHECK(source IN ('native','legacy')),
        rev BIGINT NOT NULL, body_sha TEXT NOT NULL, PRIMARY KEY(doc,source))""")

    # Legacy audit table is part of the existing schema; require it exactly as
    # archive() already does. New snapshot rows can opt into dedup.
    doc_assets.ensure(c,'history')

def body_hash(body):
    return hashlib.sha256(body.encode('utf-8')).hexdigest()

def fingerprint(doc):
    return hashlib.sha256(json.dumps([doc['title'],doc['body']],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def mark_base(c,doc_id,source,rev,body):
    c.execute("""INSERT INTO simba_document_bases(doc,source,rev,body_sha)
        VALUES(%s,%s,%s,%s) ON CONFLICT(doc,source) DO UPDATE
        SET rev=excluded.rev,body_sha=excluded.body_sha""",(doc_id,source,rev,body_hash(body)))

def get(c,doc,include_compat=True,metadata_only=False):
    cols='rev' if metadata_only else 'rev,blocks'
    native=c.execute('SELECT '+cols+' FROM native_doc_blocks WHERE doc=%s',(doc['id'],)).fetchone()
    legacy=c.execute('SELECT '+cols+' FROM editor_documents WHERE doc=%s',(doc['id'],)).fetchone()
    active=native or legacy
    source='native' if native else 'legacy' if legacy else 'plain'
    conflict=False;reason=None
    if active:
        expected=c.execute('SELECT body_sha FROM simba_document_bases WHERE doc=%s AND source=%s AND rev=%s',
            (doc['id'],source,active['rev'])).fetchone()
        indexed=c.execute('SELECT left(content,50000) AS content FROM document_search WHERE doc=%s AND source=%s AND rev=%s',
            (doc['id'],source,active['rev'])).fetchone()
        actual=body_hash(doc['body'])
        # Pre-migration data can only be trusted if its matching search
        # snapshot equals the canonical text. Missing provenance is not proof.
        if expected and expected['body_sha']!=actual:
            conflict=True;reason='changed'
        elif indexed and body_hash(indexed['content'][:50000])!=actual:
            conflict=True;reason='changed'
        elif not expected and not indexed:
            conflict=True;reason='unverified'
    out=dict(rev=native['rev'] if native else 0,legacy_rev=legacy['rev'] if legacy else 0,
        base=fingerprint(doc),body_sha=body_hash(doc['body']),conflict=conflict,conflict_reason=reason,source=source)
    if metadata_only:return out
    out.update(title=doc['title'],body=doc['body'],blocks=native['blocks'] if native else None,
        legacy=legacy['blocks'] if legacy and not native else None)
    if include_compat and source=='legacy':
        try:out['legacy_native']=doc_compat.to_native(legacy['blocks'])
        except doc_compat.CompatError:out.update(legacy_native=None,compat_error=True)
    return out

def validate(blocks):
    if not isinstance(blocks,list) or len(blocks)>5000:return False
    try:
        doc_compat.bounded_json(blocks)
        ids=[b.get('id') for b in blocks if isinstance(b,dict) and b.get('id')]
        return len(ids)==len(set(ids)) and all(doc_compat.validate_native_block(b) for b in blocks)
    except (doc_compat.CompatError,TypeError):return False

def archive(c,doc,actor):
    # The canonical current text and the stale block-editor snapshot must
    # both survive an explicit resolution, regardless of which wins.
    state=get(c,doc,False)
    row=c.execute("""SELECT e.id AS doc,coalesce(e.payload->>'project','') AS project,
          CASE WHEN n.doc IS NOT NULL THEN 'native' WHEN l.doc IS NOT NULL THEN 'legacy' ELSE 'plain' END AS source,
          coalesce(n.rev,l.rev,0) AS rev,e.title,coalesce(n.blocks,l.blocks) AS blocks,
          CASE WHEN n.doc IS NOT NULL OR l.doc IS NOT NULL THEN coalesce(s.content,'')
               ELSE coalesce(e.payload->>'body','') END AS content
        FROM entities e LEFT JOIN native_doc_blocks n ON n.doc=e.id LEFT JOIN editor_documents l ON l.doc=e.id
        LEFT JOIN document_search s ON s.doc=e.id AND ((s.source='native' AND s.rev=n.rev) OR (n.doc IS NULL AND s.source='legacy' AND s.rev=l.rev))
        WHERE e.kind='docs' AND e.id=%s""",(doc['id'],)).fetchone()
    if row:
        packed,refs,blobs=doc_assets.pack(row['blocks'])
        inserted=c.execute("""INSERT INTO simba_document_history(doc,project,source,rev,title,blocks,content,replaced_by,ts,asset_ref_count,asset_snapshot_sha)
          VALUES(%s,%s,%s,%s,%s,%s,%s,%s,extract(epoch from now())::bigint,%s,%s) RETURNING id""",
          (row['doc'],row['project'],row['source'],row['rev'],row['title'],
           Jsonb(packed) if packed is not None else None,row['content'],actor,len(refs),doc_assets.snapshot_sha(row['blocks']) if refs else None)).fetchone()
        doc_assets.store_refs(c,'history',inserted['id'],row['doc'],row['project'],refs,blobs)
    if state['conflict']:
        c.execute("""INSERT INTO simba_document_history(doc,project,source,rev,title,blocks,content,replaced_by,ts,asset_ref_count)
            VALUES(%s,%s,'plain',0,%s,NULL,%s,%s,extract(epoch from now())::bigint,0)""",
            (doc['id'],doc.get('project',''),doc['title'],doc['body'],actor))

def save(c,doc,d,check):
    # Lock canonical workspace first, then compare the exact current editor
    # revisions and canonical fingerprint again. Old tabs cannot resolve an
    # initial conflict implicitly merely by obtaining the new GET fingerprint.
    from arc import store
    target=store.one(c,'docs',doc['id']);check(target,404)
    state=get(c,target,False)
    check(fingerprint(doc)==state['base'],409)
    check(type(d.get('rev')) is int and d['rev']==state['rev'] and d.get('base')==state['base'] and
        type(d.get('legacy_rev')) is int and d['legacy_rev']==state['legacy_rev'],409)
    choice=d.get('resolution')
    if state['conflict']:
        check(choice in ('current','blocks') and d.get('body_sha')==state['body_sha'],409)
    else:
        check(choice is None or state['source']=='legacy' and choice=='blocks' and d.get('body_sha')==state['body_sha'],409)
    blocks=d.get('blocks');title=d.get('title');plain=d.get('plain')
    check(validate(blocks) and isinstance(title,str) and 0<len(title.strip())<=300 and isinstance(plain,str) and len(plain)<=2000000)
    # Resolution is deliberately a separate explicit request, without editing
    # the title or current canonical content as a side effect of migration.
    if choice is not None:
        check(title==target['title'],409)
        if choice=='current':check(plain==target['body'],409)
        if choice=='blocks' and state['source']=='native':
            check(blocks==state['blocks'],409) # preserve exact native block data
        if choice=='blocks' and state['source']=='legacy':
            check(blocks==doc_compat.to_native(state['legacy']),409)
            if not state['conflict']:check(plain==target['body'],409)
    if state['source']=='legacy' and choice is None:
        check(blocks==doc_compat.to_native(state['legacy']),409)
    target['title']=title if choice is not None else title.strip();target['body']=plain[:50000]
    rev=state['rev']+1
    import relation_lifecycle as rel_life
    rel_dirty=rel_life.before_blocks(c,doc['id'],blocks)
    c.execute('INSERT INTO native_doc_blocks(doc,rev,blocks) VALUES(%s,%s,%s) ON CONFLICT(doc) DO UPDATE SET rev=excluded.rev,blocks=excluded.blocks',(doc['id'],rev,Jsonb(blocks)))
    mark_base(c,doc['id'],'native',rev,target['body'])
    store.save_one(c,'docs',target)
    if rel_dirty:rel_life.refresh(c)
    import ntf_engine
    ntf_engine.entity_changed(c,'doc',doc['id'],rev)
    return dict(rev=rev,legacy_rev=state['legacy_rev'],base=fingerprint(target),body_sha=body_hash(target['body']),conflict=False,conflict_reason=None,source='native')
