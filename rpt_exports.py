"""Report exports from a complete, already-authorized rpt_query result.
No SQL, file paths, network or ACL decisions here; caller must use action='export'.
All metadata is explicit, never substitute rows or hide incomplete result.
"""
from __future__ import annotations
import csv,datetime as dt,io,json,math,re,zipfile,ctypes as C
from decimal import Decimal
from urllib.parse import quote
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
import workbook_io as wio
import workbook_types
import doc_exports as de

TZ=ZoneInfo('Asia/Tehran')
MAX_ROWS=10000
MAX_COLS=100
MAX_CELLS=250000
MAX_TEXT=32767
MAX_OUTPUT=32*1024*1024
MAX_TEXT_TOTAL=12*1024*1024
MAX_PDF_ROWS=10000
MAX_CHART=24
CONTENT_TYPES={'xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','csv':'text/csv; charset=utf-8','pdf':'application/pdf'}
class ReportExportError(ValueError):pass
def require(ok,msg='ساختار گزارش نامعتبر است.'):
    if not ok:raise ReportExportError(msg)
def normalize_kind(kind):
    require(isinstance(kind,str),'قالب خروجی نامعتبر است.')
    k=kind.lower().strip().lstrip('.')
    if k=='excel':k='xlsx'
    require(k in CONTENT_TYPES,'قالب خروجی فقط Excel، CSV یا PDF است.')
    return k
def export_name(title,kind):
    return de.safe_filename(title or 'گزارش سیمبا',fallback='simba-report',maxlen=100)+'.'+normalize_kind(kind)
def content_disposition(kind,title=None):
    k=normalize_kind(kind);name=export_name(title,k)
    return 'attachment; filename="simba-report.'+k+'"; filename*=UTF-8\'\''+quote(name,safe='')
def scalar(v):
    if v is None or type(v) is bool:return v
    if isinstance(v,(dt.datetime,dt.date)):v=v.isoformat()
    if type(v) in (int,float) or isinstance(v,Decimal):
        try:d=Decimal(str(v))
        except Exception:raise ReportExportError('عدد نامعتبر است.')
        require(d.is_finite() and abs(d.adjusted())<=300,'عدد خارج از محدوده است.')
        return v
    require(isinstance(v,str),'مقدار غیرمجاز در گزارش.')
    require(len(v)<=MAX_TEXT,'محتوای سلول بیش از حد بزرگ است.')
    require(not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]',v),'کاراکتر غیرمجاز در سلول.')
    return v
def text(v):
    v=scalar(v)
    if v is None:return ''
    if type(v) is bool:return 'TRUE' if v else 'FALSE'
    if isinstance(v,Decimal):return format(v,'f')
    return str(v)
def json_value(v):
    if isinstance(v,(Decimal,dt.date,dt.datetime)):return text(v)
    raise TypeError('unsupported metadata')
def meta_json(v):
    try:s=json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),default=json_value,allow_nan=False)
    except (TypeError,ValueError,RecursionError):raise ReportExportError('فراداده گزارش نامعتبر است.')
    require(len(s)<=MAX_TEXT,'فراداده گزارش بیش از حد بزرگ است.')
    return scalar(s)
def jalali(v):
    if v in (None,''):return ''
    s=text(v)
    try:
        # Dates remain Gregorian ISO in data; this is a companion display only.
        if len(s)==10:d=dt.date.fromisoformat(s);return workbook_types.gregorian_to_jalali(d).replace('-','/').translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
        t=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
        if t.tzinfo:t=t.astimezone(TZ)
        return (workbook_types.gregorian_to_jalali(t.date()).replace('-','/')+' '+t.strftime('%H:%M:%S')).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
    except (ValueError,TypeError,OverflowError):return 'تبدیل شمسی نامعتبر'
def timestamp(value=None):
    if value is None:t=dt.datetime.now(TZ)
    elif isinstance(value,dt.datetime):t=value
    elif isinstance(value,str):
        try:t=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
        except ValueError:raise ReportExportError('زمان تولید نامعتبر است.')
    else:raise ReportExportError('زمان تولید نامعتبر است.')
    require(t.tzinfo is not None,'منطقه زمانی تولید گزارش لازم است.')
    return t.astimezone(TZ)
def exact_xlsx(v):
    # Excel's 15-digit numerical precision must not silently alter exact data.
    if type(v) in (int,float) or isinstance(v,Decimal):
        d=Decimal(str(v))
        if len(d.normalize().as_tuple().digits)>15 or abs(d)>=Decimal('1e15'):return text(v)
    return v
