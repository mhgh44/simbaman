"""Versioned lossless interchange and conservative legacy conversion.

This module never executes or fetches HTML, URLs, files or code. Converted
native blocks refer to the exact original object as immutable archival
provenance; the editable fields are the *current* representation. Unsupported
or fidelity-risk blocks are explicitly preserved as legacyReference.
"""
from copy import deepcopy
from html.parser import HTMLParser
from html import escape as escape_html
import base64,binascii,hashlib,json,re

FORMAT='simba.document'
VERSION=1
MAX_BYTES=50*1024*1024
MAX_BLOCKS=5000
MAX_DEPTH=24
MAX_NODES=1000000
MAX_BODY=2000000
MAX_ASSET=7000000
LEGACY_TYPES={'title','paragraph','list','code','table','image','file','divider','powered'}
NATIVE_TYPES={'paragraph','header','list','code','table','delimiter','checklist','quote','attachment','legacyReference','embeddedSheet'}
REASONS={'unsupported','format','table-shape','table-style','asset-unavailable','asset-invalid','data-invalid'}
SAFE_INLINE={'b','strong','i','em','u','s','strike','mark','code','br','a'}
LANGUAGES={'auto','json','bash','javascript','markup','css','sql','python','text'}
DATA_URL=re.compile(r'data:([A-Za-z0-9.+/-]+);base64,([A-Za-z0-9+/=]+)\Z')
ID=re.compile(r'[A-Za-z0-9_-]{1,60}\Z')

class CompatError(ValueError):pass

def require(ok,message):
    if not ok:raise CompatError(message)

def bounded_json(value):
    """Validate JSON shape without silently dropping unknown metadata."""
    todo=[(value,0)];nodes=0
    while todo:
        obj,depth=todo.pop();nodes+=1
        require(depth<=MAX_DEPTH and nodes<=MAX_NODES,'document JSON too complex')
        if type(obj) is dict:
            require(all(type(k) is str and len(k)<=1000 for k in obj),'invalid JSON key')
            todo.extend((v,depth+1) for v in obj.values())
        elif type(obj) is list:todo.extend((item,depth+1) for item in obj)
        elif type(obj) is str:
            require(len(obj)<=MAX_BYTES,'JSON string too long')
        elif obj is None or type(obj) in (bool,int):
            pass
        elif type(obj) is float:
            require(obj==obj and abs(obj)!=float('inf'),'invalid JSON number')
        else:raise CompatError('non-JSON value')
    try:
        # Count UTF-8 bytes, not just Python text length.
        encoded=json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')
    except (UnicodeError,ValueError,TypeError):
        raise CompatError('invalid JSON encoding')
    require(len(encoded)<=MAX_BYTES,'document exceeds size limit')
    return encoded

def valid_original(raw):
    return type(raw) is dict and type(raw.get('type')) is str and 0<len(raw['type'])<=100

def _legacy_blocks(blocks):
    require(type(blocks) is list and len(blocks)<=MAX_BLOCKS,'invalid block array')
    require(all(valid_original(b) for b in blocks),'invalid legacy block')
    return blocks

def validate_native_block(block):
    """Structural validation including preserved original metadata.

    Rendering must sanitize current data and any original HTML separately.
    No untrusted source object is interpreted as code or an active tool.
    """
    if type(block) is not dict or type(block.get('type')) is not str or block.get('type') not in NATIVE_TYPES or type(block.get('data')) is not dict:return False
    if 'id' in block and (type(block['id']) is not str or not ID.fullmatch(block['id'])):return False
    data=block['data']
    compat=data.get('compat')
    if compat is not None:
        if type(compat) is not dict or set(compat)!={'version','original'} or type(compat.get('version')) is not int or compat['version']!=1 or not valid_original(compat.get('original')):return False
    if block['type']=='legacyReference':
        if type(data.get('version')) is not int or data['version']!=1 or not valid_original(data.get('original')) or type(data.get('reason')) is not str or data.get('reason') not in REASONS:return False
        if data.get('preview') is not None and (type(data['preview']) is not str or len(data['preview'])>50000):return False
        if set(data)-{'version','original','reason','preview','suggestion'}:return False
        suggestion=data.get('suggestion')
        if suggestion is not None:
            if type(suggestion) is not dict or set(suggestion)!={'type','data'} or type(suggestion.get('type')) is not str or suggestion.get('type') not in NATIVE_TYPES-{'legacyReference'} or type(suggestion.get('data')) is not dict or 'compat' in suggestion['data']:return False
        if compat is not None:return False
    if block['type']=='embeddedSheet':
        if set(data)-{'sheet','view','mode','limit','filter'}:return False
        key=re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
        sheet=data.get('sheet');view=data.get('view','');mode=data.get('mode');limit=data.get('limit',20);flt=data.get('filter','')
        if type(sheet) is not str or not key.fullmatch(sheet):return False
        if type(view) is not str or view and not key.fullmatch(view):return False
        if mode not in ('read','edit') or type(limit) is not int or not 1<=limit<=100:return False
        if type(flt) is not str or len(flt)>200:return False
    if block['type']=='attachment':
        url=data.get('url','')
        if type(url) is not str or len(url)>MAX_ASSET or url and not DATA_URL.fullmatch(url):return False
        if type(data.get('name','')) is not str or len(data.get('name',''))>255:return False
    return True

