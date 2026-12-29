"""Safe, offline DOC-08 exports: lossless JSON, HTML, Markdown and PDF."""
from __future__ import annotations

import base64
import binascii
import ctypes as C
import ctypes.util
import html
import io
import json
import math
import re
import unicodedata
from html.parser import HTMLParser
from urllib.parse import quote, urlsplit

MAX_REQUEST_BYTES = 50 * 1024 * 1024
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
MAX_BLOCKS = 5000
MAX_IMAGE_PIXELS = 40_000_000
MAX_PDF_PAGES = 400
CONTENT_TYPES = {"json":"application/json; charset=utf-8","html":"text/html; charset=utf-8","md":"text/markdown; charset=utf-8","pdf":"application/pdf"}


class DocumentExportError(ValueError):
    """Invalid or excessive export; never emit a partial document."""


def _str(v):
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    if isinstance(v, (int, float, bool)):
        return str(v)
    return ""


def _bytes_json(obj):
    try:
        data = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (ValueError, TypeError, UnicodeError, RecursionError) as exc:
        raise DocumentExportError("invalid versioned document JSON") from exc
    if len(data) > MAX_REQUEST_BYTES:
        raise DocumentExportError("document JSON exceeds 50 MiB")
    return data


def _validate(doc):
    if not isinstance(doc, dict) or doc.get("format") != "simba.document" or type(doc.get("version")) is not int or doc["version"] != 1:
        raise DocumentExportError("unsupported document format/version")
    if doc.get("source") not in ("legacy", "native", "plain"):
        raise DocumentExportError("invalid document source")
    if not isinstance(doc.get("title"), str) or not isinstance(doc.get("body"), str) or not isinstance(doc.get("blocks"), list):
        raise DocumentExportError("title, body and blocks must be present")
    if len(doc["blocks"]) > MAX_BLOCKS or not all(isinstance(b, dict) for b in doc["blocks"]):
        raise DocumentExportError("invalid block array")
    return _bytes_json(doc)


def normalize_kind(kind):
    k = str(kind).casefold().lstrip(".")
    k = "md" if k == "markdown" else k
    if k not in CONTENT_TYPES:
        raise DocumentExportError("unsupported export format")
    return k


def safe_filename(name, fallback="document", maxlen=120):
    name = unicodedata.normalize("NFC", _str(name))
    name = "".join(ch for ch in name if ch=="\u200c" or unicodedata.category(ch) not in ("Cc", "Cf", "Cs"))
    name = re.sub(r'[\\/:*?"<>|]+', "_", name).strip(" .")
    if not name or name in (".", ".."):
        name = fallback
    if re.fullmatch(r"(?i)(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:[.].*)?", name):
        name = "_" + name
    return name[:maxlen].rstrip(" .") or fallback


def export_name(title, kind):
    return safe_filename(title) + "." + normalize_kind(kind)


def content_disposition(title, kind):
    """RFC 6266/5987: fixed ASCII fallback + percent-encoded Persian name."""
    k = normalize_kind(kind)
    return 'attachment; filename="document.%s"; filename*=UTF-8\'\'%s' % (k, quote(export_name(title, k), safe=""))


def _h(v):
    return html.escape(_str(v), quote=True)


def _md_text(v):
    s = _str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\\x60*_\[\]#~|!{}])", r"\\\1", s)


def _safe_link(v):
    s = _str(v).strip()
    if not s or len(s) > 4000 or any(ord(ch) < 33 for ch in s):
        return ""
    if re.fullmatch(r"/#(?:member|task|document|workbook)=[A-Za-z0-9_-]+(?:&row=[A-Za-z0-9_-]+)?(?:&block=[A-Za-z0-9_-]+)?",s):return s
    try:
        u = urlsplit(s)
        if u.scheme.casefold() in ("http", "https") and u.hostname and not u.username and not u.password:
            return s
        if u.scheme.casefold() == "mailto" and u.path and not u.netloc:
            return s
    except ValueError:
        pass
    return ""


class Inline(HTMLParser):
    """Copy only inert inline formatting and safe, click-only links."""
    tags = {"b", "strong", "i", "em", "u", "s", "strike", "mark", "code", "br", "a", "sub", "sup", "span"}
    omit = {"script", "style", "iframe", "object", "embed", "svg", "math", "template"}
    marks = {"b":"**", "strong":"**", "i":"*", "em":"*", "s":"~~", "strike":"~~", "code":chr(96)}
    htmlmarks = {"u", "mark", "sub", "sup"}
    inline_classes={f"simba-inline-{k}-{v}" for k,values in {
      "font":["default","vazir","amiri","arial","mono"],"size":["default","base","sm","lg","xl"],
      "color":["default","red","green","blue","purple","orange","muted"],"bg":["default","yellow","green","blue","rose"]}.items() for v in values}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h = []
        self.m = []
        self.t = []
        self.stack = []
        self.drop = []

    def br(self):
        if self.drop:
            return
        self.h.append("<br>")
        self.m.append("  \n")
        self.t.append("\n")

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if self.drop:
            if tag in self.omit:
                self.drop.append(tag)
            return
        if tag in self.omit:
            self.drop.append(tag)
            return
        if tag == "br":
            self.br()
            return
        if tag in ("div", "p", "li") and self.t:
            self.br()
        if tag not in self.tags or len(self.stack) >= 64:
            return
        href = _safe_link(dict(attrs).get("href")) if tag == "a" else ""
        if tag == "a":
            self.h.append('<a href="%s" rel="noopener noreferrer" target="_blank">' % _h(href) if href else "<span>")
            self.m.append("[" if href else "")
        elif tag=="span":
            classes=" ".join(x for x in dict(attrs).get("class","").split() if x in self.inline_classes)
            self.h.append('<span class="%s">'%_h(classes) if classes else '<span>')
        else:
            self.h.append("<%s>" % tag)
            self.m.append(self.marks.get(tag, "<%s>" % tag if tag in self.htmlmarks else ""))
        self.stack.append((tag,href))

    def _end(self, tag, href):
        if tag == "a":
            self.h.append("</a>" if href else "</span>")
            self.m.append("](<%s>)" % quote(href, safe=":/?&=+%@#;.,-_~") if href else "")
            if href:
                self.t.append(" (%s)" % href)
        else:
            self.h.append("</%s>" % tag)
            self.m.append(self.marks.get(tag, "</%s>" % tag if tag in self.htmlmarks else ""))

    def handle_endtag(self, tag):
        if self.drop:
            if tag == self.drop[-1]:
                self.drop.pop()
            return
        if tag == "br":
            return
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                while len(self.stack) > i:
                    self._end(*self.stack.pop())
                return

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag!="br":
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.drop:
            return
        self.h.append(html.escape(data))
        self.m.append(_md_text(data))
        self.t.append(data)

    def result(self):
        while self.stack:
            self._end(*self.stack.pop())
        return {"html":"".join(self.h),"md":"".join(self.m),"text":"".join(self.t)}