def validate_result(result):
    require(isinstance(result,dict) and result.get('complete') is True,'نتیجه ناقص است؛ خروجی کامل بگیرید.')
    cols=result.get('columns');rows=result.get('rows');total=result.get('total')
    require(isinstance(cols,list) and 1<=len(cols)<=MAX_COLS and isinstance(rows,list) and type(total) is int and total==len(rows) and 0<=total<=MAX_ROWS,'تعداد یا ساختار ردیف‌های گزارش نامعتبر است.')
    require((total+1)*len(cols)<=MAX_CELLS,'تعداد سلول‌های گزارش بیش از حد مجاز است.')
    clean=[];ids=set();labels=set();size=0
    for c in cols:
        require(isinstance(c,dict) and isinstance(c.get('id'),str) and 1<=len(c['id'])<=128 and c['id'] not in ids and isinstance(c.get('label'),str) and c['label'].strip() and c.get('type') in ('text','number','date','bool'),'ستون گزارش نامعتبر است.')
        label=scalar(c['label']);require(len(label)<=200,'عنوان ستون بیش از حد بزرگ است.')
        # Duplicate labels are legal: retain label and distinguish using stable ID.
        clean.append(dict(id=c['id'],label=label,type=c['type']));ids.add(c['id']);labels.add(label)
    data=[]
    for row in rows:
        require(isinstance(row,dict) and set(row)==ids,'ستون‌های ردیف با تعریف گزارش یکسان نیست.')
        x={k:scalar(row[k]) for k in ids}
        size+=sum(len(text(v).encode('utf-8')) for v in x.values())
        require(size<=MAX_TEXT_TOTAL,'حجم داده گزارش برای خروجی بیش از حد مجاز است.')
        data.append(x)
    metrics=result.get('metrics',[])
    require(isinstance(metrics,list) and len(metrics)<=100,'ساختار شاخص‌ها نامعتبر است.')
    ms=[]
    for m in metrics:
        require(isinstance(m,dict) and isinstance(m.get('label'),str),'شاخص گزارش نامعتبر است.')
        ms.append([scalar(m.get('id','')),scalar(m['label']),scalar(m.get('value')),scalar(m.get('unit','')),meta_json(m.get('coverage')),scalar(m.get('reason') or '')])
    return clean,data,ms
def display_data(cols,rows):
    headers=[];out=[]
    for c in cols:
        headers.append(c['label']+(' (ISO میلادی)' if c['type']=='date' else ''))
        if c['type']=='date':headers.append(c['label']+' (شمسی)')
    require((len(rows)+1)*len(headers)<=MAX_CELLS,'تعداد سلول‌های نمای شمسی بیش از حد مجاز است.')
    for row in rows:
        line=[]
        for c in cols:
            v=row[c['id']];line.append(v)
            if c['type']=='date':line.append(jalali(v))
        out.append(line)
    return headers,out
def chart_spec(cols,rows,metrics,chart):
    if chart in (False,{}):return None,'نمودار انتخاب نشده است.'
    cmap={c['id']:c for c in cols}
    inferred=False
    if chart is None:
        # Only infer chart for a small existing series. No new aggregation,
        # no sampling, no mixing incompatible metric units.
        cat=next((c for c in cols if c['type'] in ('text','date')),None);num=next((c for c in cols if c['type']=='number'),None)
        if cat and num and 1<=len(rows)<=MAX_CHART:
            chart=dict(type='bar',label=cat['id'],value=num['id']);inferred=True
        else:return None,'نمودار مستقل انتخاب نشده است.'
    require(isinstance(chart,dict),'تعریف نمودار نامعتبر است.')
    k=chart.get('type',chart.get('kind','bar'))
    aliases={'horizontalBar':'bar','doughnut':'pie','column':'bar'}
    k=aliases.get(k,k)
    x=chart.get('label',chart.get('x',chart.get('category')));y=chart.get('value',chart.get('y',chart.get('series')))
    if isinstance(x,dict):x=x.get('field',x.get('id'))
    if isinstance(y,dict):y=y.get('field',y.get('id'))
    if isinstance(y,list) and len(y)==1:y=y[0]
    require(isinstance(k,str) and k in ('bar','line','pie') and isinstance(x,str) and isinstance(y,str) and x in cmap and y in cmap and x!=y and cmap[y]['type']=='number','نمودار با ستون‌های گزارش سازگار نیست.')
    if not rows:return None,'گزارش بدون داده است؛ نموداری وجود ندارد.'
    if len(rows)>MAX_CHART:return None,'نمودار بیش از ۲۴ نقطه دارد؛ تمام داده‌ها در جدول آمده‌اند و نمودار حذف شد.'
    points=[]
    for row in rows:
        v=row[y]
        if v is None:return None,'نمودار دارای مقدار نامشخص است؛ تمام داده‌ها در جدول آمده‌اند.'
        try:d=Decimal(str(v))
        except Exception:return None,'مقدار نمودار عددی نیست.'
        if not d.is_finite() or len(d.normalize().as_tuple().digits)>15:return None,'دقت عددی نمودار قابل تضمین نیست؛ مقدار دقیق در جدول حفظ شد.'
        label=text(row[x])
        if cmap[x]['type']=='date':label=jalali(row[x]) or label
        points.append((label,d))
    if k=='pie' and (any(v<0 for _,v in points) or sum(v for _,v in points)<=0):return None,'نمودار دایره‌ای برای داده‌های منفی یا مجموع صفر معتبر نیست.'
    return dict(type=k,label=cmap[x]['label'],value=cmap[y]['label'],points=points,title=cmap[y]['label']+' بر حسب '+cmap[x]['label'],inferred=inferred),'نمودار از همان ردیف‌های فیلترشده ساخته شد.'