def pack(title,source,blocks,body='',metadata=None):
    """Build portable v1 JSON, retaining the exact original array and text."""
    require(type(title) is str and len(title)<=300,'invalid title')
    require(source in ('native','legacy','plain'),'invalid source')
    require(type(body) is str and len(body)<=MAX_BODY,'invalid body')
    require(type(blocks) is list and len(blocks)<=MAX_BLOCKS,'invalid blocks')
    if source=='legacy':_legacy_blocks(blocks)
    elif source=='native':require(all(validate_native_block(b) for b in blocks),'invalid native block')
    else:require(not blocks,'plain source cannot contain blocks')
    out=dict(format=FORMAT,version=VERSION,title=title,source=source,blocks=blocks,body=body)
    if metadata is not None:
        require(type(metadata) is dict,'invalid envelope metadata');out['metadata']=metadata
    bounded_json(out)
    return deepcopy(out)

def unpack(obj):
    """Accept the canonical format, legacy schemaVersion:1, and old arrays.

    Old external exports do not necessarily contain a title or canonical body;
    the empty strings returned for missing values are not invented content.
    """
    bounded_json(obj)
    if type(obj) is dict and obj.get('format')==FORMAT:
        require(type(obj.get('version')) is int and obj['version']==VERSION,'unsupported document version')
        require({'format','version','title','source','blocks','body'}<=set(obj)<={'format','version','title','source','blocks','body','metadata'},'unknown or missing envelope fields')
        return pack(obj['title'],obj['source'],obj['blocks'],obj['body'],obj.get('metadata'))
    if type(obj) is dict and type(obj.get('schemaVersion')) is int and obj['schemaVersion']==1:
        require(set(obj)<= {'schemaVersion','editorVersion','blocks','title','body'},'unsupported legacy envelope metadata')
        meta={'legacySchemaVersion':1}
        if 'editorVersion' in obj:meta['legacyEditorVersion']=obj['editorVersion']
        return pack(obj.get('title',''),'legacy',obj.get('blocks'),obj.get('body',''),meta)
    if type(obj) is list:
        return pack('','legacy',obj,'')
    raise CompatError('unsupported document format/version')

class HtmlView(HTMLParser):
    """Plain-text preview and basic-inline fidelity classifier."""
    def __init__(self):
        super().__init__(convert_charrefs=True);self.simple=True;self.out=[];self.hidden=0
    def handle_starttag(self,tag,attrs):
        tag=tag.lower()
        if tag in ('script','style','iframe','object','embed','svg','math','template'):
            self.hidden+=1
        if tag not in SAFE_INLINE:self.simple=False
        for key,value in attrs:
            if tag!='a' or key not in ('href','rel','target') or key=='href' and not re.match(r'^(https?://|mailto:)',value or '',re.I):self.simple=False
        if not self.hidden and tag in ('br','div','p','li'):self.out.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style','iframe','object','embed','svg','math','template') and self.hidden:self.hidden-=1
        if tag not in SAFE_INLINE:self.simple=False
    def handle_data(self,data):
        if not self.hidden:self.out.append(data)
    def handle_comment(self,data):self.simple=False

def html_view(value):
    p=HtmlView()
    if type(value) is not str:p.simple=False;return p
    try:p.feed(value);p.close()
    except Exception:p.simple=False
    return p

def html_text(value):
    return ''.join(html_view(value).out)