def _inline(v):
    p = Inline()
    try:
        p.feed(_str(v))
        p.close()
        return p.result()
    except (ValueError, RecursionError):
        return _literal(v)


def _literal(v):
    s = _str(v)
    return {"html": html.escape(s).replace("\n","<br>"), "md": _md_text(s), "text": s}


def _media_url(v):
    s = _str(v)
    if not s or len(s) > MAX_REQUEST_BYTES:
        return None
    m = re.fullmatch(r"data:([a-zA-Z0-9][a-zA-Z0-9.+/-]{0,100});base64,([A-Za-z0-9+/]*={0,2})", s, re.I)
    if m is None:
        return None
    try:
        raw = base64.b64decode(m.group(2),validate=True)
    except (ValueError,binascii.Error):
        return None
    return m.group(1).lower(), m.group(2), raw


def _raster(media):
    if not media or media[0] not in ("image/png","image/jpeg","image/gif","image/webp"):
        return False
    try:
        from PIL import Image
        with Image.open(io.BytesIO(media[2])) as im:
            expected={"image/png":"PNG","image/jpeg":"JPEG","image/gif":"GIF","image/webp":"WEBP"}[media[0]]
            if not (im.format==expected and im.width>0 and im.height>0 and im.width*im.height<=MAX_IMAGE_PIXELS):
                return False
            im.verify()
            return True
    except Exception:
        return False


def _block_media(d, legacy=False):
    a=d.get("asset") if isinstance(d.get("asset"),dict) else {}
    f=d.get("file") if isinstance(d.get("file"),dict) else {}
    name=_str(a.get("name") or f.get("name") or d.get("name") or d.get("title") or d.get("alt") or "پیوست")
    url=_str(a.get("data") or f.get("url") or d.get("url") or d.get("src"))
    caption=_inline(d.get("caption") or d.get("alt") or d.get("description") or d.get("text") or "")
    media=_media_url(url)
    return {"type":"media","name":name,"caption":caption,
            "mime":media[0] if media else _str(a.get("type") or f.get("type") or d.get("mime") or ""),
            "media":media,"image":_raster(media),"had_url":bool(url)}


def _list_items(items,depth=0):
    if not isinstance(items,list):
        return []
    if depth>16:
        raise DocumentExportError("nested list exceeds export depth")
    out=[]
    for x in items:
        if isinstance(x,str):
            out.append({"content":_inline(x),"children":[],"checked":False})
        elif isinstance(x,dict):
            meta=x.get("meta") if isinstance(x.get("meta"),dict) else {}
            out.append({"content":_inline(x.get("content",x.get("text",""))),
                        "children":_list_items(x.get("items"),depth+1),
                        "checked":bool(x.get("checked",meta.get("checked",False)))})
        else:
            out.append({"content":_literal(_str(x)), "children":[], "checked":False})
    return out


def _present(b,source,depth=0):
    if depth>2:
        return {"type":"unsupported","kind":"legacyReference","description":"مرجع آرشیوی در JSON محفوظ است."}
    typ=_str(b.get("type"))
    legacy=source=="legacy"
    d=b if legacy else b.get("data") if isinstance(b.get("data"),dict) else {}
    if typ=="legacyReference":
        original=d.get("original")
        if isinstance(original,dict):
            converted=_present(original,"legacy",depth+1)
            converted["archive_notice"]="نسخهٔ آرشیوی؛ دادهٔ اصلی در JSON محفوظ است."
            return converted
        return {"type":"unsupported","kind":typ,"description":_str(d.get("preview"))}
    if typ in ("title","header","heading"):
        level=d.get("level",2)
        return {"type":"heading","content":_inline(d.get("text")),"level":level if type(level) is int and 1<=level<=6 else 2}
    if typ in ("paragraph","text","powered"):
        if typ=="powered":
            return {"type":"paragraph","content":_literal(d.get("name") or d.get("text") or "")}
        return {"type":"paragraph","content":_inline(d.get("text"))}
    if typ in ("quote","callout"):
        return {"type":"quote","content":_inline(d.get("text") or d.get("content")),"caption":_inline(d.get("caption"))}
    if typ=="code":
        return {"type":"code","code":_str(d.get("code") or d.get("text")),"language":_str(d.get("language") or d.get("lang"))}
    if typ in ("delimiter","divider"):
        return {"type":"delimiter"}
    if typ=="table":
        rows=d.get("rows" if legacy else "content")
        rows=rows if isinstance(rows,list) else []
        cells=[]
        for row in rows:
            if not isinstance(row,list):
                raise DocumentExportError("invalid exported table row")
            cells.append([_inline(cell) for cell in row])
        if max(map(len,cells),default=0)>200:
            raise DocumentExportError("exported table has more than 200 columns")
        return {"type":"table","rows":cells,"headings":bool(d.get("tableHeader",True) if legacy else d.get("withHeadings"))}
    if typ in ("list","checklist"):
        style="checklist" if typ=="checklist" else d.get("style","unordered")
        if style not in ("ordered","unordered","checklist"):
            style="unordered"
        items=d.get("items")
        if legacy and not isinstance(items,list):
            items=[{"content":html.escape(re.sub(r"^[-•]\s*","",x))} for x in _inline(d.get("text"))["text"].splitlines()]
        return {"type":"list","style":style,"items":_list_items(items)}
    if typ in ("attachment","image","file"):
        return _block_media(d,legacy)
    description=_str(d.get("text") or d.get("caption") or d.get("name") or d.get("preview") or b.get("text"))
    return {"type":"unsupported","kind":typ or "unknown","description":_inline(description)["text"]}


