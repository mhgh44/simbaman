"""Dependency-free, bounded, inert CSV and XLSX workbook interchange.

Tables returned by read_table have a header, text/bool values, physical
source rows and per-cell issues. Formula cells are never evaluated.
No persistence occurs in this module.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import math
import posixpath
import re
import zipfile
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree as ET

MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_ZIP_BYTES = 64 * 1024 * 1024
MAX_XML_BYTES = 40 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLS = 200
MAX_CELLS = 250_000
MAX_TEXT = 32767
MAX_ISSUES = 5000

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
T = lambda name: "{%s}%s" % (NS, name)


class WorkbookIOError(ValueError):
    """Invalid or excessive interchange file, mapping or value."""


def _text(v):
    if v is None:
        return ""
    if isinstance(v, (dt.date, dt.datetime, dt.time)):
        return v.isoformat()
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (dict, list, tuple)):
        # structured fields are validated by the caller; retain valid JSON
        import json
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return str(v)


def _check_text(v):
    s = _text(v)
    if len(s) > MAX_TEXT:
        raise WorkbookIOError("cell text exceeds 32767 characters")
    if "\x00" in s:
        raise WorkbookIOError("NUL character in cell")
    return s


def _issues_append(issues, row, column, message):
    if len(issues) >= MAX_ISSUES:
        raise WorkbookIOError("too many invalid cells")
    issues.append({"row": row, "column": column, "message": str(message)[:300]})


def _rect(rows):
    if len(rows) > MAX_ROWS + 1:
        raise WorkbookIOError("too many rows")
    width = max((len(r) for r in rows), default=0)
    if width > MAX_COLS or width * len(rows) > MAX_CELLS:
        raise WorkbookIOError("table exceeds row/column/cell limit")
    return width


def _csv_read(data):
    try:
        text = data.decode("utf-8-sig", errors="strict")
    except UnicodeError as exc:
        raise WorkbookIOError("CSV must be UTF-8") from exc
    if "\x00" in text:
        raise WorkbookIOError("invalid CSV text")
    try:
        dialect = csv.Sniffer().sniff(text[:16384], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = []
    issues = []
    width = 0
    try:
        for i, row in enumerate(csv.reader(io.StringIO(text, newline=""), dialect, strict=True), 1):
            if i > MAX_ROWS + 1 or len(row) > MAX_COLS:
                raise WorkbookIOError("too many rows or columns")
            width = max(width, len(row))
            if width * i > MAX_CELLS:
                raise WorkbookIOError("too many cells")
            for j, val in enumerate(row, 1):
                if len(val) > MAX_TEXT:
                    _issues_append(issues, i, j, "cell text too long")
                    row[j-1] = None
            rows.append(row)
    except csv.Error as exc:
        raise WorkbookIOError("invalid CSV structure") from exc
    return rows, list(range(1, len(rows) + 1)), issues, ""


def _safe_zip(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except (OSError, zipfile.BadZipFile) as exc:
        raise WorkbookIOError("invalid XLSX ZIP") from exc
    try:
        infos = z.infolist()
        if len(infos) > 500:
            raise WorkbookIOError("too many XLSX archive entries")
        seen = set()
        size = 0
        for item in infos:
            name = item.filename
            if (name in seen or name.startswith("/") or "\\" in name
                    or any(p == ".." for p in name.split("/"))):
                raise WorkbookIOError("unsafe XLSX archive path")
            if item.flag_bits & 1:
                raise WorkbookIOError("encrypted XLSX not supported")
            size += item.file_size
            if size > MAX_ZIP_BYTES or item.file_size > MAX_XML_BYTES:
                raise WorkbookIOError("XLSX expanded archive too large")
            seen.add(name)
        return z
    except Exception:
        z.close()
        raise


def _xml(z, name):
    """Parse only bounded UTF-8 XML; no DTD or entities are allowed."""
    try:
        with z.open(name) as f:
            raw = f.read(MAX_XML_BYTES + 1)
    except (OSError, KeyError, RuntimeError, zipfile.BadZipFile) as exc:
        raise WorkbookIOError("missing or invalid XLSX XML: " + name) from exc
    if len(raw) > MAX_XML_BYTES:
        raise WorkbookIOError("XLSX XML too large")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError as exc:
        raise WorkbookIOError("XLSX XML must use UTF-8") from exc
    if "\x00" in text or re.search(r"<!\s*(DOCTYPE|ENTITY)\b", text, re.I):
        raise WorkbookIOError("unsafe XLSX XML DTD/entity")
    try:
        return ET.fromstring(text)
    except ET.ParseError as exc:
        raise WorkbookIOError("invalid XLSX XML") from exc


def _relationships(root, base):
    result = {}
    for rel in root.findall("{%s}Relationship" % PKG_REL):
        rid = rel.get("Id")
        target = rel.get("Target", "")
        if rel.get("TargetMode", "").lower() == "external":
            continue
        if not rid or rid in result or "\\" in target or ":" in target:
            raise WorkbookIOError("invalid XLSX relationship")
        path = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join(base, target))
        if path.startswith("../") or path in (".", "..") or path.startswith("/"):
            raise WorkbookIOError("unsafe XLSX relationship target")
        result[rid] = (path, rel.get("Type", ""))
    return result


def _shared_text(node):
    # Avoid accidental phonetic or unrelated extension contents.
    parts = [x.text or "" for x in node.findall(T("t"))]
    for run in node.findall(T("r")):
        parts.extend(x.text or "" for x in run.findall(T("t")))
    return "".join(parts)


def _style_info(z, path):
    if not path:
        return []
    root = _xml(z, path)
    custom = {}
    for n in root.findall(T("numFmts") + "/" + T("numFmt")):
        if n.get("numFmtId", "").isdigit():
            custom[int(n.get("numFmtId"))] = n.get("formatCode", "")
    styles = []
    for xf in root.findall(T("cellXfs") + "/" + T("xf")):
        value = xf.get("numFmtId", "0")
        styles.append((int(value) if value.isdigit() else 0, custom.get(int(value), "") if value.isdigit() else ""))
    return styles


def _date_style(fid, fmt):
    """Excel number format semantic class; ignore quoted literal tokens."""
    if fid in (14, 15, 16, 17) or fid in range(27, 37) or fid in range(50, 59):
        return "date"
    if fid == 22:
        return "datetime"
    if fid in (18, 19, 20, 21, 45, 47):
        return "time"
    if fid == 46:
        return "duration"
    if not fmt:
        return None
    fmt = fmt.lower().split(";", 1)[0]
    if re.search(r"\[(h+|m+|s+)\]", fmt):
        return "duration"
    fmt = re.sub(r'"[^"]*"|\\.|_.|\*.|\[[^]]*\]', "", fmt)
    date_chars = bool(re.search(r"[yd]", fmt))
    time_chars = bool(re.search(r"[hs]|am/pm", fmt))
    if date_chars and time_chars:
        return "datetime"
    if date_chars:
        return "date"
    if time_chars:
        return "time"
    # month-only formatting like mmm is still a date, not a duration.
    if "mmm" in fmt:
        return "date"
    return None


def _excel_serial(value, kind, is1904):
    if not value.is_finite() or abs(value) > Decimal(3000000):
        raise WorkbookIOError("invalid Excel date serial")
    if kind == "duration":
        seconds = int(round(value * 86400))
        sign = "-" if seconds < 0 else ""
        hours, remainder = divmod(abs(seconds), 3600)
        minutes, seconds = divmod(remainder, 60)
        return "%s%d:%02d:%02d" % (sign, hours, minutes, seconds)
    try:
        day_number = math.floor(value)
        microseconds = int(round((value - day_number) * 86400 * 1000000))
        if kind == "time":
            return (dt.datetime(2000, 1, 1) + dt.timedelta(microseconds=microseconds)).time().isoformat()
        if not is1904 and day_number == 60:
            # Excel's nonexistent Feb 29, 1900 cannot become a real date.
            raise WorkbookIOError("invalid Excel date: fictitious 1900-02-29")
        epoch = dt.datetime(1904, 1, 1) if is1904 else dt.datetime(1899, 12, 31)
        if not is1904 and day_number > 60:
            day_number -= 1
        d = epoch + dt.timedelta(days=day_number, microseconds=microseconds)
        return d.date().isoformat() if kind == "date" else d.isoformat()
    except (ValueError, OverflowError) as exc:
        if isinstance(exc, WorkbookIOError):
            raise
        raise WorkbookIOError("invalid Excel date serial") from exc


def _column(ref):
    m = re.fullmatch(r"([A-Z]{1,3})([1-9][0-9]{0,6})", ref)
    if not m:
        raise WorkbookIOError("invalid XLSX cell reference")
    c = 0
    for ch in m.group(1):
        c = c * 26 + ord(ch) - 64
    return c, int(m.group(2))


def _num(value, style, is1904):
    if len(value) > 80:
        raise WorkbookIOError("numeric cell too long")
    try:
        d = Decimal(value)
    except InvalidOperation as exc:
        raise WorkbookIOError("invalid numeric cell") from exc
    if not d.is_finite():
        raise WorkbookIOError("invalid numeric cell")
    fid, fmt = style
    kind = _date_style(fid, fmt)
    if kind:
        return _excel_serial(d, kind, is1904)
    if abs(d.adjusted()) > 300:
        raise WorkbookIOError("numeric cell out of range")
    if re.fullmatch(r"0{2,32}", fmt) and d == d.to_integral_value():
        return ("-" if d < 0 else "") + str(abs(int(d))).zfill(len(fmt))
    # Do not silently normalize regular identifiers as floating point.
    return format(d, "f")


def _xlsx_value(cell, shared, styles, is1904):
    if cell.find(T("f")) is not None:
        raise WorkbookIOError("formula cells are not imported; paste values instead")
    kind = cell.get("t", "n")
    v = cell.find(T("v"))
    raw = v.text or "" if v is not None else ""
    if kind == "inlineStr":
        node = cell.find(T("is"))
        return _shared_text(node) if node is not None else ""
    if kind == "s":
        if not raw.isdigit() or int(raw) >= len(shared):
            raise WorkbookIOError("invalid XLSX shared string reference")
        return shared[int(raw)]
    if not raw:
        return ""
    if kind == "e":
        raise WorkbookIOError("Excel cell contains an error")
    if kind == "b":
        if raw not in ("0", "1"):
            raise WorkbookIOError("invalid XLSX boolean")
        return raw == "1"
    if kind == "d":
        try:
            if "T" in raw:
                return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).isoformat()
            return dt.date.fromisoformat(raw).isoformat()
        except ValueError as exc:
            raise WorkbookIOError("invalid ISO date cell") from exc
    if kind in ("str",):
        return raw
    if kind != "n":
        raise WorkbookIOError("unsupported XLSX cell type")
    index = cell.get("s", "0")
    if not index.isdigit() or (styles and int(index) >= len(styles)) or (not styles and index != "0"):
        raise WorkbookIOError("invalid XLSX style reference")
    return _num(raw, styles[int(index)] if styles else (0, ""), is1904)



def _xlsx_read(data, sheet):
    z = _safe_zip(data)
    try:
        # Locate the workbook through the standard root relationship. Accept
        # only an internal officeDocument target (no remote retrieval).
        links = _relationships(_xml(z, "_rels/.rels"), "")
        workbooks = [p for p, typ in links.values() if typ.endswith("/officeDocument")]
        if len(workbooks) != 1:
            raise WorkbookIOError("XLSX workbook relationship is missing or ambiguous")
        workbook_path = workbooks[0]
        if not workbook_path.endswith(".xml"):
            raise WorkbookIOError("unsupported XLSX workbook format")
        wb = _xml(z, workbook_path)
        base = posixpath.dirname(workbook_path)
        relpath = posixpath.join(base, "_rels", posixpath.basename(workbook_path)+".rels")
        rel = _relationships(_xml(z, relpath), base)
        props = wb.find(T("workbookPr"))
        is1904 = props is not None and props.get("date1904", "").lower() in ("1", "true")
        sheets = []
        for sh in wb.findall(T("sheets") + "/" + T("sheet")):
            rid = sh.get("{%s}id" % REL_NS)
            match = rel.get(rid)
            if match and match[1].endswith("/worksheet"):
                sheets.append((sh.get("name", ""), match[0]))
        if not sheets:
            raise WorkbookIOError("XLSX has no worksheets")
        if sheet is None:
            selected = sheets[0]
        elif type(sheet) is int and 0 <= sheet < len(sheets):
            selected = sheets[sheet]
        elif isinstance(sheet, str):
            selected = next((s for s in sheets if s[0] == sheet), None)
            if selected is None:
                raise WorkbookIOError("worksheet name not found")
        else:
            raise WorkbookIOError("worksheet selection invalid")
        shared_path = next((p for p, typ in rel.values() if typ.endswith("/sharedStrings")), None)
        styles_path = next((p for p, typ in rel.values() if typ.endswith("/styles")), None)
        shared = []
        if shared_path:
            for si in _xml(z, shared_path).findall(T("si")):
                if len(shared) >= MAX_CELLS:
                    raise WorkbookIOError("too many shared strings")
                shared.append(_shared_text(si))
        styles = _style_info(z, styles_path)
        root = _xml(z, selected[1])
        rows = []
        row_numbers = []
        issues = []
        width = 0
        last_row = 0
        for rn in root.findall(T("sheetData") + "/" + T("row")):
            hint = rn.get("r", str(last_row + 1))
            if not hint.isdigit():
                raise WorkbookIOError("invalid XLSX row number")
            n = int(hint)
            if not last_row < n <= 1048576:
                raise WorkbookIOError("XLSX row numbers must increase")
            last_row = n
            row = []
            prior_col = 0
            for cell in rn.findall(T("c")):
                ref = cell.get("r")
                c, r = _column(ref) if ref else (prior_col+1, n)
                if r != n or c <= prior_col or c > MAX_COLS:
                    raise WorkbookIOError("XLSX cell coordinate is invalid or exceeds limits")
                prior_col = c
                try:
                    val = _xlsx_value(cell, shared, styles, is1904)
                    _check_text(val)
                except WorkbookIOError as exc:
                    val = None
                    _issues_append(issues, n, c, exc)
                row.extend([""] * (c-1-len(row)))
                row.append(val)
            # Ignore blank formatting-only rows, but never hide invalid cells.
            if not any(x != "" for x in row) and not any(i["row"] == n for i in issues):
                continue
            rows.append(row)
            row_numbers.append(n)
            width = max(width, len(row))
            if len(rows) > MAX_ROWS+1 or width*len(rows) > MAX_CELLS:
                raise WorkbookIOError("worksheet exceeds table limits")
        return rows, row_numbers, issues, selected[0]
    finally:
        z.close()


def read_table(data, kind, sheet=None):
    """Read CSV or an XLSX worksheet. Returned row/column diagnostics are 1-based.

    CSV uses UTF-8/UTF-8 BOM, preserving lexical values. XLSX string cells
    remain text, booleans are bool, numbers are decimal strings, date/time
    styles are decoded. Formula/error cells yield issues instead of values.
    """
    if not isinstance(data, (bytes, bytearray)) or not data or len(data) > MAX_INPUT_BYTES:
        raise WorkbookIOError("empty or oversized import file")
    kind = str(kind).casefold().lstrip(".")
    if kind == "csv":
        rows, nums, issues, name = _csv_read(bytes(data))
    elif kind == "xlsx":
        rows, nums, issues, name = _xlsx_read(bytes(data), sheet)
    else:
        raise WorkbookIOError("only CSV and XLSX are supported")
    if not rows:
        raise WorkbookIOError("no table header found")
    width = _rect(rows)
    if not width or not any(v not in ("", None) for v in rows[0]):
        raise WorkbookIOError("empty header row")
    headers = [_text(v) for v in rows[0]] + [""] * (width-len(rows[0]))
    values = [r + [""] * (width-len(r)) for r in rows[1:]]
    return {"headers": headers, "rows": values, "issues": issues, "sheet": name,
            "header_row": nums[0], "source_rows": nums[1:]}


def _fingerprint(row, keys):
    import json
    values = [row.get(k) for k in keys]
    # Do not let otherwise empty keys erroneously block independent rows.
    if any(v is None or v == "" or v == [] for v in values):
        return None
    return json.dumps(values, ensure_ascii=False, sort_keys=True, default=_text, separators=(",", ":"), allow_nan=False)


def preview_import(table, mapping, validate=None, existing=None, duplicate_keys=None,
                   duplicate_policy="error", ignore_unmapped=False):
    """Map source column indices (0-based) to stable field IDs (str).

    validate(field_id, value) returns normalized value or raises ValueError.
    Existing is an optional iterable of records keyed by the same field IDs.
    Duplicate key collisions are reported, skipped or allowed; no records are
    overwritten and no mutation takes place. Unknown nonempty source columns
    require an explicit ignore_unmapped=True acknowledgment.
    """
    if duplicate_policy not in ("error", "skip", "allow"):
        raise WorkbookIOError("invalid duplicate policy")
    headers = table["headers"]
    rows = table["rows"]
    _rect([headers, *rows])
    if not isinstance(mapping, dict) or not mapping:
        raise WorkbookIOError("explicit column mapping required")
    mapped = {}
    for c, f in mapping.items():
        if isinstance(c, str) and c.isdigit():
            c = int(c)
        if type(c) is not int or c < 0 or c >= len(headers) or c in mapped:
            raise WorkbookIOError("invalid source mapping")
        if not isinstance(f, str) or not f or len(f) > 128 or f in mapped.values():
            raise WorkbookIOError("invalid or duplicate destination mapping")
        mapped[c] = f
    keys = list(duplicate_keys or [])
    if len(set(keys)) != len(keys) or any(k not in mapped.values() for k in keys):
        raise WorkbookIOError("duplicate key is not a mapped field")
    source_rows = table.get("source_rows") or list(range(2, len(rows)+2))
    if len(source_rows) != len(rows):
        raise WorkbookIOError("invalid source row metadata")
    errors = list(table.get("issues", []))
    if len(errors) >= MAX_ISSUES:
        raise WorkbookIOError("too many invalid cells")
    invalid = {i["row"] for i in errors}
    header_invalid = table.get("header_row", 1) in invalid
    seen = set()
    if keys and duplicate_policy != "allow":
        for row in existing or []:
            fp = _fingerprint(row, keys)
            if fp is not None:
                seen.add(fp)
    accepted = []
    skipped = 0
    accepted_sources = []
    for rid, row in zip(source_rows, rows):
        if not any(v not in ("", None) for v in row) and rid not in invalid:
            skipped += 1
            continue
        if rid in invalid or header_invalid:
            continue
        out = {}
        before = len(errors)
        for c, value in enumerate(row):
            if c not in mapped:
                if not ignore_unmapped and value not in ("", None):
                    _issues_append(errors, rid, c+1, "unmapped source cell; map or explicitly ignore")
                continue
            f = mapped[c]
            try:
                out[f] = validate(f, value) if validate else value
            except (ValueError, TypeError) as exc:
                _issues_append(errors, rid, c+1, exc)
        if len(errors) != before:
            continue
        fp = _fingerprint(out, keys) if keys and duplicate_policy != "allow" else None
        if fp is not None and fp in seen:
            if duplicate_policy == "skip":
                skipped += 1
            else:
                first_key = next(c for c, f in mapped.items() if f == keys[0])
                _issues_append(errors, rid, first_key+1, "duplicate key")
            continue
        if fp is not None:
            seen.add(fp)
        accepted.append(out)
        accepted_sources.append(rid)
    return {"rows": accepted, "source_rows": accepted_sources, "errors": errors,
            "skipped": skipped, "accepted": len(accepted), "total": len(rows)}


def _csv_safe(v):
    s = _check_text(v)
    # Excel/LibreOffice may interpret dangerous text after whitespace/BOM.
    # Preserve plain negative/positive numeric literals (no functions).
    trimmed = s.lstrip(" \t\r\n\v\f\u00a0\ufeff")
    if s.startswith(("\t", "\r", "\n")) or (
            trimmed.startswith(("=", "+", "-", "@", "\uff1d", "\uff0b", "\uff0d", "\uff20"))
            and not re.fullmatch(r"[+-]?[0-9]+(?:[.][0-9]+)?", trimmed)):
        return "'" + s
    return s


def _csv_export(headers, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, dialect="excel", lineterminator="\r\n")
    writer.writerows([[_csv_safe(v) for v in headers]])
    for row in rows:
        writer.writerow([_csv_safe(v) for v in row])
    # BOM ensures Windows Excel reliably detects Persian UTF-8.
    return stream.getvalue().encode("utf-8-sig")


def _excel_col(c):
    name = ""
    while c:
        c, remainder = divmod(c-1, 26)
        name = chr(65+remainder) + name
    return name


def _xml_literal(val):
    s = _check_text(val)
    # XML 1.0 disallows most control characters and surrogate code points.
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]", s):
        raise WorkbookIOError("cell contains character not allowed in XLSX XML")
    return s


def _xml_cell(parent, ref, v):
    cell = ET.SubElement(parent, T("c"), {"r": ref})
    if type(v) is bool:
        cell.set("t", "b")
        ET.SubElement(cell, T("v")).text = "1" if v else "0"
    elif isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
        d = Decimal(str(v))
        if not d.is_finite() or abs(d.adjusted()) > 300:
            raise WorkbookIOError("numeric export cell out of range")
        cell.set("t", "n")
        ET.SubElement(cell, T("v")).text = format(d, "f")
    else:
        # Explicit inline strings are inert even if the value starts with '='.
        cell.set("t", "inlineStr")
        text = ET.SubElement(ET.SubElement(cell, T("is")), T("t"), {"{http://www.w3.org/XML/1998/namespace}space": "preserve"})
        text.text = _xml_literal(v)


def _xml_bytes(root):
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _relationships_xml(items):
    root = ET.Element("{%s}Relationships" % PKG_REL)
    for rid, kind, target in items:
        ET.SubElement(root, "{%s}Relationship" % PKG_REL,
                      Id=rid, Type=REL_NS+"/"+kind, Target=target)
    return _xml_bytes(root)


def _xlsx_export(headers, rows, sheet):
    if (not isinstance(sheet, str) or not sheet.strip() or len(sheet) > 31
            or re.search(r"[\[\]:*?/\\]", sheet) or sheet.startswith("'") or sheet.endswith("'")):
        raise WorkbookIOError("invalid Excel worksheet name")
    _xml_literal(sheet)
    root = ET.Element(T("worksheet"))
    sv = ET.SubElement(root, T("sheetViews"))
    ET.SubElement(sv, T("sheetView"), workbookViewId="0", rightToLeft="1")
    body = ET.SubElement(root, T("sheetData"))
    for rn, row in enumerate([headers, *rows], 1):
        r = ET.SubElement(body, T("row"), r=str(rn))
        for c, v in enumerate(row, 1):
            _xml_cell(r, _excel_col(c)+str(rn), v)
    wb = ET.Element(T("workbook"))
    views = ET.SubElement(wb, T("bookViews"))
    ET.SubElement(views, T("workbookView"))
    sheets = ET.SubElement(wb, T("sheets"))
    ET.SubElement(sheets, T("sheet"), {"name": sheet, "sheetId": "1", "{%s}id" % REL_NS: "rId1"})
    ct = ET.Element("{%s}Types" % CT)
    ET.SubElement(ct, "{%s}Default" % CT, Extension="rels", ContentType="application/vnd.openxmlformats-package.relationships+xml")
    ET.SubElement(ct, "{%s}Default" % CT, Extension="xml", ContentType="application/xml")
    ET.SubElement(ct, "{%s}Override" % CT, PartName="/xl/workbook.xml", ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml")
    ET.SubElement(ct, "{%s}Override" % CT, PartName="/xl/worksheets/sheet1.xml", ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _xml_bytes(ct))
        z.writestr("_rels/.rels", _relationships_xml([("rId1", "officeDocument", "xl/workbook.xml")]))
        z.writestr("xl/workbook.xml", _xml_bytes(wb))
        z.writestr("xl/_rels/workbook.xml.rels", _relationships_xml([("rId1", "worksheet", "worksheets/sheet1.xml")]))
        z.writestr("xl/worksheets/sheet1.xml", _xml_bytes(root))
    return buf.getvalue()


def export_table(headers, rows, kind="csv", sheet="کاربرگ"):
    """Export the caller's authorized visible view. The caller filters records.

    CSV is UTF-8 BOM with formula injection protection. XLSX uses inlineStr
    for textual values, so IDs (including leading zeros) and formulas remain
    literal. Dates and datetimes serialize as ISO strings.
    """
    headers = [_text(v) for v in headers]
    rows = [list(r) for r in rows]
    if not headers or any(len(r) != len(headers) for r in rows):
        raise WorkbookIOError("row width differs from headers")
    _rect([headers, *rows])
    kind = str(kind).casefold().lstrip(".")
    if kind == "csv":
        out = _csv_export(headers, rows)
    elif kind == "xlsx":
        out = _xlsx_export(headers, rows, sheet)
    else:
        raise WorkbookIOError("only CSV and XLSX are supported")
    if len(out) > MAX_INPUT_BYTES:
        raise WorkbookIOError("export too large")
    return out