def preview(raw):
    kind=raw.get('type')
    if kind=='code':
        val=raw.get('code','')
        return val[:50000] if type(val) is str else ''
    if kind=='table':
        rows=raw.get('rows',[])
        if type(rows) is not list:return ''
        out=[];size=0
        for row in rows:
            if type(row) is list:
                line=' | '.join(html_text(v) for v in row if type(v) is str)
                out.append(line);size+=len(line)+1
                if size>=50000:break
        return '\n'.join(out)[:50000]
    if kind in ('image','file'):
        asset=raw.get('asset') if type(raw.get('asset')) is dict else {}
        for v in (asset.get('name'),raw.get('name'),raw.get('alt')):
            if type(v) is str and v:return v[:50000]
        return ''
    val=raw.get('text') if type(raw.get('text')) is str else raw.get('name','')
    return html_text(val)[:50000] if type(val) is str else ''

def block(kind,data):return dict(type=kind,data=data)

def attachment(raw):
    asset=raw.get('asset')
    if type(asset) is not dict:asset={}
    name=next((v for v in (asset.get('name'),raw.get('name'),raw.get('alt')) if type(v) is str and v),'')
    value=next((v for v in (asset.get('data'),raw.get('src'),raw.get('url')) if type(v) is str and v),'')
    if not value or not name:return None,'asset-unavailable'
    # Whitespace is permitted in legacy base64 exports. Preserve the exact old
    # representation in compat; only clean the editable data URL.
    value=re.sub(r'\s','',value)
    if len(value)>MAX_ASSET:return None,'asset-invalid'
    match=DATA_URL.fullmatch(value)
    if not match:return None,'asset-unavailable'
    try:base64.b64decode(match[2],validate=True)
    except (binascii.Error,ValueError):return None,'asset-invalid'
    if raw.get('type')=='image' and match[1].lower() not in ('image/png','image/jpeg','image/gif','image/webp','image/avif','image/bmp'):
        return None,'asset-invalid'
    if len(name)>255:return None,'asset-invalid'
    return block('attachment',dict(name=name,url=value,kind=raw['type'])),None

def native_candidate(raw):
    """Return candidate representation and fidelity-risk reason or None."""
    kind=raw['type']
    if kind in ('title','paragraph'):
        text=raw.get('text')
        if type(text) is not str:return None,'data-invalid'
        candidate=block('header',dict(text=text,level=2)) if kind=='title' else block('paragraph',dict(text=text))
        return candidate, 'format' if raw.get('style') or not html_view(text).simple else None
    if kind=='list':
        text=raw.get('text')
        if type(text) is not str:return None,'data-invalid'
        val=html_text(text);items=[dict(content=escape_html(re.sub(r'^[-•]\s*','',line)),meta={},items=[]) for line in val.splitlines() if line.strip()]
        candidate=block('list',dict(style='unordered',meta={},items=items))
        # A non-break HTML tag can be meaningful per-item formatting.
        rich=bool(re.search(r'<(?!br\b)[^>]+>',text,re.I))
        return candidate,'format' if rich or raw.get('style') else None
    if kind=='code':
        code=raw.get('code');lang=raw.get('language','text')
        if type(code) is not str or type(lang) is not str or lang not in LANGUAGES:return None,'data-invalid'
        return block('code',dict(code=code,language=lang,wordWrap=raw.get('wordWrap') is True,minimized=raw.get('minimized') is True,
            highlighted=raw.get('highlighted') is True,userToggled=raw.get('userToggled') is True)),None
    if kind=='table':
        rows=raw.get('rows')
        if type(rows) is not list or not rows or len(rows)>1000 or any(type(r) is not list or len(r)>100 or any(type(v) is not str for v in r) for r in rows):
            return None,'data-invalid'
        if len(rows)>50 or not rows[0] or len(rows[0])>15 or any(len(r)!=len(rows[0]) for r in rows):
            return None,'table-shape'
        fields=('tableStyle','tableHeader','tableBanded','tableBorderTone','tableBorder','tableDensity','tableFirstColumn','tableTotalRow','tableLayout','tableLatin','tableAdaptTheme')
        options={k:raw[k] for k in fields if k in raw}
        candidate=block('table',dict(withHeadings=raw.get('tableHeader') is not False,content=rows,legacyFormat=options))
        rs=raw.get('rowsStyle')
        formatted=bool(rs and (type(rs) is not list or any(v for r in rs if type(r) is list for v in r)))
        rich=any(not html_view(v).simple for r in rows for v in r)
        complex_style=(raw.get('tableStyle','none')!='none' or raw.get('tableBorder','grid')!='grid' or raw.get('tableBorderTone',2)!=2 or raw.get('tableDensity','normal')!='normal'
            or raw.get('tableFirstColumn') is True or raw.get('tableTotalRow') is True or raw.get('tableLayout','table')!='table' or raw.get('tableLatin') is True or raw.get('tableAdaptTheme') is True)
        return candidate,'table-style' if formatted or rich or complex_style else None
    if kind in ('image','file'):return attachment(raw)
    if kind=='divider':return block('delimiter',{}),None
    return None,'unsupported'