def _blocks(doc,source=None):
    if source not in (None,"current","blocks"):
        raise DocumentExportError("invalid readable export source")
    conflict=doc.get("conflict") is True
    use_current=source=="current" or (source is None and conflict) or doc["source"]=="plain"
    if use_current:
        result=[{"type":"paragraph","content":_literal(doc["body"])}]
    else:
        result=[_present(b,doc["source"]) for b in doc["blocks"]]
    if conflict:
        text="هشدار: متن فعلی و نسخهٔ بلوکی یکسان نیستند. این خروجی متن فعلی را نشان می‌دهد." if use_current else "هشدار: متن فعلی و نسخهٔ بلوکی یکسان نیستند. این خروجی نسخهٔ بلوکی انتخاب‌شده را نشان می‌دهد."
        result.insert(0,{"type":"notice","description":text})
    return result


def _media_note(b):
    info="پیوست: "+b["name"]
    if b["mime"]:
        info+=" ("+b["mime"]+")"
    if b["media"]:
        info+=" · "+str(len(b["media"][2]))+" بایت"
    elif b["had_url"]:
        info+=" · نشانی خارجی یا محتوای نامعتبر بارگیری نشد"
    else:
        info+=" · دادهٔ فایل در دسترس نیست"
    return info



def _html_list(items, style):
    tag="ol" if style=="ordered" else "ul"
    parts=['<%s class="%s">' % (tag,"checklist" if style=="checklist" else "list")]
    for item in items:
        marker=('<span class="check" aria-label="%s">%s</span> ' % ("انجام‌شده" if item["checked"] else "انجام‌نشده","☑" if item["checked"] else "☐")) if style=="checklist" else ""
        parts.append("<li>"+marker+item["content"]["html"])
        if item["children"]:
            parts.append(_html_list(item["children"],style))
        parts.append("</li>")
    parts.append("</%s>"%tag)
    return "".join(parts)


def _html_block(b):
    kind=b["type"]
    if kind=="heading":
        level=b["level"]
        out="<h%d>%s</h%d>" % (level,b["content"]["html"],level)
    elif kind=="paragraph":
        out="<p>"+b["content"]["html"]+"</p>"
    elif kind=="quote":
        out="<blockquote>"+b["content"]["html"]
        if b["caption"]["html"]:
            out+="<footer>"+b["caption"]["html"]+"</footer>"
        out+="</blockquote>"
    elif kind=="code":
        out='<pre dir="ltr"><code>'+_h(b["code"])+"</code></pre>"
        if b["language"]:
            out='<div class="code-language" dir="auto">'+_h(b["language"])+"</div>"+out
    elif kind=="delimiter":
        out="<hr>"
    elif kind=="list":
        out=_html_list(b["items"],b["style"])
    elif kind=="table":
        out="<div class=\"table-scroll\"><table>"
        rows=b["rows"]
        if rows and b["headings"]:
            out+="<thead><tr>"+"".join("<th scope=\"col\">"+c["html"]+"</th>" for c in rows[0])+"</tr></thead>"
            rows=rows[1:]
        out+="<tbody>"+"".join("<tr>"+"".join("<td>"+c["html"]+"</td>" for c in row)+"</tr>" for row in rows)+"</tbody></table></div>"
    elif kind=="media":
        out='<figure class="attachment">'
        if b["image"]:
            mime,encoded,raw=b["media"]
            out+='<img src="data:%s;base64,%s" alt="%s" loading="lazy">'%(mime,encoded,_h(b["name"]))
        out+='<figcaption>'+_h(_media_note(b))
        if b["caption"]["html"]:
            out+="<br>"+b["caption"]["html"]
        out+="</figcaption>"
        if b["media"] and not b["image"]:
            # Force embedded file downloads to octet-stream, even HTML/SVG.
            # Images are already embedded byte-exact above (avoid doubling size).
            out+='<a class="download" href="data:application/octet-stream;base64,%s" download="%s">دریافت فایل</a>'%(b["media"][1],_h(safe_filename(b["name"],"attachment",255)))
        out+="</figure>"
    elif kind=="notice":
        out='<aside class="unsupported">'+_h(b["description"])+"</aside>"
    else:
        out='<aside class="unsupported">بلوک «'+_h(b["kind"])+'» در این قالب قابل نمایش کامل نیست؛ دادهٔ اصلی در JSON محفوظ است.'
        if b["description"]:
            out+="<p>"+_h(b["description"])+"</p>"
        out+="</aside>"
    if b.get("archive_notice"):
        out='<div class="archival">'+_h(b["archive_notice"])+"</div>"+out
    return out