def prepare(result,filters=None,title=None,generated_at=None,chart=None):
    cols,rows,metrics=validate_result(result)
    title=scalar(title or 'گزارش سیمبا');require(isinstance(title,str) and 1<=len(title)<=250,'عنوان گزارش نامعتبر است.')
    generated=timestamp(generated_at)
    headers,data=display_data(cols,rows)
    chart_data,chart_note=chart_spec(cols,rows,metrics,chart)
    period=result.get('period');period=period if period is not None else {}
    pmeta=meta_json(period)
    jalali_period=''
    if isinstance(period,dict):
        jalali_period=' تا '.join(jalali(period[k]) for k in ('from','to') if period.get(k))
    metadata=[
      ['عنوان گزارش',title],['زمان تولید (شمسی، تهران)',jalali(generated)],['زمان تولید (ISO 8601)',generated.isoformat(timespec='seconds')],
      ['منبع',scalar(result.get('source',''))],['تعداد ردیف خروجی',len(rows)],['تعداد فیلترشده',scalar(result.get('filtered_total',len(rows)))],
      ['دوره (میلادی)',pmeta],['دوره (شمسی)',jalali_period],['واحد',scalar(result.get('unit',''))],
      ['تعریف',scalar(result.get('definition',''))],['پوشش',meta_json(result.get('coverage'))],
      ['فیلترهای اعمال‌شده',meta_json(filters if filters is not None else {})],['نمودار',chart_note],
      ['تاریخ‌ها','تاریخ میلادی اصلی در جدول و ستون نمای شمسی قرار دارد.'],['دقت Excel','اعداد بیش از ۱۵ رقم معنادار به‌صورت متن حفظ می‌شوند.'],
      ['ستون‌ها',meta_json(cols)]]
    return dict(title=title,generated=generated,headers=headers,data=data,metadata=metadata,metrics=metrics,chart=chart_data,chart_note=chart_note)
METRIC_HEADERS=['شناسه','شاخص','مقدار','واحد','پوشش','علت عدم محاسبه']
def csv_bytes(p):
    buf=io.StringIO(newline='')
    writer=csv.writer(buf,dialect='excel',lineterminator='\r\n')
    def put(row):writer.writerow([wio._csv_safe(text(v)) for v in row])
    put(['# شناسنامه گزارش','مقدار'])
    for row in p['metadata']:put(row)
    if p['metrics']:
        put([]);put(['# شاخص‌ها']);put(METRIC_HEADERS)
        for row in p['metrics']:put(row)
    put([]);put(['# جدول داده‌ها']);put(p['headers'])
    for row in p['data']:put(row)
    return buf.getvalue().encode('utf-8-sig')

