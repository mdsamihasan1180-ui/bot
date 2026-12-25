"""Tools 91-100: files and data. Uploads are processed in memory only."""
import csv
import io
import json
import re
import xml.parsers.expat
from collections import Counter
from xml.dom import minidom

import yaml

from .common import BN_DIGITS, L, Result, ToolError, output
from .dev_tools import load_json


def csv_to_json(v):
    text = v["data"].lstrip("\ufeff")
    try:
        try:
            dialect = csv.Sniffer().sniff(text[:2048], delimiters=",;\t|")
            delim = dialect.delimiter
        except csv.Error:
            delim = ","
        rows = [r for r in csv.reader(io.StringIO(text, newline=""), delimiter=delim) if r]
    except csv.Error as e:
        raise ToolError(f"ভুল CSV: {e}", f"Invalid CSV: {e}")
    if len(rows) < 2:
        raise ToolError("হেডার ও অন্তত একটি সারি দিন।", "Provide a header and at least one row.")
    head = rows[0]
    if len(set(head)) != len(head):
        raise ToolError("হেডারে একই নাম দুবার আছে।", "Duplicate column names in header.")
    if any(len(r) > len(head) for r in rows[1:]):
        raise ToolError("কোনো সারিতে হেডারের চেয়ে বেশি কলাম।", "A row has more columns than the header.")
    data = [dict(zip(head, r + [""] * (len(head) - len(r)))) for r in rows[1:]]
    body = json.dumps(data, ensure_ascii=False, indent=2)
    return Result(f"✅ {len(data)} rows", "data.json", body.encode())


def json_to_csv(v):
    data = load_json(v["data"])
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list) or not data or not all(isinstance(x, dict) for x in data):
        raise ToolError("object বা object-এর array দিন।", "Provide an object or array of objects.")
    head = list(dict.fromkeys(k for row in data for k in row))
    if not head or len(head) > 500:
        raise ToolError("কলাম সংখ্যা ১–৫০০ হতে হবে।", "Need 1-500 columns.")

    def cell(x):
        if isinstance(x, (dict, list, bool)) or x is None:
            return "" if x is None else json.dumps(x, ensure_ascii=False)
        if isinstance(x, str) and x[:1] in ("=", "+", "-", "@", "\t", "\r"):
            return "'" + x  # block spreadsheet formula injection
        return x

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([cell(k) for k in head])
    for row in data:
        w.writerow([cell(row.get(k)) for k in head])
    return Result(f"✅ {len(data)} rows", "data.csv", buf.getvalue().encode("utf-8-sig"))


def text_file(v):
    name = re.sub(r"[^\w\- ]+", "", v["name"]).strip()[:60] or "note"
    return Result("✅", f"{name}.txt", v["text"].encode("utf-8"))


def qr_code(v):
    try:
        import segno
    except ImportError:
        raise ToolError("সার্ভারে segno ইনস্টল নেই।", "segno is not installed on the server.")
    try:
        qr = segno.make(v["text"], micro=False)
    except (ValueError, OverflowError):
        raise ToolError("QR কোডের জন্য লেখাটি খুব বড়।", "Text is too long for a QR code.")
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=8, border=4)
    return Result("✅ QR", "qr.png", buf.getvalue(), is_photo=True)


def markdown_preview(v):
    import html

    import markdown
    safe = html.escape(v["data"], quote=False)  # raw HTML is shown, never executed
    safe = re.sub(r"(?m)^((?:\s*&gt;)+)", lambda m: m[1].replace("&gt;", ">"), safe)
    body = markdown.markdown(safe, extensions=["tables", "fenced_code", "sane_lists"])
    body = re.sub(r'(href|src)="(?!https?://|mailto:|#)[^"]*"', r'\1="#"', body)
    page = ("<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'; img-src https:\">"
            "<style>body{font:16px/1.6 sans-serif;max-width:720px;margin:auto;padding:16px}"
            "pre{background:#f4f4f4;padding:12px;overflow:auto}td,th{border:1px solid #ccc;padding:4px 8px}</style>" + body)
    return Result("✅", "preview.html", page.encode())


def _check_xml(text: str) -> bytes:
    raw = text.lstrip("\ufeff").strip().encode("utf-8")
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ToolError("নিরাপত্তার জন্য DOCTYPE/ENTITY অনুমোদিত নয়।", "DOCTYPE/ENTITY is not allowed for safety.")
    parser = xml.parsers.expat.ParserCreate()
    depth = [0]

    def start(*_):
        depth[0] += 1
        if depth[0] > 100:
            raise ToolError("XML খুব গভীর।", "XML is nested too deeply.")

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda *_: depth.__setitem__(0, depth[0] - 1)
    try:
        parser.Parse(raw, True)
    except xml.parsers.expat.ExpatError as e:
        raise ToolError(f"ভুল XML: লাইন {e.lineno}, কলাম {e.offset + 1}",
                        f"Invalid XML: line {e.lineno}, column {e.offset + 1}")
    return raw


def xml_format(v):
    dom = minidom.parseString(_check_xml(v["data"]))
    pretty = dom.toprettyxml(indent="  ")
    return output("\n".join(x for x in pretty.split("\n") if x.strip()), "formatted.xml")


def xml_validate(v):
    _check_xml(v["data"])
    return Result("✅ " + L(v, "XML সুগঠিত (well-formed)। স্কিমা যাচাই করা হয়নি।",
                            "Well-formed XML. No schema validation performed."))


class _NoAliasLoader(yaml.SafeLoader):
    """Reject aliases to prevent exponential expansion."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise yaml.YAMLError("aliases are not allowed")
        return super().compose_node(parent, index)


def yaml_to_json(v):
    try:
        data = yaml.load(v["data"], Loader=_NoAliasLoader)
        body = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    except (yaml.YAMLError, ValueError, TypeError, RecursionError) as e:
        raise ToolError(f"ভুল YAML: {str(e)[:200]}", f"Invalid YAML: {str(e)[:200]}")
    return output(body, "data.json")


def json_to_yaml(v):
    data = load_json(v["data"])
    try:
        return output(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), "data.yaml")
    except RecursionError:
        raise ToolError("ডেটা খুব গভীর।", "Data is nested too deeply.")


def text_analyzer(v):
    t = v["data"]
    words = re.findall(r"[^\W_]+(?:[\u0980-\u09ff]+[^\W_]*)*", t.translate(BN_DIGITS).lower())
    words = [w.strip(".,!?।;:\"'()[]{}<>") for w in t.lower().split()]
    words = [w for w in words if w]
    top = "\n".join(f"  {w[:30]} × {n}" for w, n in Counter(words).most_common(10))
    ls = t.splitlines()
    report = (f"Characters: {len(t)}\nWords: {len(words)}\nUnique words: {len(set(words))}\n"
              f"Lines: {len(ls)}\nBlank lines: {sum(not x.strip() for x in ls)}\n"
              f"Longest line: {max(map(len, ls), default=0)}\nTop words:\n{top}")
    return output(report, "analysis.txt")