HTML_CSS="""
:root{color-scheme:light}*{box-sizing:border-box}
html{lang:fa}body{direction:rtl;text-align:start;font-family:Tahoma,"DejaVu Sans",Arial,sans-serif;color:#14282a;background:#fff;margin:0;padding:40px 24px;line-height:1.75}
main{max-width:900px;margin:0 auto}h1,h2,h3,h4,h5,h6{line-height:1.35;overflow-wrap:anywhere;page-break-after:avoid}
.document-title{font-size:30px;border-bottom:2px solid #397f84;padding-bottom:15px;margin-top:0;margin-bottom:28px}
p{white-space:pre-wrap;overflow-wrap:anywhere;margin:0 0 14px}a{color:#24666c;overflow-wrap:anywhere}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f6f6;border:1px solid #d6e0e0;border-radius:6px;padding:12px;line-height:1.5;text-align:start;margin:0 0 14px}
code{font-family:"DejaVu Sans Mono",monospace;white-space:pre-wrap}.code-language{font-size:12px;color:#597071}
blockquote{border-inline-start:3px solid #629a9e;margin:12px 0;padding:8px 14px;background:#f4f8f8}blockquote footer{color:#53696b}
ul,ol{padding-inline-start:28px;margin-block:8px 14px}.checklist{list-style:none;padding-inline-start:12px}.check{color:#397f84}
.table-scroll{max-width:100%;overflow:auto;margin:14px 0}table{border-collapse:collapse;width:100%;table-layout:auto;font-size:14px}th,td{border:1px solid #d0dddd;padding:7px;vertical-align:top;overflow-wrap:anywhere}th{background:#e8f1f1;font-weight:700}thead{display:table-header-group}
figure{margin:16px 0;padding:12px;border:1px solid #d0dddd;border-radius:6px}figure img{display:block;max-width:100%;max-height:700px;height:auto;margin:0 auto 10px}figcaption{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;color:#455f62}.download{font-size:13px;display:inline-block;margin-top:7px}
hr{border:none;border-top:1px solid #c8d6d6;margin-block:20px}.unsupported,.archival{border-inline-start:3px solid #a87b44;background:#fff8ee;padding:8px 12px;color:#704d2a;overflow-wrap:anywhere;margin-bottom:8px;font-size:13px}
.simba-inline-font-default{font-family:system-ui,sans-serif}.simba-inline-font-vazir{font-family:Vazirmatn,Vazir,system-ui,sans-serif}.simba-inline-font-amiri{font-family:Amiri,serif}.simba-inline-font-arial{font-family:Arial,sans-serif}.simba-inline-font-mono{font-family:Consolas,monospace}.simba-inline-size-default,.simba-inline-size-base{font-size:1rem}.simba-inline-size-sm{font-size:.82rem}.simba-inline-size-lg{font-size:1.28rem}.simba-inline-size-xl{font-size:1.62rem}.simba-inline-color-default{color:#152421}.simba-inline-color-red{color:#b42318}.simba-inline-color-green{color:#087448}.simba-inline-color-blue{color:#2457a5}.simba-inline-color-purple{color:#743ea0}.simba-inline-color-orange{color:#a34808}.simba-inline-color-muted{color:#65736e}.simba-inline-bg-default{background-color:transparent}.simba-inline-bg-yellow{background-color:#fff0aa}.simba-inline-bg-green{background-color:#d6f4dd}.simba-inline-bg-blue{background-color:#d5e8ff}.simba-inline-bg-rose{background-color:#ffdce6}
@media print{body{padding:0}main{max-width:none}.table-scroll{overflow:visible}figure img{max-height:175mm}.download{display:none}pre,td{overflow-wrap:anywhere}thead{display:table-header-group}@page{size:A4;margin:16mm 15mm}}
"""


def _export_html(doc,blocks):
    parts=['<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \x27none\x27; script-src \x27none\x27; connect-src \x27none\x27; img-src data:; style-src \x27unsafe-inline\x27; font-src \x27none\x27; object-src \x27none\x27; frame-src \x27none\x27; base-uri \x27none\x27; form-action \x27none\x27"><title>',
           _h(doc["title"]),"</title><style>",HTML_CSS,'</style></head><body><main><h1 class="document-title">',_h(doc["title"]),"</h1>"]
    parts += [_html_block(b) for b in blocks]
    parts.append("</main></body></html>")
    return "".join(parts).encode("utf-8")


def _md_list(items,style,depth=0):
    out=[]
    for i,item in enumerate(items,1):
        marker=("%d. "%i if style=="ordered" else "- [x] " if style=="checklist" and item["checked"] else "- [ ] " if style=="checklist" else "- ")
        content=item["content"]["md"].replace("\n","\n"+"  "*depth+"  ")
        out.append("  "*depth+marker+content)
        if item["children"]:
            out.append(_md_list(item["children"],style,depth+1))
    return "\n".join(out)


def _md_cell(c):
    return c["md"].replace("\r","").replace("\n","<br>")