S=wio.NS;REL=wio.REL_NS;PKG=wio.PKG_REL;CT=wio.CT
CNS='http://schemas.openxmlformats.org/drawingml/2006/chart'
XDR='http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing'
ANS='http://schemas.openxmlformats.org/drawingml/2006/main'
def tag(ns,n):return '{%s}%s'%(ns,n)
def elem(root,ns,n,attrs=None,**kw):return ET.SubElement(root,tag(ns,n),attrs or {},**kw)
def x(root,n,attrs=None,**kw):return elem(root,S,n,attrs,**kw)
def c(root,n,attrs=None,**kw):return elem(root,CNS,n,attrs,**kw)
def d(root,n,attrs=None,**kw):return elem(root,XDR,n,attrs,**kw)
def a(root,n,attrs=None,**kw):return elem(root,ANS,n,attrs,**kw)
def xml(root):return ET.tostring(root,encoding='utf-8',xml_declaration=True)
def style_xml():
    root=ET.Element(tag(S,'styleSheet'))
    fonts=x(root,'fonts',count='2')
    for bold in (False,True):
        f=x(fonts,'font');x(f,'sz',val='11');x(f,'name',val='Tahoma')
        if bold:x(f,'b');x(f,'color',rgb='FFFFFFFF')
    fills=x(root,'fills',count='3')
    for pattern in ('none','gray125','solid'):
        f=x(fills,'fill');pf=x(f,'patternFill',patternType=pattern)
        if pattern=='solid':x(pf,'fgColor',rgb='FF2E6D66');x(pf,'bgColor',indexed='64')
    borders=x(root,'borders',count='2');b=x(borders,'border')
    for n in ('left','right','top','bottom','diagonal'):x(b,n)
    b=x(borders,'border')
    for n in ('left','right','top','bottom'):
        e=x(b,n,style='thin');x(e,'color',rgb='FFD9E2DE')
    x(b,'diagonal')
    cs=x(root,'cellStyleXfs',count='1');x(cs,'xf',numFmtId='0',fontId='0',fillId='0',borderId='0')
    cs=x(root,'cellXfs',count='3')
    f=x(cs,'xf',numFmtId='0',fontId='0',fillId='0',borderId='0',xfId='0');x(f,'alignment',vertical='center',readingOrder='2')
    f=x(cs,'xf',numFmtId='0',fontId='1',fillId='2',borderId='1',xfId='0',applyFont='1',applyFill='1',applyBorder='1',applyAlignment='1');x(f,'alignment',horizontal='right',vertical='center',wrapText='1',readingOrder='2')
    f=x(cs,'xf',numFmtId='0',fontId='0',fillId='0',borderId='1',xfId='0',applyBorder='1',applyAlignment='1');x(f,'alignment',vertical='top',wrapText='1',readingOrder='2')
    cs=x(root,'cellStyles',count='1');x(cs,'cellStyle',name='Normal',xfId='0',builtinId='0')
    return xml(root)
def sheet_xml(headers,rows,chart=False):
    root=ET.Element(tag(S,'worksheet'))
    views=x(root,'sheetViews');view=x(views,'sheetView',workbookViewId='0',rightToLeft='1')
    x(view,'pane',ySplit='1',topLeftCell='A2',activePane='bottomLeft',state='frozen')
    x(root,'sheetFormatPr',defaultRowHeight='18')
    cols=x(root,'cols')
    for j,h in enumerate(headers,1):
        # Bounded width sampled from first 100 rows, no truncation of cell values.
        width=max(len(text(h)),max((len(text(r[j-1])) for r in rows[:100]),default=0))+3
        x(cols,'col',min=str(j),max=str(j),width=str(min(48,max(12,width))),customWidth='1')
    body=x(root,'sheetData')
    for rn,row in enumerate([headers,*rows],1):
        rr=x(body,'row',r=str(rn),ht='22' if rn==1 else '20',customHeight='1')
        for j,v in enumerate(row,1):
            # Inline strings do not execute formula-like content. Long exact
            # numerics remain text rather than lossy Excel numbers.
            wio._xml_cell(rr,wio._excel_col(j)+str(rn),exact_xlsx(v))
            rr[-1].set('s','1' if rn==1 else '2')
    if rows:x(root,'autoFilter',ref='A1:'+wio._excel_col(len(headers))+str(len(rows)+1))
    if chart:x(root,'drawing',{tag(REL,'id'):'rId1'})
    return xml(root)
def chart_xml(ch):
    root=ET.Element(tag(CNS,'chartSpace'));c(root,'date1904',val='0');c(root,'lang',val='fa-IR')
    chart=c(root,'chart');title=c(chart,'title');tx=c(title,'tx');rich=c(tx,'rich');a(rich,'bodyPr');a(rich,'lstStyle');para=a(rich,'p');run=a(para,'r');a(run,'t').text=ch['title'];c(title,'layout');c(title,'overlay',val='0')
    plot=c(chart,'plotArea');c(plot,'layout')
    name={'bar':'barChart','line':'lineChart','pie':'pieChart'}[ch['type']]
    series=c(plot,name)
    if name=='barChart':c(series,'barDir',val='col');c(series,'grouping',val='clustered')
    if name=='lineChart':c(series,'grouping',val='standard')
    if name=='pieChart':c(series,'varyColors',val='1')
    ser=c(series,'ser');c(ser,'idx',val='0');c(ser,'order',val='0')
    tx=c(ser,'tx');c(tx,'v').text=ch['value']
    if name=='lineChart':
        marker=c(ser,'marker');c(marker,'symbol',val='circle');c(marker,'size',val='5')
    cat=c(ser,'cat');ref=c(cat,'strRef');c(ref,'f').text="'نمودار'!$A$2:$A$"+str(len(ch['points'])+1)
    cache=c(ref,'strCache');c(cache,'ptCount',val=str(len(ch['points'])))
    for i,(label,v) in enumerate(ch['points']):c(c(cache,'pt',idx=str(i)),'v').text=label
    val=c(ser,'val');ref=c(val,'numRef');c(ref,'f').text="'نمودار'!$B$2:$B$"+str(len(ch['points'])+1)
    cache=c(ref,'numCache');c(cache,'formatCode').text='General';c(cache,'ptCount',val=str(len(ch['points'])))
    for i,(_,v) in enumerate(ch['points']):c(c(cache,'pt',idx=str(i)),'v').text=text(v)
    if name!='pieChart':
        if name=='barChart':c(series,'gapWidth',val='130')
        c(series,'axId',val='100');c(series,'axId',val='101')
        axis=c(plot,'catAx');c(axis,'axId',val='100');c(c(axis,'scaling'),'orientation',val='minMax');c(axis,'delete',val='0');c(axis,'axPos',val='b');c(axis,'tickLblPos',val='nextTo');c(axis,'crossAx',val='101');c(axis,'crosses',val='autoZero');c(axis,'auto',val='1');c(axis,'lblAlgn',val='ctr');c(axis,'lblOffset',val='100')
        axis=c(plot,'valAx');c(axis,'axId',val='101');c(c(axis,'scaling'),'orientation',val='minMax');c(axis,'delete',val='0');c(axis,'axPos',val='l');c(axis,'majorGridlines');c(axis,'numFmt',formatCode='General',sourceLinked='1');c(axis,'tickLblPos',val='nextTo');c(axis,'crossAx',val='100');c(axis,'crosses',val='autoZero');c(axis,'crossBetween',val='between')
    else:
        legend=c(chart,'legend');c(legend,'legendPos',val='r');c(legend,'layout');c(legend,'overlay',val='0')
    c(chart,'plotVisOnly',val='1');c(chart,'dispBlanksAs',val='gap');c(chart,'showDLblsOverMax',val='0')
    return xml(root)
