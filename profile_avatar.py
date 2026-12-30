"""Authenticated profile-photo storage; only cropped, re-encoded JPEGs."""
import base64,binascii,io,secrets
from PIL import Image,UnidentifiedImageError

def decode_photo(value):
    if not isinstance(value,str) or not 1<=len(value)<=700000:raise ValueError('image size')
    try:
        raw=base64.b64decode(value,validate=True)
        if len(raw)>512*1024:raise ValueError('image size')
        with Image.open(io.BytesIO(raw),formats=['JPEG']) as im:
            if im.size!=(512,512) or im.format!='JPEG':raise ValueError('image dimensions')
            im.load()
            out=io.BytesIO()
            im.convert('RGB').save(out,format='JPEG',quality=90,optimize=True)
            data=out.getvalue()
            if len(data)>512*1024:raise ValueError('image size')
            return data
    except (OSError,binascii.Error,UnidentifiedImageError,Image.DecompressionBombError) as e:
        raise ValueError('invalid image') from e

def save(db,u,d):
    if d=={'remove':True}:
        if db.execute('DELETE FROM user_avatars WHERE uid=%s',(u['id'],)).rowcount:
            import personal_notice as pn
            pn.account(db,u['id'])
        return {}
    if set(d)!={'jpeg'}:raise ValueError('invalid arguments')
    photo=decode_photo(d['jpeg'])
    version=secrets.token_hex(12)
    changed=db.execute('INSERT INTO user_avatars(uid,photo,version) VALUES(%s,%s,%s) ON CONFLICT(uid) DO UPDATE SET photo=excluded.photo,version=excluded.version WHERE user_avatars.photo IS DISTINCT FROM excluded.photo RETURNING version',(u['id'],photo,version)).fetchone()
    if changed:
        import personal_notice as pn
        pn.account(db,u['id'])
    else:version=db.execute('SELECT version FROM user_avatars WHERE uid=%s',(u['id'],)).fetchone()['version']
    return {'version':version}

def get(db,u,uid):
    own=uid==u['id'];manage=u['role'] in ('owner','admin')
    if not own and u['role']=='guest':return None
    r=db.execute('SELECT a.photo FROM user_avatars a JOIN users x ON x.id=a.uid WHERE a.uid=%s AND (x.active=1 OR %s OR %s)',(uid,own,manage)).fetchone()
    return bytes(r['photo']) if r else None

def add_versions(db,me,people):
    versions={r['uid']:r['version'] for r in db.execute('SELECT uid,version FROM user_avatars WHERE uid=ANY(%s)',([x['id'] for x in people],)).fetchall()}
    for p in people:p['avatar']=versions.get(p['id'],'')
    me['avatar']=versions.get(me['id'],'')