def _md_block(b):
    k=b["type"]
    if k=="heading":
        s="#"*b["level"]+" "+b["content"]["md"]
    elif k=="paragraph":
        s=b["content"]["md"]
    elif k=="quote":
        s="\n".join("> "+line for line in b["content"]["md"].splitlines())
        if b["caption"]["md"]:
            s+="\n> — "+b["caption"]["md"]
    elif k=="code":
        marker=chr(96)
        longest=max((len(x) for x in re.findall(marker+"+",b["code"])),default=0)
        fence=marker*max(3,longest+1)
        lang=b["language"] if re.fullmatch(r"[a-zA-Z0-9_+-]{1,30}",b["language"]) else ""
        s=fence+lang+"\n"+b["code"]+"\n"+fence
    elif k=="delimiter":
        s="---"
    elif k=="list":
        s=_md_list(b["items"],b["style"])
    elif k=="table":
        rows=b["rows"]
        width=max(map(len,rows),default=0)
        if not width:
            s="(جدول خالی)"
        else:
            def row(r):
                return "| "+" | ".join([_md_cell(c) for c in r]+[""]*(width-len(r)))+" |"
            head=row(rows[0]) if b["headings"] else row([])
            values=rows[1:] if b["headings"] else rows
            s="\n".join([head,"| "+" | ".join(["---"]*width)+" |",*(row(r) for r in values)])
    elif k=="media":
        s=_md_text(_media_note(b))
        if b["image"]:
            mime,encoded,_=b["media"]
            s+="\n\n![%s](data:%s;base64,%s)"%(_md_text(b["name"]),mime,encoded)
        elif b["media"]:
            s+="\n\n(دادهٔ فایل در خروجی JSON محفوظ است.)"
        if b["caption"]["md"]:
            s+="\n\n"+b["caption"]["md"]
    elif k=="notice":
        s="> "+_md_text(b["description"])
    else:
        s="> بلوک «"+_md_text(b["kind"])+"» در این قالب قابل نمایش کامل نیست؛ دادهٔ اصلی در JSON محفوظ است."
        if b["description"]:
            s+="\n\n"+_md_text(b["description"])
    if b.get("archive_notice"):
        s="> "+_md_text(b["archive_notice"])+"\n\n"+s
    return s


def _export_md(doc,blocks):
    parts=["# "+_md_text(doc["title"]),*(_md_block(b) for b in blocks)]
    return ("\n\n".join(parts)+"\n").encode("utf-8")



# PDF via the existing system Cairo/Pango/HarfBuzz libraries. The exporter
# does not start a browser, access the network, load an external font URL,
# or execute document HTML. Pango performs real Unicode shaping and bidi.
PANGO_SCALE=1024
_WRITE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(C.c_ubyte),C.c_uint)
_READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(C.c_ubyte),C.c_uint)


class _Rect(C.Structure):
    _fields_=[("x",C.c_int),("y",C.c_int),("width",C.c_int),("height",C.c_int)]


class _PDFLibraries:
    def __init__(self):
        try:
            self.cairo=C.CDLL(ctypes.util.find_library("cairo"))
            self.pango=C.CDLL(ctypes.util.find_library("pango-1.0"))
            self.pc=C.CDLL(ctypes.util.find_library("pangocairo-1.0"))
            self.obj=C.CDLL(ctypes.util.find_library("gobject-2.0"))
        except (OSError,TypeError) as exc:
            raise DocumentExportError("local PDF renderer unavailable") from exc
        V=C.c_void_p; I=C.c_int; D=C.c_double; S=C.c_char_p
        R=C.POINTER(_Rect)
        def bind(lib,name,result,*args):
            f=getattr(lib,name)
            f.restype=result;f.argtypes=list(args)
            setattr(self,name,f)
        for name,result,args in [
            ("cairo_pdf_surface_create_for_stream",V,(_WRITE,V,D,D)),
            ("cairo_create",V,(V,)),("cairo_destroy",None,(V,)),
            ("cairo_surface_finish",None,(V,)),("cairo_surface_destroy",None,(V,)),
            ("cairo_surface_status",I,(V,)),("cairo_status",I,(V,)),
            ("cairo_show_page",None,(V,)),("cairo_save",None,(V,)),("cairo_restore",None,(V,)),
            ("cairo_set_source_rgb",None,(V,D,D,D)),("cairo_set_line_width",None,(V,D)),
            ("cairo_move_to",None,(V,D,D)),("cairo_line_to",None,(V,D,D)),
            ("cairo_rectangle",None,(V,D,D,D,D)),("cairo_stroke",None,(V,)),
            ("cairo_fill",None,(V,)),("cairo_fill_preserve",None,(V,)),
            ("cairo_translate",None,(V,D,D)),("cairo_scale",None,(V,D,D)),
            ("cairo_set_source_surface",None,(V,V,D,D)),("cairo_paint",None,(V,)),
            ("cairo_image_surface_create_from_png_stream",V,(_READ,V)),
        ]:
            bind(self.cairo,name,result,*args)
        for name,result,args in [
            ("pango_font_description_from_string",V,(S,)),
            ("pango_font_description_set_absolute_size",None,(V,D)),
            ("pango_font_description_free",None,(V,)),
            ("pango_layout_set_font_description",None,(V,V)),
            ("pango_layout_set_text",None,(V,S,I)),
            ("pango_layout_set_width",None,(V,I)),
            ("pango_layout_set_wrap",None,(V,I)),
            ("pango_layout_set_alignment",None,(V,I)),
            ("pango_layout_set_auto_dir",None,(V,I)),
            ("pango_layout_set_spacing",None,(V,I)),
            ("pango_layout_get_context",V,(V,)),
            ("pango_context_set_base_dir",None,(V,I)),
            ("pango_layout_get_iter",V,(V,)),
            ("pango_layout_iter_get_line_readonly",V,(V,)),
            ("pango_layout_iter_get_line_extents",None,(V,R,R)),
            ("pango_layout_iter_get_baseline",I,(V,)),
            ("pango_layout_iter_next_line",I,(V,)),
            ("pango_layout_iter_free",None,(V,)),
        ]:
            bind(self.pango,name,result,*args)
        bind(self.pc,"pango_cairo_create_layout",V,V)
        bind(self.pc,"pango_cairo_show_layout_line",None,V,V)
        bind(self.obj,"g_object_unref",None,V)