def drawing_xml():
    root=ET.Element(tag(XDR,'wsDr'));anchor=d(root,'twoCellAnchor')
    for name,col,row in [('from',3,1),('to',13,19)]:
        e=d(anchor,name);d(e,'col').text=str(col);d(e,'colOff').text='0';d(e,'row').text=str(row);d(e,'rowOff').text='0'
    frame=d(anchor,'graphicFrame',macro='');nv=d(frame,'nvGraphicFramePr');d(nv,'cNvPr',id='2',name='Simba report chart');d(nv,'cNvGraphicFramePr')
    trans=d(frame,'xfrm');a(trans,'off',x='0',y='0');a(trans,'ext',cx='0',cy='0')
    graphic=a(frame,'graphic');gd=a(graphic,'graphicData',uri=CNS);c(gd,'chart',{tag(REL,'id'):'rId1'})
    d(anchor,'clientData');return xml(root)
def xlsx_bytes(p):
    sheets=[('داده‌های گزارش',p['headers'],p['data'],False),('شناسنامه',['موضوع','مقدار'],p['metadata'],False)]
    if p['metrics']:sheets.append(('شاخص‌ها',METRIC_HEADERS,p['metrics'],False))
    if p['chart']:sheets.append(('نمودار',[p['chart']['label'],p['chart']['value']],[list(row) for row in p['chart']['points']],True))
    wb=ET.Element(tag(S,'workbook'));x(x(wb,'bookViews'),'workbookView',activeTab='0')
    ws=x(wb,'sheets');rels=[]
    ct=ET.Element(tag(CT,'Types'))
    elem(ct,CT,'Default',Extension='rels',ContentType='application/vnd.openxmlformats-package.relationships+xml');elem(ct,CT,'Default',Extension='xml',ContentType='application/xml')
    def override(path,typ):elem(ct,CT,'Override',PartName='/'+path,ContentType='application/vnd.openxmlformats-officedocument.'+typ+'+xml')
    override('xl/workbook.xml','spreadsheetml.sheet.main');override('xl/styles.xml','spreadsheetml.styles')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for i,(name,headers,rows,has_chart) in enumerate(sheets,1):
            x(ws,'sheet',{'name':name,'sheetId':str(i),tag(REL,'id'):'rId'+str(i)})
            rels.append(('rId'+str(i),'worksheet',f'worksheets/sheet{i}.xml'))
            f=f'xl/worksheets/sheet{i}.xml';override(f,'spreadsheetml.worksheet');z.writestr(f,sheet_xml(headers,rows,has_chart))
            if has_chart:
                override('xl/drawings/drawing1.xml','drawing');override('xl/charts/chart1.xml','drawingml.chart')
                z.writestr(f'xl/worksheets/_rels/sheet{i}.xml.rels',wio._relationships_xml([('rId1','drawing','../drawings/drawing1.xml')]))
                z.writestr('xl/drawings/drawing1.xml',drawing_xml())
                z.writestr('xl/drawings/_rels/drawing1.xml.rels',wio._relationships_xml([('rId1','chart','../charts/chart1.xml')]))
                z.writestr('xl/charts/chart1.xml',chart_xml(p['chart']))
        rels.append(('rId'+str(len(sheets)+1),'styles','styles.xml'))
        z.writestr('[Content_Types].xml',xml(ct));z.writestr('_rels/.rels',wio._relationships_xml([('rId1','officeDocument','xl/workbook.xml')]))
        z.writestr('xl/workbook.xml',xml(wb));z.writestr('xl/_rels/workbook.xml.rels',wio._relationships_xml(rels));z.writestr('xl/styles.xml',style_xml())
    return buf.getvalue()
