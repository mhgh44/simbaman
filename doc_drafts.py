"""Private conflict drafts. No canonical write or implicit resolution."""
import json,hashlib,time,uuid
from psycopg.types.json import Jsonb
import native_docs,doc_knowledge,doc_tree,user_enforce as ue
MAX_DRAFT=50*1024*1024
MAX_ACCOUNT=120*1024*1024
MAX_COUNT=20
def ensure(c):
    c.execute("""CREATE TABLE IF NOT EXISTS simba_doc_drafts(
        id text PRIMARY KEY,doc text NOT NULL,project text NOT NULL,uid bigint NOT NULL,
        title text NOT NULL,plain text NOT NULL,blocks jsonb NOT NULL,
        digest text NOT NULL,bytes bigint NOT NULL,reason text NOT NULL,
        original_base text,original_rev bigint,created bigint NOT NULL,
        UNIQUE(doc,project,uid,digest),CHECK(bytes>0 AND bytes<=52428800)
    )""")
    c.execute('CREATE INDEX IF NOT EXISTS simba_doc_drafts_owner ON simba_doc_drafts(uid,doc,project,created DESC)')
def scope(c,u,docid):
    doc=doc_knowledge.scope(c,u,docid,write=True,active=True)
    if not ue.doc_content(c,u,docid,'edit'):raise PermissionError()
    return doc
def validate_payload(d):
    blocks=d.get('blocks');title=d.get('title');plain=d.get('plain')
    if not native_docs.validate(blocks) or not isinstance(title,str) or not 1<=len(title.strip())<=300 or not isinstance(plain,str) or len(plain)>2000000:raise ValueError('invalid draft')
    raw=json.dumps([title,plain,blocks],ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    if len(raw)>MAX_DRAFT:raise ValueError('draft too large')
    return title.strip(),plain,blocks,len(raw),hashlib.sha256(raw).hexdigest()
def embeds(c,u,doc,blocks):
    doc_knowledge.check_embeds(c,u,doc,blocks)
    for b in blocks:
        if b.get('type')=='embeddedSheet' and not ue.sheet(c,u,b['data']['sheet'],'view'):raise PermissionError()
def stash(c,doc,u,d,reason='manual'):
    # No draft can bypass current content/embedded-resource permissions.
    doc=scope(c,u,doc['id'])
    title,plain,blocks,size,digest=validate_payload(d)
    embeds(c,u,doc,blocks)
    uid=u['id'];p=str(doc.get('project') or '')
    c.execute("SELECT pg_advisory_xact_lock(hashtext(%s)::bigint)",('doc-draft:'+str(uid),))
    prior=c.execute('SELECT id FROM simba_doc_drafts WHERE doc=%s AND project=%s AND uid=%s AND digest=%s',(doc['id'],p,uid,digest)).fetchone()
    if prior:return prior['id']
    totals=c.execute('SELECT count(*) n,coalesce(sum(bytes),0) total FROM simba_doc_drafts WHERE uid=%s',(uid,)).fetchone()
    if totals['n']>=MAX_COUNT or totals['total']+size>MAX_ACCOUNT:return None
    iid=uuid.uuid4().hex;rev=d.get('rev');base=d.get('base')
    c.execute("""INSERT INTO simba_doc_drafts(id,doc,project,uid,title,plain,blocks,digest,bytes,reason,original_base,original_rev,created)
      VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",(iid,doc['id'],p,uid,title,plain,Jsonb(blocks),digest,size,str(reason)[:80],base if isinstance(base,str) and len(base)<=128 else None,rev if type(rev) is int and 0<=rev<2**63 else None,int(time.time())))
    return iid
def list_drafts(c,u,docid):
    doc=scope(c,u,docid);return {'rows':list(c.execute('SELECT id,title,reason,created,bytes,original_rev FROM simba_doc_drafts WHERE doc=%s AND project=%s AND uid=%s ORDER BY created DESC,id',(docid,str(doc.get('project') or ''),u['id'])))}
def action(c,u,d):
    op=d.get('op');doc=scope(c,u,d['doc'])
    if op=='stash':
        iid=stash(c,doc,u,d)
        return {'draft_id':iid,'draft_saved':bool(iid)}
    iid=d.get('id')
    if not isinstance(iid,str) or len(iid)!=32:raise PermissionError()
    row=c.execute('SELECT * FROM simba_doc_drafts WHERE id=%s AND doc=%s AND project=%s AND uid=%s',(iid,doc['id'],str(doc.get('project') or ''),u['id'])).fetchone()
    if not row:raise PermissionError()
    if op=='view':
        embeds(c,u,doc,row['blocks'])
        return {k:row[k] for k in ('id','title','plain','blocks','reason','created','original_rev')}
    if op=='discard':
        if d.get('confirm') is not True:raise ValueError('explicit confirmation required')
        c.execute('DELETE FROM simba_doc_drafts WHERE id=%s AND uid=%s',(iid,u['id']))
        return {'discarded':True}
    raise ValueError('invalid draft operation')