class _Layout:
    def __init__(self,pdf,text,width,size,bold=False,rtl=True,mono=False):
        self.pdf=pdf; L=pdf.L
        self.ptr=L.pango_cairo_create_layout(pdf.cr)
        if not self.ptr:
            raise DocumentExportError("PDF text layout failed")
        self.lines=[]
        try:
            family="DejaVu Sans Mono" if mono else "DejaVu Sans"
            desc=L.pango_font_description_from_string((family+(" Bold" if bold else "")).encode())
            L.pango_font_description_set_absolute_size(desc,size*PANGO_SCALE)
            L.pango_layout_set_font_description(self.ptr,desc)
            L.pango_font_description_free(desc)
            L.pango_context_set_base_dir(L.pango_layout_get_context(self.ptr),1 if rtl else 0)
            L.pango_layout_set_auto_dir(self.ptr,0)
            L.pango_layout_set_alignment(self.ptr,2 if rtl else 0)
            L.pango_layout_set_width(self.ptr,max(1,int(width*PANGO_SCALE)))
            L.pango_layout_set_wrap(self.ptr,2) # word-char
            L.pango_layout_set_spacing(self.ptr,int(2*PANGO_SCALE))
            raw=text.replace("\x00","\ufffd").encode("utf-8",errors="replace")
            L.pango_layout_set_text(self.ptr,raw,len(raw))
            iterator=L.pango_layout_get_iter(self.ptr)
            try:
                while True:
                    line=L.pango_layout_iter_get_line_readonly(iterator)
                    logical=_Rect()
                    L.pango_layout_iter_get_line_extents(iterator,None,C.byref(logical))
                    base=L.pango_layout_iter_get_baseline(iterator)
                    ascent=(base-logical.y)/PANGO_SCALE
                    height=max(size+2,logical.height/PANGO_SCALE+2)
                    self.lines.append((line,logical.x/PANGO_SCALE,ascent,height))
                    if not L.pango_layout_iter_next_line(iterator):
                        break
            finally:
                L.pango_layout_iter_free(iterator)
        except Exception:
            self.close()
            raise

    def close(self):
        if self.ptr:
            self.pdf.L.g_object_unref(self.ptr)
            self.ptr=None

    def line(self,i,x,y):
        ptr,offset,ascent,height=self.lines[i]
        L=self.pdf.L
        L.cairo_move_to(self.pdf.cr,x+offset,y+ascent)
        L.pango_cairo_show_layout_line(self.pdf.cr,ptr)