class ReportLayout:
    """Local Noto Arabic font, Pango/HarfBuzz shaping, no rasterized text."""
    def __init__(self,pdf,text_,width,size,bold=False,rtl=True,right_align=False):
        self.pdf=pdf;L=pdf.L;self.ptr=L.pango_cairo_create_layout(pdf.cr);self.lines=[]
        require(self.ptr,'ساخت متن PDF ناموفق بود.')
        try:
            desc=L.pango_font_description_from_string(('Noto Sans Arabic'+(' Bold' if bold else '')).encode())
            L.pango_font_description_set_absolute_size(desc,size*de.PANGO_SCALE)
            L.pango_layout_set_font_description(self.ptr,desc);L.pango_font_description_free(desc)
            L.pango_context_set_base_dir(L.pango_layout_get_context(self.ptr),1 if rtl else 0)
            L.pango_layout_set_auto_dir(self.ptr,0);L.pango_layout_set_alignment(self.ptr,2 if rtl or right_align else 0)
            L.pango_layout_set_width(self.ptr,max(1,int(width*de.PANGO_SCALE)));L.pango_layout_set_wrap(self.ptr,2)
            L.pango_layout_set_spacing(self.ptr,int(1.5*de.PANGO_SCALE))
            raw=text_.encode('utf-8');L.pango_layout_set_text(self.ptr,raw,len(raw))
            it=L.pango_layout_get_iter(self.ptr)
            try:
                while True:
                    line=L.pango_layout_iter_get_line_readonly(it);r=de._Rect();L.pango_layout_iter_get_line_extents(it,None,C.byref(r));base=L.pango_layout_iter_get_baseline(it)
                    self.lines.append((line,r.x/de.PANGO_SCALE,(base-r.y)/de.PANGO_SCALE,max(size+2,r.height/de.PANGO_SCALE+1.5)))
                    if not L.pango_layout_iter_next_line(it):break
            finally:L.pango_layout_iter_free(it)
        except Exception:self.close();raise
    def close(self):
        if self.ptr:self.pdf.L.g_object_unref(self.ptr);self.ptr=None
    def line(self,i,x,y):
        ptr,offset,ascent,_=self.lines[i];L=self.pdf.L;L.cairo_move_to(self.pdf.cr,x+offset,y+ascent);L.pango_cairo_show_layout_line(self.pdf.cr,ptr)

