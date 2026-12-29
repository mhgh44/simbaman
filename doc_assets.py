"""Lossless content-addressed asset storage for *new* immutable document snapshots.

The access boundary is (document ID, project ID), never a global digest.
No public digest lookup exists. Call hydration only after document/version
authorization. Existing snapshots remain unchanged (NULL asset_ref_count);
references are sidecars keyed to exact JSON paths, not user-supplied sentinels.
No GC or blob deletion. Active/native and import envelopes stay inline.
"""
import base64,binascii,hashlib,json,re
import doc_compat

MAX_ASSET_CHARS=doc_compat.MAX_ASSET
MAX_REFS=10000
MAX_PATH=8192
URL_RE=re.compile(r'(data:[A-Za-z0-9.+/-]+;base64,)([A-Za-z0-9+/=]+)\Z')
PREFIX_RE=re.compile(r'data:[A-Za-z0-9.+/-]+;base64,\Z')
DIGEST_RE=re.compile(r'[a-f0-9]{64}\Z')
KINDS={'version':('simba_doc_versions','simba_doc_version_asset_refs'),
       'history':('simba_document_history','simba_doc_history_asset_refs')}

class AssetError(ValueError):pass

def _require(ok,message='document asset integrity failure'):
    if not ok:raise AssetError(message)

def _ensure_blobs(db):
    db.execute("""CREATE TABLE IF NOT EXISTS simba_doc_asset_blobs(
        doc TEXT NOT NULL, project TEXT NOT NULL, digest TEXT NOT NULL,
        raw_size INTEGER NOT NULL CHECK(raw_size>0 AND raw_size<=5250000),
        data BYTEA NOT NULL, created BIGINT NOT NULL DEFAULT extract(epoch FROM now())::bigint,
        PRIMARY KEY(doc,project,digest),
        CHECK(digest ~ '^[a-f0-9]{64}$'),CHECK(octet_length(data)=raw_size)
    )""")