def to_native(legacy_blocks):
    """Conservative editable mapping with exact archival provenance.

    A fallback optionally exposes a candidate for *explicit* conversion; its
    original is never silently replaced or truncated.
    """
    _legacy_blocks(legacy_blocks);bounded_json(legacy_blocks)
    out=[]
    for i,raw in enumerate(legacy_blocks):
        candidate,reason=native_candidate(raw)
        digest=hashlib.sha256(json.dumps(raw,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()[:14]
        bid='legacy-'+str(i)+'-'+digest
        original=deepcopy(raw)
        if reason is None:
            candidate=deepcopy(candidate)
            candidate['data']['compat']=dict(version=1,original=original)
            candidate['id']=bid;out.append(candidate)
        else:
            data=dict(version=1,original=original,reason=reason,preview=preview(raw))
            if candidate is not None:data['suggestion']=deepcopy(candidate)
            out.append(dict(id=bid,type='legacyReference',data=data))
    require(all(validate_native_block(b) for b in out),'invalid converted native block')
    bounded_json(out)
    return out

def original_legacy(native_blocks):
    """Extract archival originals, *not* edited current values."""
    require(type(native_blocks) is list and len(native_blocks)<=MAX_BLOCKS,'invalid blocks')
    out=[]
    for b in native_blocks:
        require(validate_native_block(b),'invalid native block')
        data=b['data']
        original=data.get('original') if b['type']=='legacyReference' else (data.get('compat') or {}).get('original')
        require(valid_original(original),'block lacks original legacy provenance')
        out.append(deepcopy(original))
    bounded_json(out)
    return out


def plain_native(blocks):
    """Safe textual derivation for old JSON imports lacking a canonical body."""
    def listing(items,indent=''):
        if not isinstance(items,list):return ''
        out=''
        for item in items:
            if isinstance(item,dict):
                out+=indent+'- '+html_text(item.get('content',''))+'\n'+listing(item.get('items',[]),indent+'  ')
            elif isinstance(item,str):out+=indent+'- '+html_text(item)+'\n'
        return out.rstrip()
    out=[]
    for b in blocks:
        require(validate_native_block(b),'invalid native block')
        d=b['data'];kind=b['type']
        if kind=='header':
            n=d.get('level',2);n=n if type(n) is int and 1<=n<=6 else 2
            val='#'*n+' '+html_text(d.get('text',''))
        elif kind=='list':val=listing(d.get('items',[]))
        elif kind=='checklist':
            val='\n'.join('- ['+('x' if i.get('checked') else ' ')+'] '+html_text(i.get('text','')) for i in d.get('items',[]) if isinstance(i,dict))
        elif kind=='code':val='\x60\x60\x60\n'+str(d.get('code',''))+'\n\x60\x60\x60'
        elif kind=='quote':
            caption=html_text(d.get('caption',''));val='> '+html_text(d.get('text',''))+('\n— '+caption if caption else '')
        elif kind=='table':val='\n'.join('| '+' | '.join(html_text(v) for v in r)+' |' for r in d.get('content',[]) if isinstance(r,list))
        elif kind=='delimiter':val='---'
        elif kind=='attachment':val='[پیوست: '+d.get('name','')+']'
        elif kind=='legacyReference':val=str(d.get('preview',''))[:50000]
        elif kind=='embeddedSheet':val='[کاربرگ]'
        else:val=html_text(d.get('text',''))
        out.append(val)
    result='\n'.join(out)
    require(len(result)<=MAX_BODY,'derived text exceeds size limit')
    return result