class ReportPDF(de._PDF):
    WIDTH=841.89;HEIGHT=595.28;LEFT=34;RIGHT=34;TOP=34;BOTTOM=48
    ACCENT=(.14,.42,.38);INK=(.11,.18,.17);SUBTLE=(.28,.38,.35);RULE=(.77,.84,.80)
    MAX_PAGES=400
    def __init__(self,title,generated):
        self.title=title;self.generated=generated;super().__init__()
    def label(self,s,x,y,w,size=10,bold=False,rtl=True,color=None):
        l=ReportLayout(self,s,w,size,bold,rtl)
        try:
            self.color(color or self.INK)
            if l.lines:l.line(0,x,y)
        finally:l.close()
    def footer(self):
        L=self.L;self.color(self.RULE);L.cairo_set_line_width(self.cr,.55);L.cairo_move_to(self.cr,self.LEFT,self.HEIGHT-35);L.cairo_line_to(self.cr,self.WIDTH-self.RIGHT,self.HEIGHT-35);L.cairo_stroke(self.cr)
        self.label('صفحه '+str(self.page)+' | تولید: '+jalali(self.generated)+' (تهران)',self.LEFT,self.HEIGHT-30,self.width,8.5,color=self.SUBTLE)
    def next_page(self):
        if self.page>=self.MAX_PAGES:raise ReportExportError('تعداد صفحات PDF بیش از حد مجاز است؛ گزارش را کوچک‌تر کنید یا Excel/CSV بگیرید.')
        self.footer();self.L.cairo_show_page(self.cr);self.page+=1;self.y=self.TOP
    def para(self,s,size=11,bold=False,color=None,gap=5):
        s=text(s)
        # Native allocation per layout bounded, no clipping or omitted content.
        for start in range(0,max(1,len(s)),8000):
            l=ReportLayout(self,s[start:start+8000],self.width,size,bold)
            try:
                for i,line in enumerate(l.lines):
                    h=line[3];self.ensure(h);self.color(color or self.INK);l.line(i,self.LEFT,self.y);self.y+=h
            finally:l.close()
        self.y+=gap
    def grid(self,headers,rows):
        n=len(headers);require(1<=n<=9,'عرض جدول PDF نامعتبر است.')
        # Reasonable column widths using bounded representative cell lengths.
        weights=[]
        for j,h in enumerate(headers):
            sample=[len(text(r[j])) for r in rows[:80]]
            weights.append(min(32,max(6,len(text(h)),max(sample,default=0))))
        minimum=45;space=self.width-minimum*n
        widths=[minimum+max(0,space)*v/sum(weights) for v in weights]
        pad=4
        def layouts(row,bold=False):
            ls=[]
            try:
                for j,v in enumerate(row):
                    value=text(v);stripped=value.strip()
                    # Preserve technical ASCII/identifier/date/numeric/JSON
                    # reading order, while keeping RTL column alignment.
                    rtl=not (stripped.startswith(('{','[')) or not any(ch.isalpha() and ('\u0600'<=ch<='\u06ff' or '\u0750'<=ch<='\u077f' or '\u08a0'<=ch<='\u08ff' or '\ufb50'<=ch<='\ufdff' or '\ufe70'<=ch<='\ufeff') for ch in value))
                    ls.append(ReportLayout(self,value,widths[j]-2*pad,9.5,bold,rtl=rtl,right_align=True))
                return ls
            except Exception:
                for l in ls:l.close()
                raise
        def heights(ls):
            return [max((l.lines[i][3] for l in ls if i<len(l.lines)),default=12) for i in range(max(len(l.lines) for l in ls))]
        def draw(ls,hs,start,stop,header,shade):
            h=sum(hs[start:stop])+pad*2;xx=self.WIDTH-self.RIGHT
            for j,l in enumerate(ls):
                xx-=widths[j];fill=(.88,.94,.92) if header else ((.97,.985,.978) if shade else (1,1,1))
                self.rect(xx,self.y,widths[j],h,fill,self.RULE);yy=self.y+pad
                for i in range(start,stop):
                    if i<len(l.lines):self.color(self.INK);l.line(i,xx+pad,yy)
                    yy+=hs[i]
            self.y+=h
        head=layouts(headers,True);hh=heights(head)
        require(sum(hh)+2*pad<110,'عنوان ستون PDF بیش از حد بزرگ است.')
        def row(ls,hs,is_header=False,shade=False):
            i=0
            while i<len(hs):
                if self.y+hs[i]+2*pad>self.end:
                    self.next_page()
                    if not is_header:draw(head,hh,0,len(hh),True,False)
                avail=self.end-self.y-2*pad;j=i;total=0
                while j<len(hs) and total+hs[j]<=avail:total+=hs[j];j+=1
                require(j>i,'ردیف PDF از صفحه بزرگ‌تر است.')
                draw(ls,hs,i,j,is_header,shade);i=j
        try:
            self.ensure(sum(hh)+2*pad+(28 if rows else 0))
            row(head,hh,True)
            for idx,r in enumerate(rows):
                ls=layouts(r)
                try:row(ls,heights(ls),False,idx%2==1)
                finally:
                    for l in ls:l.close()
        finally:
            for l in head:l.close()
        self.y+=8
    def chart(self,ch):
        # Keep chart heading, explanatory line and graphic together.
        self.ensure(244)
        self.para(ch['title'],14,True,self.ACCENT,7)
        self.para('نقاط نمودار با شماره ردیف جدول راهنما مشخص شده‌اند.',9,color=self.SUBTLE)
        w=self.width;h=180;self.ensure(h+10);left=self.LEFT;top=self.y;L=self.L
        palette=[(.17,.48,.43),(.29,.55,.72),(.81,.55,.25),(.61,.33,.54),(.40,.64,.40),(.63,.42,.30),(.37,.45,.67),(.75,.26,.34)]
        self.rect(left,top,w,h,(.97,.985,.978),self.RULE)
        values=[float(v) for _,v in ch['points']];n=len(values)
        if ch['type']=='pie':
            # Real vector sectors, legend table below (exact values).
            arc=L.cairo.cairo_arc;arc.restype=None;arc.argtypes=[C.c_void_p,C.c_double,C.c_double,C.c_double,C.c_double,C.c_double]
            close=L.cairo.cairo_close_path;close.restype=None;close.argtypes=[C.c_void_p]
            cx=left+w/2;cy=top+h/2;r=70;angle=-math.pi/2;total=sum(values)
            for i,val in enumerate(values):
                if not val:continue
                a2=angle+2*math.pi*val/total;self.color(palette[i%len(palette)]);L.cairo_move_to(self.cr,cx,cy);arc(self.cr,cx,cy,r,angle,a2);close(self.cr);L.cairo_fill(self.cr)
                if val/total>.035:
                    mid=(angle+a2)/2;self.label(str(i+1),cx+math.cos(mid)*46-10,cy+math.sin(mid)*46-7,20,9,True,False,(1,1,1))
                angle=a2
        else:
            lo=min(0,min(values));hi=max(0,max(values))
            if hi==lo:hi=lo+1
            x0=left+62;x1=left+w-18;y0=top+20;y1=top+h-32
            def pos(v):return y1-(v-lo)/(hi-lo)*(y1-y0)
            base=pos(0);self.color(self.RULE);L.cairo_set_line_width(self.cr,.7);L.cairo_move_to(self.cr,x0,base);L.cairo_line_to(self.cr,x1,base);L.cairo_stroke(self.cr)
            self.label(format(hi,'.6g'),left+5,y0-7,52,8,False,False,self.SUBTLE);self.label(format(lo,'.6g'),left+5,y1-7,52,8,False,False,self.SUBTLE)
            step=(x1-x0)/n;pts=[]
            for i,val in enumerate(values):
                cx=x0+(i+.5)*step;yy=pos(val);pts.append((cx,yy))
                if ch['type']=='bar':
                    width=min(40,step*.65);self.rect(cx-width/2,min(yy,base),width,max(.8,abs(yy-base)),palette[0],None)
                self.label(str(i+1),cx-9,y1+4,18,8,False,False,self.SUBTLE)
            if ch['type']=='line':
                self.color(palette[0]);L.cairo_set_line_width(self.cr,1.8)
                for i,(cx,yy) in enumerate(pts):
                    if i:L.cairo_line_to(self.cr,cx,yy)
                    else:L.cairo_move_to(self.cr,cx,yy)
                L.cairo_stroke(self.cr)
                for cx,yy in pts:self.rect(cx-2,yy-2,4,4,palette[0],None)
        self.y+=h+10
        self.grid(['ردیف',ch['label'],ch['value']],[[i+1,l,v] for i,(l,v) in enumerate(ch['points'])])
