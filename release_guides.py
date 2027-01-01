"""Public release-guide metadata gate, independent of user data and notifications."""
import datetime, json, pathlib, re
ROOT=pathlib.Path(__file__).resolve().parent
MARKER=re.compile(r'[1-9]\d{0,5}(?:-[a-zA-Z0-9][a-zA-Z0-9-]{0,40})?\Z')
KINDS={'feature','improvement','fix'}
ICONS={'tasks','calendar','chat','docs','table','settings','spark'}
BAD=re.compile(r'https?://|<[^>]*>|\b(?:password|token|secret|api[_ -]?key)\s*[:=]|\b(?:TBD|TODO|PLACEHOLDER)\b|(?:رمز عبور|کلید محرمانه)\s*[:=]',re.I)
GENERIC={'بهبود عملکرد','رفع اشکالات','نسخه جدید','به‌روزرسانی شد','تغییرات انجام شد','به‌روزرسانی سیمبا'}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('duplicate guide key')
        out[k]=v
    return out
def txt(value,low,high):
    return isinstance(value,str) and low<=len(value.strip())<=high and not any(ord(ch)<32 for ch in value) and value.strip() not in GENERIC and not BAD.search(value)
def index_marker(index):
    matches=re.findall(r'/style\.css\?v=([^"\s]+)',index.read_text(encoding='utf-8'))
    if len(matches)!=1 or not MARKER.fullmatch(matches[0]):raise ValueError('exact loaded release marker unavailable')
    return matches[0]
def validate(data,marker):
    if not isinstance(data,dict) or set(data)!={'schema_version','releases'} or type(data['schema_version']) is not int or data['schema_version']!=1:raise ValueError('guide schema invalid')
    rows=data['releases']
    if not isinstance(rows,list) or not 1<=len(rows)<=1000:raise ValueError('invalid release archive')
    seen=set();last=0;last_date=None
    for r in rows:
        if not isinstance(r,dict) or set(r)!={'marker','version','date','title','summary','sections'}:raise ValueError('missing guide fields')
        v=r['marker']
        if not isinstance(v,str) or not MARKER.fullmatch(v) or v in seen:raise ValueError('invalid or duplicate exact marker')
        major=int(v.split('-')[0])
        if type(r['version']) is not int or r['version']!=major or major<last:raise ValueError('release version order/mismatch')
        if not isinstance(r['date'],str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',r['date']):raise ValueError('release date required')
        date=datetime.date.fromisoformat(r['date'])
        if last_date and date<last_date:raise ValueError('release date order')
        last_date=date;last=major;seen.add(v)
        if not txt(r['title'],8,140) or not txt(r['summary'],35,600):raise ValueError('specific release title and summary required')
        sections=r['sections']
        if not isinstance(sections,list) or not 1<=len(sections)<=10:raise ValueError('release sections required')
        titles=set()
        for section in sections:
            if not isinstance(section,dict) or set(section)!={'title','features'} or not txt(section['title'],4,120):raise ValueError('section title required')
            fs=section['features']
            if not isinstance(fs,list) or not 1<=len(fs)<=12:raise ValueError('feature details required')
            for f in fs:
                if not isinstance(f,dict) or set(f)!={'icon','title','change','how','kind'} or f.get('kind') not in KINDS or f['icon'] not in ICONS or not txt(f['title'],5,110) or f['title'] in titles or not txt(f['change'],28,700) or not txt(f['how'],28,700):raise ValueError('specific feature title, change and how-to required')
                if f['change'].strip()==f['how'].strip():raise ValueError('how-to must not duplicate change')
                titles.add(f['title'])
    if marker not in seen or rows[-1]['marker']!=marker:raise ValueError('current exact marker needs its own final guide')
    return rows[-1]
def validate_current(expected_major=None,root=ROOT):
    marker=index_marker(root/'index.html')
    major=int(marker.split('-')[0])
    if expected_major is not None and major!=expected_major:raise ValueError('release guide major mismatch')
    p=root/'release-guides.json'
    if p.stat().st_size>2000000:raise ValueError('guide archive too large')
    data=json.loads(p.read_text(encoding='utf-8'),object_pairs_hook=unique)
    r=validate(data,marker)
    return r
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-release',type=int,required=True)
    arg=parser.parse_args()
    r=validate_current(arg.check_release)
    print('RELEASE_GUIDE_GATE_PASS',r['marker'],len(r['sections']),sum(len(s['features']) for s in r['sections']))
