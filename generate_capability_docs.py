"""Generate the searchable Persian operational reference from the validated manifest.
This is source documentation, never an authorization list or runtime user data.
Run --check after every release; generation is deterministic and offline.
"""
import argparse,json
from pathlib import Path
import product_capabilities as pc
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT/'CAPABILITIES_FA.md'
def code(x):
    return '`'+str(x).replace('`','')+'`'
def items(xs):
    return '، '.join(code(x) for x in xs) if xs else 'ندارد'
def render():
    m=pc.manifest();tools={x['command']:x for x in m['tool_inventory']}
    out=[f"# راهنمای عملیاتی سیمبا | نسخه {m['release']}",'', 'این راهنما به‌صورت خودکار از دانش محصول و رجیستری معتبر همان نسخه تولید می‌شود. هیچ داده عملیاتی یا شناسه واقعی کاربر در آن نیست. نام مسیرها فقط مسیرهای شناخته‌شده سامانه است؛ وجود مسیر یا ابزار به معنای مجوز استفاده نیست. مجوز و محدوده موجودیت در سرور و هنگام هر درخواست بررسی می‌شود.', '', '## راهنمای جست‌وجو', 'برای هر ماژول، نام فارسی، کلیدواژه، کاربرد، شیوه استفاده، نمونه پرسش، مسیرهای سامانه، نقش‌های قابل مشاهده و ابزارهای واقعی دستیار فهرست شده‌اند. واژه‌های فنی ابزارها دقیقاً مطابق رجیستری هستند.', '']
    for f in m['features']:
        a=f['assistant']
        out += [f"## {f['title']} ({f['id']})",f"**جست‌وجو:** {', '.join(f['keywords'])}",f"**کاربرد:** {f['description']}",f"**روش استفاده:** {f['use']}",f"**نمونه پرسش:** {' | '.join(f['examples'])}",f"**صفحه/مسیر:** {items(f['pages'])} / {items(f['routes'])}",f"**نقش‌های قابل مشاهده:** {items(f['visible_roles'])}",f"**نقش‌های بالقوه ویرایش رابط:** {items(f['ui_write_roles'])} (محدوده واقعی در سرور)",f"**ابزار خواندنی:** {items(a['read_tools'])}",f"**ابزار پیشنهادی پس از تأیید:** {items(a['proposal_tools'])}",f"**محدودیت:** {a['limitations']}",'']
    out += ['## قرارداد واقعی ابزارهای ساختاریافته',f"تعداد: {len(tools)} ابزار؛ {sum(t['read_only'] for t in tools.values())} خواندنی و {sum(not t['read_only'] for t in tools.values())} فقط پیشنهاد تغییر. تغییر واقعی نیازمند تأیید انسانی، بررسی شناسه و مجوز مؤثر است. نمونه‌های پارامتر زیر قالب هستند و داده واقعی محسوب نمی‌شوند.",'']
    for name,t in tools.items():
        out += [f"### {name}",f"**هدف:** {t['description']}",f"**نوع:** {'خواندن مجاز' if t['read_only'] else 'پیشنهاد تغییر؛ تأیید الزامی'}",f"**الزامی:** {items(t['required'])}",f"**اختیاری:** {items(t['optional'])}"]
        for k,prop in t['schema']['properties'].items():
            schema=json.dumps(prop,ensure_ascii=False,separators=(',',':'),sort_keys=True)
            out.append(f"- {code(k)}: {code(schema)}")
        out += [f"**قالب:** {code(json.dumps({'command':name,'arguments':{k:'<مقدار معتبر مطابق نوع>' for k in t['required']}},ensure_ascii=False,separators=(',',':')))}",'']
    out += ['## مسیریاب، بازیابی دانش و حافظه','- متن فارسی و متن تبدیل‌شده صوت برای علامت‌های نوع درخواست و موضوع با وزن و فاصله امتیاز بررسی می‌شود. امتیازها احتمال آماری نیستند. مسیریاب در ابهام مسیر قطعی تحمیل نمی‌کند.','- دانش محصول از همین manifest معتبر و ابزارهای واقعی بازیابی می‌شود. تنها حوزه و قابلیت‌های قابل مشاهده نقش جاری، نه رکوردهای عملیاتی دیگران، به عنوان سرنخ به مدل محلی داده می‌شود.','- حافظه گفتگو محدود به کاربر و سیاست دسترسی/بازه زمانی اوست؛ چند نوبت مرتبط نگه داشته می‌شود. جست‌وجوی واقعی داده فقط از مسیر مجاز read/RAG و با کنترل دوباره دسترسی است.','- فهم دستور و ثبت پیش‌نویس به معنای تغییر داده نیست؛ تأیید جداگانه و مجوز قطعی لازم است. در بازیابی عمومی محدود، فقط موضوع عمومی بازبینی‌شده به سرویس بیرونی ارسال می‌شود. دسترسی با انتخاب مالک و کاربر فعال می‌شود و منابع فقط برای پاسخ همان حساب قابل بازیابی هستند.','', '## منبع و کنترل نسخه','منبع: `product_capabilities.json` و `ai_tools.catalog()`؛ اعتبارسنجی: `python3 -B product_capabilities.py --check-release <نسخه>`؛ تولید مجدد: `python3 -B generate_capability_docs.py`؛ بررسی عدم انحراف: `python3 -B generate_capability_docs.py --check`.','']
    return '\n'.join(out)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args();text=render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text()!=text:raise SystemExit('capability reference stale')
        print('CAPABILITY_DOC_GATE_PASS',pc.manifest()['release'],len(pc.manifest()['features']),len(pc.manifest()['tool_inventory']))
    else:OUTPUT.write_text(text,encoding='utf-8')
