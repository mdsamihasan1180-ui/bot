"""Tools 51-60: developer tools."""
import base64
import binascii
import hashlib
import html
import json
import urllib.parse
import uuid

from .common import L, Result, ToolError, integer, output


def load_json(text: str):
    try:
        return json.loads(text.lstrip("\ufeff"))
    except json.JSONDecodeError as e:
        raise ToolError(f"ভুল JSON: লাইন {e.lineno}, কলাম {e.colno}: {e.msg}",
                        f"Invalid JSON: line {e.lineno}, column {e.colno}: {e.msg}")
    except (RecursionError, ValueError):
        raise ToolError("JSON খুব গভীর বা বড়।", "JSON is too deeply nested or large.")


def json_format(v):
    data = load_json(v["text"])
    indent = None if v["mode"] == "min" else int(v["mode"])
    sep = (",", ":") if indent is None else None
    try:
        return output(json.dumps(data, ensure_ascii=False, indent=indent, separators=sep), "formatted.json")
    except RecursionError:
        raise ToolError("JSON খুব গভীর।", "JSON is too deeply nested.")


def json_validate(v):
    data = load_json(v["text"])
    kind = {dict: "object", list: "array", str: "string", bool: "boolean", type(None): "null"}.get(type(data), "number")
    size = f", {len(data)} items" if isinstance(data, (dict, list)) else ""
    return Result("✅ " + L(v, "বৈধ JSON", "Valid JSON") + f" ({kind}{size})")


def base64_encode(v):
    return output(base64.b64encode(v["text"].encode()).decode())


def base64_decode(v):
    s = "".join(v["text"].split()).replace("-", "+").replace("_", "/")
    try:
        raw = base64.b64decode(s + "=" * (-len(s) % 4), validate=True)
    except (binascii.Error, ValueError):
        raise ToolError("ভুল Base64 লেখা।", "Invalid Base64.")
    try:
        return output(raw.decode("utf-8"))
    except UnicodeDecodeError:
        return Result(L(v, "বাইনারি ডেটা:", "Binary data:"), "decoded.bin", raw)


def url_encode(v):
    return output(urllib.parse.quote(v["text"], safe=""))


def url_decode(v):
    try:
        return output(urllib.parse.unquote(v["text"], errors="strict"))
    except UnicodeDecodeError:
        raise ToolError("ডিকোড করা যায়নি (UTF-8 নয়)।", "Cannot decode (not UTF-8).")


def html_encode(v):
    return output(html.escape(v["text"], quote=True))


def html_decode(v):
    return output(html.unescape(v["text"]))


def md5_hash(v):
    d = hashlib.md5(v["text"].encode(), usedforsecurity=False).hexdigest()
    return Result(f"MD5: <code>{d}</code>\n" + L(v, "⚠️ পাসওয়ার্ড বা নিরাপত্তার কাজে MD5 ব্যবহার করবেন না।",
                                                "⚠️ Do not use MD5 for passwords or security."))


def uuid_gen(v):
    n = integer(v["count"], 1, 50)
    return output("\n".join(str(uuid.uuid4()) for _ in range(n)))