class _PDF:
    WIDTH=595.28
    HEIGHT=841.89
    LEFT=44
    RIGHT=44
    TOP=42
    BOTTOM=56
    INK=(0.10,0.17,0.18)
    SUBTLE=(0.30,0.40,0.42)
    ACCENT=(0.20,0.45,0.47)
    RULE=(0.76,0.83,0.83)
    def __init__(self):
        self.L=_PDFLibraries()
        self.parts=[]
        self.byte_count=0
        self.overflow=False
        @_WRITE
        def write(_,data,n):
            try:
                if self.byte_count+n>MAX_OUTPUT_BYTES:
                    self.overflow=True
                    return 11 # CAIRO_STATUS_WRITE_ERROR
                self.parts.append(C.string_at(data,n))
                self.byte_count+=n
                return 0
            except Exception:
                self.overflow=True
                return 11
        self.writer=write
        self.surface=self.L.cairo_pdf_surface_create_for_stream(write,None,self.WIDTH,self.HEIGHT)
        if not self.surface:
            raise DocumentExportError("PDF surface failed")
        self.cr=self.L.cairo_create(self.surface)
        self.page=1;self.y=self.TOP
        self.closed=False

    @property
    def width(self):
        return self.WIDTH-self.LEFT-self.RIGHT

    @property
    def end(self):
        return self.HEIGHT-self.BOTTOM

    def color(self,c):
        self.L.cairo_set_source_rgb(self.cr,*c)

    def rect(self,x,y,w,h,fill=None,stroke=None):
        L=self.L;L.cairo_rectangle(self.cr,x,y,w,h)
        if fill:
            self.color(fill)
            if stroke:L.cairo_fill_preserve(self.cr)
            else:L.cairo_fill(self.cr)
        if stroke:
            self.color(stroke);L.cairo_set_line_width(self.cr,0.55);L.cairo_stroke(self.cr)

    def footer(self):
        self.color(self.RULE);L=self.L
        L.cairo_set_line_width(self.cr,0.55)
        L.cairo_move_to(self.cr,self.LEFT,self.HEIGHT-43)
        L.cairo_line_to(self.cr,self.WIDTH-self.RIGHT,self.HEIGHT-43);L.cairo_stroke(self.cr)
        l=_Layout(self,"صفحه "+str(self.page),self.width,9,rtl=True)
        try:
            self.color(self.SUBTLE);l.line(0,self.LEFT,self.HEIGHT-35)
        finally:l.close()

    def next_page(self):
        if self.page>=MAX_PDF_PAGES:
            raise DocumentExportError("PDF pagination exceeds %d pages; export JSON or smaller document"%MAX_PDF_PAGES)
        self.footer()
        self.L.cairo_show_page(self.cr)
        self.page+=1;self.y=self.TOP

    def ensure(self,h):
        if self.y+h>self.end:
            self.next_page()

    def paragraph(self,text,size=11.5,bold=False,rtl=True,mono=False,indent=0,color=None,gap=8,background=None):
        # Bound each Pango layout to avoid native allocations proportional to
        # a malicious single 50MiB paragraph. All chunks are still rendered.
        indent=min(max(0,indent),self.width-55)
        x=self.LEFT+(indent if not rtl else 0)
        w=self.width-indent
        text=_str(text)
        for start in range(0,max(1,len(text)),16000):
            chunk=text[start:start+16000]
            l=_Layout(self,chunk,w-(12 if background else 0),size,bold,rtl,mono)
            try:
                for i,(_,_,_,height) in enumerate(l.lines):
                    self.ensure(height+(4 if background else 0))
                    if background:self.rect(x,self.y,w,height+4,background,None)
                    self.color(color or self.INK)
                    l.line(i,x+(6 if background else 0),self.y+(2 if background else 0))
                    self.y+=height+(4 if background else 0)
            finally:l.close()
        self.y+=gap

    def rule(self):
        self.ensure(14);L=self.L;self.color(self.RULE)
        L.cairo_set_line_width(self.cr,0.7)
        L.cairo_move_to(self.cr,self.LEFT,self.y+5);L.cairo_line_to(self.cr,self.WIDTH-self.RIGHT,self.y+5)
        L.cairo_stroke(self.cr);self.y+=15

    def image(self,media):
        """Draw allowed raster image locally; GIF uses first frame in PDF."""
        try:
            from PIL import Image,ImageOps
            with Image.open(io.BytesIO(media[2])) as im:
                if im.width*im.height>MAX_IMAGE_PIXELS:
                    return False
                im.seek(0)
                im=ImageOps.exif_transpose(im)
                im.thumbnail((1400,1400),Image.Resampling.LANCZOS)
                im=im.convert("RGBA")
                iw,ih=im.size
                buf=io.BytesIO();im.save(buf,"PNG");raw=buf.getvalue()
        except Exception:
            return False
        offset=0
        @_READ
        def read(_,data,n):
            nonlocal offset
            if offset+n>len(raw):return 10
            C.memmove(data,raw[offset:offset+n],n);offset+=n;return 0
        L=self.L
        sf=L.cairo_image_surface_create_from_png_stream(read,None)
        try:
            if not sf or L.cairo_surface_status(sf):
                return False
            scale=min(self.width/iw,(self.end-self.TOP-20)/ih,1.0)
            w=iw*scale;h=ih*scale
            self.ensure(h+10)
            L.cairo_save(self.cr);L.cairo_translate(self.cr,self.LEFT+(self.width-w)/2,self.y)
            L.cairo_scale(self.cr,scale,scale);L.cairo_set_source_surface(self.cr,sf,0,0);L.cairo_paint(self.cr);L.cairo_restore(self.cr)
            self.y+=h+9
            return True
        finally:
            if sf:L.cairo_surface_destroy(sf)

    def list(self,items,style,depth=0):
        for i,item in enumerate(items,1):
            marker=(str(i)+". " if style=="ordered" else "☑ " if style=="checklist" and item["checked"] else "☐ " if style=="checklist" else "• ")
            self.paragraph(marker+item["content"]["text"],indent=12+depth*14,gap=3)
            if item["children"]:
                self.list(item["children"],style,depth+1)

    def table(self,rows,headings):
        n=max(map(len,rows),default=0)
        if not n:
            self.paragraph("(جدول خالی)",color=self.SUBTLE)
            return
        if n>9:
            self.paragraph("جدول عریض: برای حفظ خوانایی، سلول‌های هر ردیف به‌صورت فهرست نمایش داده می‌شوند.",size=10,color=self.SUBTLE)
            heads=[c["text"] for c in rows[0]] if headings else []
            if headings:
                self.paragraph("سرستون‌ها: "+" | ".join(heads),bold=True)
            for i,row in enumerate(rows[1:] if headings else rows,1):
                self.paragraph("ردیف "+str(i),bold=True,size=11)
                for c,cell in enumerate(row):
                    title=heads[c] if c<len(heads) else "ستون "+str(c+1)
                    self.paragraph(title+": "+cell["text"],size=10.5,indent=10,gap=3)
            return
        w=self.width/n;pad=5
        def layouts(row,bold=False):
            out=[]
            try:
                for i in range(n):
                    t=row[i]["text"] if i<len(row) else ""
                    if len(t)>200000:
                        raise DocumentExportError("PDF table cell exceeds renderer limit; JSON/HTML preserve raw data")
                    out.append(_Layout(self,t,w-2*pad,9.5,bold))
                return out
            except Exception:
                for l in out:l.close()
                raise
        def heights(ls):
            return [max((l.lines[i][3] for l in ls if i<len(l.lines)),default=12) for i in range(max(map(lambda l:len(l.lines),ls),default=1))]
        def draw(ls,hs,start,stop,header):
            h=sum(hs[start:stop])+pad*2
            for j,l in enumerate(ls):
                x=self.WIDTH-self.RIGHT-(j+1)*w
                self.rect(x,self.y,w,h,(0.89,0.94,0.94) if header else (1,1,1),self.RULE)
                yy=self.y+pad
                for i in range(start,stop):
                    if i<len(l.lines):
                        self.color(self.INK);l.line(i,x+pad,yy)
                    yy+=hs[i]
            self.y+=h
        header_ls=layouts(rows[0],True) if headings else None
        header_hs=heights(header_ls) if header_ls else []
        repeat=bool(header_ls and sum(header_hs)+2*pad<90)
        def row(ls,hs,header=False):
            i=0
            while i<len(hs):
                if self.y+hs[i]+2*pad>self.end:
                    self.next_page()
                    if repeat and not header:draw(header_ls,header_hs,0,len(header_hs),True)
                avail=self.end-self.y-2*pad
                j=i;total=0
                while j<len(hs) and total+hs[j]<=avail:
                    total+=hs[j];j+=1
                if j==i:
                    raise DocumentExportError("PDF table row exceeds page")
                draw(ls,hs,i,j,header);i=j
        try:
            if header_ls:row(header_ls,header_hs,True)
            for r in rows[1:] if headings else rows:
                ls=layouts(r)
                try:row(ls,heights(ls))
                finally:
                    for l in ls:l.close()
        finally:
            for l in header_ls or []:l.close()
        self.y+=10

    def block(self,b):
        if b.get("archive_notice"):
            self.paragraph(b["archive_notice"],size=9.5,color=self.SUBTLE)
        k=b["type"]
        if k=="heading":
            self.paragraph(b["content"]["text"],size=max(12,21-b["level"]*1.6),bold=True,color=self.ACCENT,gap=10)
        elif k=="paragraph":
            self.paragraph(b["content"]["text"])
        elif k=="quote":
            self.paragraph(b["content"]["text"],indent=10,color=self.SUBTLE,background=(0.94,0.97,0.97))
            if b["caption"]["text"]:self.paragraph("— "+b["caption"]["text"],size=10,indent=10,color=self.SUBTLE)
        elif k=="code":
            if b["language"]:self.paragraph(b["language"],size=9,rtl=False,color=self.SUBTLE,gap=2)
            self.paragraph(b["code"],size=10,rtl=False,mono=True,background=(0.95,0.96,0.96))
        elif k=="delimiter":self.rule()
        elif k=="list":self.list(b["items"],b["style"])
        elif k=="table":self.table(b["rows"],b["headings"])
        elif k=="media":
            if b["image"] and not self.image(b["media"]):
                self.paragraph("تصویر قابل نمایش نیست؛ دادهٔ اصلی در JSON محفوظ است.",size=9.5,color=self.SUBTLE)
            self.paragraph(_media_note(b),size=10.5,bold=True,color=self.SUBTLE,gap=4)
            if b["caption"]["text"]:self.paragraph(b["caption"]["text"],size=10.5,color=self.SUBTLE)
            if b["media"] and not b["image"]:
                self.paragraph("دادهٔ فایل در خروجی JSON محفوظ است.",size=9.5,color=self.SUBTLE)
        elif k=="notice":
            self.paragraph(b["description"],size=10.5,bold=True,background=(1,0.96,0.89))
        else:
            self.paragraph("بلوک «"+b["kind"]+"» در این قالب قابل نمایش کامل نیست؛ دادهٔ اصلی در JSON محفوظ است.",size=10,color=self.SUBTLE)
            if b["description"]:self.paragraph(b["description"],size=10,color=self.SUBTLE)

    def close(self,success=False):
        if self.closed:return
        try:
            if success:
                self.footer();self.L.cairo_show_page(self.cr)
            self.L.cairo_destroy(self.cr)
            self.L.cairo_surface_finish(self.surface)
            status=self.L.cairo_surface_status(self.surface)
        finally:
            self.L.cairo_surface_destroy(self.surface);self.closed=True
        if success and (status or self.overflow):
            raise DocumentExportError("PDF render failed or output exceeds 64 MiB")

    def finish(self):
        self.close(True)
        out=b"".join(self.parts)
        if not out.startswith(b"%PDF-") or len(out)>MAX_OUTPUT_BYTES:
            raise DocumentExportError("invalid PDF output")
        return out