def ensure(db,kind):
    """Add nullable reference count without copying existing snapshot rows."""
    _require(kind in KINDS)
    table,refs=KINDS[kind]
    _ensure_blobs(db)
    # Hard-coded SQL identifiers only; never interpolate request input.
    db.execute(f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS asset_ref_count INTEGER')
    db.execute(f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS asset_snapshot_sha TEXT')
    db.execute(f'CREATE UNIQUE INDEX IF NOT EXISTS {table}_asset_scope ON {table}(id,doc,project)')
    db.execute(f"""CREATE TABLE IF NOT EXISTS {refs}(
        snapshot BIGINT NOT NULL, doc TEXT NOT NULL, project TEXT NOT NULL,
        path TEXT NOT NULL, digest TEXT NOT NULL, prefix TEXT NOT NULL,
        PRIMARY KEY(snapshot,path),
        FOREIGN KEY(snapshot,doc,project) REFERENCES {table}(id,doc,project) ON DELETE RESTRICT,
        FOREIGN KEY(doc,project,digest) REFERENCES simba_doc_asset_blobs(doc,project,digest) ON DELETE RESTRICT,
        CHECK(octet_length(path)<=8192),CHECK(prefix ~ '^data:[A-Za-z0-9.+/-]+;base64,$'),
        CHECK(octet_length(prefix)<=1024)
    )""")
    db.execute(f'CREATE INDEX IF NOT EXISTS {refs}_scope ON {refs}(doc,project,digest)')

def _pathstr(path):
    return json.dumps(path,ensure_ascii=False,separators=(',',':'),allow_nan=False)

def snapshot_sha(value):
    # JSONB object key order is irrelevant; all original values are canonical
    # source objects already read from PostgreSQL, not incoming raw strings.
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
        separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()

def pack(value):
    """Return compact JSON, ordered refs, unique raw bytes. Input is untouched.

    Invalid/noncanonical legacy data is left inline. Existing size/complexity
    checks are not weakened; over-limit pre-existing source is left untouched
    rather than truncating or preventing safe preservation.
    """
    if not isinstance(value,list):return value,[],{}
    try:doc_compat.bounded_json(value)
    except doc_compat.CompatError:return value,[],{}
    refs=[];blobs={}
    def walk(v,path):
        if isinstance(v,str) and v.startswith('data:') and len(v)<=MAX_ASSET_CHARS and len(refs)<MAX_REFS:
            m=URL_RE.fullmatch(v)
            if m:
                prefix,payload=m.groups()
                path_text=_pathstr(path)
                if len(prefix.encode())<=1024 and len(path_text.encode('utf-8'))<=MAX_PATH:
                    try:
                        raw=base64.b64decode(payload,validate=True)
                        # Canonical representation only: exact original string
                        # must equal reconstruction byte for byte.
                        if raw and base64.b64encode(raw).decode('ascii')==payload:
                            digest=hashlib.sha256(raw).hexdigest()
                            _require(digest not in blobs or blobs[digest]==raw,'asset digest collision')
                            blobs[digest]=raw
                            refs.append(dict(path=path_text,digest=digest,prefix=prefix))
                            return None
                    except (binascii.Error,ValueError) as exc:
                        if isinstance(exc,AssetError):raise
        elif isinstance(v,dict):return {k:walk(x,path+[k]) for k,x in v.items()}
        elif isinstance(v,list):return [walk(x,path+[i]) for i,x in enumerate(v)]
        return v
    result=walk(value,[])
    return result,refs,blobs

def store_refs(db,kind,snapshot,doc,project,refs,blobs):
    """Commit-side companion to pack; must be same transaction as snapshot INSERT."""
    _require(kind in KINDS)
    table,ref_table=KINDS[kind]
    row=db.execute(f'SELECT doc,project,asset_ref_count,asset_snapshot_sha FROM {table} WHERE id=%s',(snapshot,)).fetchone()
    _require(row and row['doc']==doc and row['project']==project and row['asset_ref_count']==len(refs))
    _require(not refs or isinstance(row['asset_snapshot_sha'],str) and DIGEST_RE.fullmatch(row['asset_snapshot_sha']))
    _require(len(refs)<=MAX_REFS and len({r['path'] for r in refs})==len(refs))
    _require(set(blobs)=={r['digest'] for r in refs})
    for digest,raw in blobs.items():
        _require(isinstance(raw,bytes) and 0<len(raw)<=5250000 and DIGEST_RE.fullmatch(digest) and hashlib.sha256(raw).hexdigest()==digest)
        db.execute("""INSERT INTO simba_doc_asset_blobs(doc,project,digest,raw_size,data)
            VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",(doc,project,digest,len(raw),raw))
        ok=db.execute("SELECT data=%s AND raw_size=%s AS same FROM simba_doc_asset_blobs WHERE doc=%s AND project=%s AND digest=%s",(raw,len(raw),doc,project,digest)).fetchone()
        _require(ok and ok['same'],'asset digest collision')
    for r in refs:
        _require(PREFIX_RE.fullmatch(r['prefix']) and len(r['prefix'].encode())<=1024 and len(r['path'].encode())<=MAX_PATH)
        db.execute(f"""INSERT INTO {ref_table}(snapshot,doc,project,path,digest,prefix)
            VALUES(%s,%s,%s,%s,%s,%s)""",(snapshot,doc,project,r['path'],r['digest'],r['prefix']))

def _replace(value,path,replacement):
    _require(isinstance(path,list) and 0<len(path)<=doc_compat.MAX_DEPTH)
    p=value
    for part in path[:-1]:
        if isinstance(p,list):
            _require(type(part) is int and 0<=part<len(p));p=p[part]
        elif isinstance(p,dict):
            _require(type(part) is str and part in p);p=p[part]
        else:raise AssetError('invalid asset path')
    last=path[-1]
    if isinstance(p,list):_require(type(last) is int and 0<=last<len(p) and p[last] is None)
    elif isinstance(p,dict):_require(type(last) is str and last in p and p[last] is None)
    else:raise AssetError('invalid asset path')
    p[last]=replacement

def hydrate(db,kind,row):
    """Restore exact original blocks for an already-authorized snapshot row."""
    _require(kind in KINDS and row is not None)
    _,ref_table=KINDS[kind]
    r=dict(row)
    expected=r.get('asset_ref_count')
    # NULL means untouched old row, 0 an explicitly recorded no-assets snapshot.
    _require(expected is None or type(expected) is int and 0<=expected<=MAX_REFS)
    refs=list(db.execute(f'SELECT path,digest,prefix FROM {ref_table} WHERE snapshot=%s AND doc=%s AND project=%s ORDER BY path',(r['id'],r['doc'],r['project'])))
    _require(len(refs)==(expected or 0),'missing document asset references')
    if not refs:return r
    _require(isinstance(r.get('blocks'),list))
    digests={x['digest'] for x in refs}
    rawrows=list(db.execute("""SELECT digest,data,raw_size FROM simba_doc_asset_blobs
        WHERE doc=%s AND project=%s AND digest=ANY(%s)""",(r['doc'],r['project'],list(digests))))
    contents={}
    for b in rawrows:
        raw=bytes(b['data']);_require(len(raw)==b['raw_size'] and hashlib.sha256(raw).hexdigest()==b['digest'])
        contents[b['digest']]=base64.b64encode(raw).decode('ascii')
    _require(set(contents)==digests,'missing document asset blob')
    # JSON values from psycopg are freshly decoded, but do not mutate caller's
    # row: copy the compact structure without copying immutable scalar strings.
    def clone(v):
        if isinstance(v,list):return [clone(x) for x in v]
        if isinstance(v,dict):return {k:clone(x) for k,x in v.items()}
        return v
    blocks=clone(r['blocks'])
    for ref in refs:
        _require(PREFIX_RE.fullmatch(ref['prefix']))
        try:path=json.loads(ref['path'])
        except (ValueError,TypeError):raise AssetError('invalid asset path') from None
        _replace(blocks,path,ref['prefix']+contents[ref['digest']])
    try:doc_compat.bounded_json(blocks)
    except doc_compat.CompatError:raise AssetError('document asset snapshot exceeds verified limit') from None
    _require(isinstance(r.get('asset_snapshot_sha'),str) and snapshot_sha(blocks)==r['asset_snapshot_sha'],'document asset snapshot digest mismatch')
    r['blocks']=blocks
    return r

def stats(db,doc,project):
    """Authorized per-document/project statistics. No other scopes exposed."""
    b=db.execute("""SELECT count(*) AS blobs,coalesce(sum(raw_size),0) AS unique_raw,
       coalesce(sum(pg_column_size(data)),0) AS stored FROM simba_doc_asset_blobs WHERE doc=%s AND project=%s""",(doc,project)).fetchone()
    refs=0;logical=0;stored_refs=0
    for _,table in KINDS.values():
        x=db.execute(f"""SELECT count(*) AS refs,coalesce(sum(b.raw_size),0) AS logical,
          coalesce(sum(pg_column_size(r.path)+pg_column_size(r.digest)+pg_column_size(r.prefix)),0) AS stored
          FROM {table} r JOIN simba_doc_asset_blobs b ON (b.doc,b.project,b.digest)=(r.doc,r.project,r.digest)
          WHERE r.doc=%s AND r.project=%s""",(doc,project)).fetchone()
        refs+=int(x['refs']);logical+=int(x['logical']);stored_refs+=int(x['stored'])
    return dict(blob_count=int(b['blobs']),reference_count=refs,unique_raw_bytes=int(b['unique_raw']),
        logical_raw_reference_bytes=logical,estimated_raw_saved=max(0,logical-int(b['unique_raw'])),
        stored_blob_bytes=int(b['stored']),stored_reference_metadata_bytes=stored_refs)