def pdf_bytes(p):
    require(len(p['data'])<=MAX_PDF_ROWS,'تعداد ردیف‌های PDF بیش از حد مجاز است.')
    pdf=ReportPDF(p['title'],p['generated'])
    try:
        pdf.para(p['title'],22,True,pdf.ACCENT,2)
        pdf.para('گزارش سیمبا | زمان تولید: '+jalali(p['generated'])+' به وقت تهران',10,color=pdf.SUBTLE,gap=8)
        pdf.grid(['موضوع','مقدار'],p['metadata'])
        if p['metrics']:
            pdf.ensure(70)
            pdf.para('شاخص‌ها',15,True,pdf.ACCENT)
            pdf.grid(METRIC_HEADERS,p['metrics'])
        if p['chart']:pdf.chart(p['chart'])
        pdf.ensure(70)
        pdf.para('جدول داده‌های گزارش',15,True,pdf.ACCENT)
        if not p['data']:pdf.para('ردیفی با فیلترهای انتخابی یافت نشد.',color=pdf.SUBTLE)
        n=len(p['headers'])
        # Wide reports use column bands; row index uniquely pairs all fields.
        for start in range(0,n,8):
            stop=min(start+8,n)
            if n>8:
                pdf.ensure(70)
                pdf.para(f'ستون‌های {start+1} تا {stop} از {n}؛ شماره ردیف مشترک در همه بخش‌ها',10,color=pdf.SUBTLE)
            pdf.grid(['ردیف']+p['headers'][start:stop],[[i+1]+r[start:stop] for i,r in enumerate(p['data'])])
        return pdf.finish()
    finally:pdf.close()
def export_report(result,kind,*,filters=None,title=None,generated_at=None,chart=None):
    """Bytes only. Caller authenticates, applies export ACL/filters in one
    query snapshot and passes authorized complete result plus actual spec."""
    k=normalize_kind(kind);p=prepare(result,filters,title,generated_at,chart)
    try:out={'csv':csv_bytes,'xlsx':xlsx_bytes,'pdf':pdf_bytes}[k](p)
    except de.DocumentExportError as e:raise ReportExportError('تولید PDF گزارش ناموفق بود؛ Excel یا CSV را امتحان کنید.') from e
    require(len(out)<=MAX_OUTPUT,'حجم خروجی بیش از حد مجاز است؛ گزارش را کوچک‌تر کنید.')
    return out
def export_info(result,kind,*,filters=None,title=None,generated_at=None,chart=None):
    k=normalize_kind(kind);p=prepare(result,filters,title,generated_at,chart)
    return dict(content_type=CONTENT_TYPES[k],filename=export_name(p['title'],k),generated_at=p['generated'].isoformat(),rows=len(p['data']),chart=bool(p['chart']),chart_note=p['chart_note'])