def _export_pdf(doc,blocks):
    pdf=_PDF()
    try:
        pdf.paragraph(doc["title"],size=24,bold=True,color=pdf.ACCENT,gap=6)
        pdf.rule()
        for b in blocks:pdf.block(b)
        return pdf.finish()
    finally:
        pdf.close()


def export_document(doc,kind,source=None):
    """Return bytes for authorized versioned document; no mutations.

    source=None defaults to canonical current text when doc.conflict is true.
    Explicit source='blocks' selects archived block projection, with warning.
    JSON always preserves the complete supplied portable envelope.
    """
    k=normalize_kind(kind)
    exact=_validate(doc)
    if k=="json":
        return exact
    blocks=_blocks(doc,source)
    if k=="html":out=_export_html(doc,blocks)
    elif k=="md":out=_export_md(doc,blocks)
    else:out=_export_pdf(doc,blocks)
    if len(out)>MAX_OUTPUT_BYTES:
        raise DocumentExportError("readable export exceeds 64 MiB; use JSON")
    return out


def export_info(doc,kind,source=None):
    """Human-readable fidelity caveats and precise encoded request limits."""
    k=normalize_kind(kind);_validate(doc)
    result={"format":k,"content_type":CONTENT_TYPES[k],"filename":export_name(doc["title"],k),
        "request_limit_bytes":MAX_REQUEST_BYTES,"max_raw_base64_before_json_overhead_bytes":3*(MAX_REQUEST_BYTES//4),
        "warnings":[]}
    if k=="json":return result
    blocks=_blocks(doc,source)
    if doc.get("conflict") is True:result["warnings"].append("متن فعلی و نسخهٔ بلوکی متفاوت‌اند؛ هشدار و نسخهٔ انتخاب‌شده در خروجی درج می‌شود.")
    if any(b["type"]=="unsupported" or b.get("archive_notice") for b in blocks):result["warnings"].append("بلوک‌های آرشیوی/ناشناخته با توضیح امن نمایش داده می‌شوند؛ JSON دادهٔ اصلی را حفظ می‌کند.")
    if any(b["type"]=="media" and b["had_url"] and not b["media"] for b in blocks):result["warnings"].append("نشانی خارجی یا دادهٔ رسانهٔ نامعتبر بارگیری نمی‌شود.")
    if k in ("pdf","md") and any(b["type"]=="media" and b["media"] and not b["image"] for b in blocks):result["warnings"].append("در این قالب، پیوست غیرتصویری با نام و توضیح نمایش می‌یابد؛ دادهٔ فایل در JSON محفوظ است.")
    if k=="pdf":result["warnings"].append("PDF متن فارسی شکل‌داده‌شده، جدول و تصویر ایستا دارد؛ انیمیشن و ریزقالب‌بندی درون‌خطی حفظ نمی‌شوند. جدول بسیار عریض به‌صورت فهرست ردیف‌ها نمایش می‌یابد.")
    if k=="md":result["warnings"].append("نمایش تصویر داده‌ای به پشتیبانی نمایشگر Markdown بستگی دارد.")
    return result

