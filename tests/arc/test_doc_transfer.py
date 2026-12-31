"""Run only on restored isolated DB; rollback all fixtures."""
import os,sys,pathlib,psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]))
import doc_transfer as x,doc_tree as dt,doc_collab as collab,doc_knowledge as dk,doc_drafts,doc_assets,native_docs,relation_lifecycle as rel,object_codes
from arc import store
D=os.environ['SIMBA_DB'];assert D.startswith('simba_docxfer')

def expect(fn,status):
    try:fn()
    except dt.DocTreeError as e:assert e.status==status,(e.status,e.message)
    else:raise AssertionError('unexpected success')

def run(c):
    x.ensure(c);x.ensure(c)
    u=c.execute("SELECT id,role FROM users WHERE role='owner'").fetchone();store.actor(c,u['id'])
    member=c.execute("SELECT id,role FROM users WHERE role='member' LIMIT 1").fetchone()
    def project(restricted=False):return str(c.execute('INSERT INTO projects(title,created_by,restricted) VALUES(%s,%s,%s) RETURNING id',('Synthetic '+os.urandom(8).hex(),u['id'],restricted)).fetchone()['id'])
    p,q,r=project(),project(),project(True)
    a=dt.action(c,u,{'op':'document_create','title':'Synthetic move root','project':p})['id']
    b=dt.action(c,u,{'op':'document_create','title':'Synthetic child','project':p,'parent':a})['id']
    f=dt.action(c,u,{'op':'folder_create','title':'Synthetic nested folder','project':p,'parent':b})['id']
    z=dt.action(c,u,{'op':'document_create','title':'Synthetic deep child','project':p,'parent':f})['id']
    dest=dt.action(c,u,{'op':'folder_create','title':'Synthetic destination','project':q})['id']
    rel.refresh(c);ids=[a,b,z]
    data='data:application/pdf;base64,SGVsbG8='
    blocks=[{'id':'syntheticattach','type':'attachment','data':{'name':'synthetic.pdf','url':data,'kind':'file'}},{'id':'synthetictext','type':'paragraph','data':{'text':'synthetic text'}}]
    assert native_docs.validate(blocks)
    doc=store.one(c,'docs',a);base=native_docs.get(c,doc)
    def check(ok,status=400):assert ok,status
    collab.save(c,doc,u,dict(title=doc['title'],plain='synthetic text',blocks=blocks,rev=base['rev'],legacy_rev=base['legacy_rev'],base=base['base']),check)
    doc=store.one(c,'docs',a);state=native_docs.get(c,doc);native_docs.archive(c,doc,u['id'])
    version=collab._capture(c,doc,state,u['id']);draft=doc_drafts.stash(c,doc,u,dict(title=doc['title'],plain='draft text',blocks=blocks))
    thread=dk.comment_action(c,u,dict(doc=a,op='create',text='synthetic comment',anchor={'type':'block','block':'synthetictext'}))['id']
    dk.comment_action(c,u,dict(doc=a,op='resolve',thread=thread))
    c.execute('INSERT INTO simba_doc_imports(doc,project,version_id,digest,envelope,actor,ts) VALUES(%s,%s,%s,%s,%s,%s,1)',(a,p,version,'synthetic',Jsonb({'synthetic':True}),u['id']))
    def code(pid):return c.execute("SELECT code FROM simba_entity_code WHERE kind='docs' AND entity_id=%s AND prefix=simba_code_prefix(%s)",(a,pid)).fetchone()['code']
    original=code(p)
    def rows():
        return {t:[v['v'] for v in c.execute('SELECT to_jsonb(x)-\'project\' v FROM '+t+' x WHERE doc=ANY(%s) ORDER BY (to_jsonb(x)-\'project\')::text',(ids,))] for t in x.SCOPED}
    old=rows();assert old['simba_doc_asset_blobs'] and old['simba_doc_version_asset_refs'] and old['simba_doc_history_asset_refs']
    d={'id':a,'project':q,'parent':dest};preview=lambda **kw:x.action(c,u,dict(d,op='transfer_preview',**kw))
    token=preview();assert token['documents']==3 and token['folders']==1
    expect(lambda:x.action(c,member,dict(d,op='transfer_preview')),403)
    expect(lambda:x.action(c,u,dict(d,op='transfer_commit',token='bad',confirm=True)),409)
    expect(lambda:x.action(c,u,dict(d,op='transfer_commit',token=token['token'],confirm=False)),409)
    expect(lambda:x.action(c,u,dict(d,op='transfer_preview',parent=f)),400)
    dt.action(c,u,{'op':'rename','id':b,'title':'Synthetic changed child'})
    expect(lambda:x.action(c,u,dict(d,op='transfer_commit',token=token['token'],confirm=True)),409)
    # External dependency: must refuse without altering or detaching it.
    import relation_engine
    outside=dt.action(c,u,{'op':'document_create','title':'Synthetic external','project':p})['id']
    edge=relation_engine.action(c,u,{'op':'create','type':'related','source':{'kind':'document','id':a},'target':{'kind':'document','id':outside}})['id']
    expect(lambda:preview(),409)
    assert c.execute('SELECT state FROM rel_edge WHERE id=%s',(edge,)).fetchone()['state']=='active'
    c.execute("UPDATE rel_edge SET state='archived' WHERE id=%s",(edge,))
    # Child-specific deny must prevent the admin moving an invisible descendant.
    admin=c.execute("SELECT id,role FROM users WHERE role='admin' LIMIT 1").fetchone()
    if admin:
        c.execute("INSERT INTO simba_access_rule(kind,entity,action,subject_kind,subject,effect,created_by,created_at) VALUES('doc',%s,'view','user',%s,'deny',%s,1)",(z,str(admin['id']),u['id']))
        expect(lambda:x.action(c,admin,dict(d,op='transfer_preview')),403)
    # Force a fault after canonical scope writes; savepoint rollback must restore every scope and code.
    token=preview();original_refresh=x.lifecycle.refresh
    def fail(_):raise RuntimeError('synthetic fault')
    try:
        with c.transaction():
            x.lifecycle.refresh=fail
            x.action(c,u,dict(d,op='transfer_commit',token=token['token'],confirm=True))
    except RuntimeError as err:assert str(err)=='synthetic fault'
    else:raise AssertionError('fault not propagated')
    finally:x.lifecycle.refresh=original_refresh
    assert rows()==old and store.one(c,'docs',a)['project']==p and code(p)==original
    assert not c.execute("SELECT 1 FROM simba_entity_code WHERE kind='docs' AND entity_id=%s AND prefix=simba_code_prefix(%s)",(a,q)).fetchone()
    token=preview();x.action(c,u,dict(d,op='transfer_commit',token=token['token'],confirm=True))
    assert rows()==old
    tree=dt._load(c);assert tree[a]['parent']==dest and tree[b]['parent']==a and tree[f]['parent']==b and tree[z]['parent']==f
    assert all(tree[i]['project']==q for i in [*ids,f]);assert all(store.one(c,'docs',i)['project']==q for i in ids)
    assert dk.get_comments(c,u,a)['threads'][0]['id']==thread
    assert doc_drafts.action(c,u,{'op':'view','id':draft,'doc':a})['blocks']==blocks
    vr=c.execute('SELECT * FROM simba_doc_versions WHERE id=%s',(version,)).fetchone();assert doc_assets.hydrate(c,'version',vr)['blocks']==blocks
    hr=c.execute('SELECT * FROM simba_document_history WHERE doc=%s AND asset_ref_count>0',(a,)).fetchone();assert doc_assets.hydrate(c,'history',hr)['blocks']==blocks
    assert code(q)!=original and code(p)==original
    pk,ek=object_codes.state_maps(c,[{'id':q}],{'docs':[store.one(c,'docs',a)]});assert ek['docs'][a]==code(q)
    for tgt in (p,r):
        move=dict(id=a,project=tgt,parent=None);pr=x.action(c,u,dict(move,op='transfer_preview'));x.action(c,u,dict(move,op='transfer_commit',confirm=True,token=pr['token']))
        assert rows()==old
        if tgt==p:assert code(p)==original
    expect(lambda:x.action(c,u,dict(id=a,project=q,op='transfer_preview')),409)
    try:dk.scope(c,member,a)
    except PermissionError:pass
    else:raise AssertionError('private access leak')
    print('TRANSFER_ASSETS_HISTORY_COMMENTS_DRAFTS_SUBTREE_CODES_ACL_PASS')
with psycopg.connect(dbname=D,row_factory=dict_row) as c:
    run(c);c.rollback()
