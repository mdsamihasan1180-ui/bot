"""Shared types, parsing and formatting helpers for all tools."""
from __future__ import annotations

import html
import math
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
MAX_TEXT = 100_000


class ToolError(Exception):
    """A validation error shown to the user in their language."""

    def __init__(self, bn: str, en: str):
        super().__init__(en)
        self.bn, self.en = bn, en

    def message(self, lang: str) -> str:
        return self.bn if lang == "bn" else self.en


@dataclass
class Result:
    text: str = ""
    filename: str | None = None
    data: bytes | None = None
    is_photo: bool = False


def L(v: dict, bn: str, en: str) -> str:
    return bn if v.get("_lang") == "bn" else en


def esc(s) -> str:
    return html.escape(str(s), quote=False)


def code(s) -> str:
    """Monospace block; long output becomes a downloadable file."""
    s = str(s)
    return f"<pre>{esc(s)}</pre>"


def output(s: str, filename: str = "result.txt") -> Result:
    if len(s) > 3000:
        return Result("📄", filename, s.encode("utf-8"))
    return Result(code(s))


def num(s, lo: float | None = None, hi: float | None = None, positive: bool = False) -> float:
    try:
        x = float(str(s).translate(BN_DIGITS).replace(",", "").strip())
    except ValueError:
        raise ToolError("সঠিক সংখ্যা লিখুন।", "Enter a valid number.")
    if not math.isfinite(x) or abs(x) > 1e15:
        raise ToolError("সংখ্যাটি সীমার বাইরে।", "Number is out of range.")
    if positive and x <= 0:
        raise ToolError("সংখ্যাটি শূন্যের বেশি হতে হবে।", "The number must be greater than zero.")
    if (lo is not None and x < lo) or (hi is not None and x > hi):
        a = "-∞" if lo is None else fmt(lo)
        b = "∞" if hi is None else fmt(hi)
        raise ToolError(f"মান {a} থেকে {b} এর মধ্যে হতে হবে।", f"Value must be between {a} and {b}.")
    return x


def integer(s, lo: int | None = None, hi: int | None = None) -> int:
    x = num(s, lo, hi)
    if x != int(x):
        raise ToolError("পূর্ণ সংখ্যা লিখুন।", "Enter a whole number.")
    return int(x)


def numbers(s: str, minimum: int = 1) -> list[float]:
    parts = str(s).translate(BN_DIGITS).replace(",", " ").split()
    if not minimum <= len(parts) <= 1000:
        raise ToolError(f"কমপক্ষে {minimum}টি (সর্বোচ্চ ১০০০টি) সংখ্যা দিন।",
                        f"Provide at least {minimum} (at most 1000) numbers.")
    return [num(p) for p in parts]


def fmt(x: float, places: int = 6) -> str:
    if isinstance(x, int):
        return str(x)
    if x and (abs(x) >= 1e15 or abs(x) < 10 ** -places):
        return f"{x:.6g}"
    s = f"{x:.{places}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def money(x: float) -> str:
    return f"{x:,.2f}"


def parse_date(s: str) -> date:
    s = str(s).translate(BN_DIGITS).strip()
    for f in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            d = datetime.strptime(s, f).date()
        except ValueError:
            continue
        if 1 <= d.year <= 9998:
            return d
    raise ToolError("তারিখ YYYY-MM-DD বা DD/MM/YYYY ফরম্যাটে দিন।", "Use YYYY-MM-DD or DD/MM/YYYY.")


def parse_datetime(s: str) -> datetime:
    s = str(s).translate(BN_DIGITS).strip()
    parts = s.split()
    d = parse_date(parts[0] if parts else "")
    h = m = 0
    if len(parts) > 1:
        h, m = divmod(parse_clock(parts[1]), 60)
    return datetime(d.year, d.month, d.day, h, m)


def parse_clock(s: str) -> int:
    """'HH:MM' (24h) -> minutes after midnight."""
    try:
        t = datetime.strptime(str(s).translate(BN_DIGITS).strip(), "%H:%M")
    except ValueError:
        raise ToolError("সময় ২৪-ঘণ্টা HH:MM ফরম্যাটে দিন।", "Use 24-hour HH:MM time.")
    return t.hour * 60 + t.minute


def now(v: dict) -> datetime:
    return datetime.now(ZoneInfo(v.get("_tz", "Asia/Dhaka")))


def today(v: dict) -> date:
    return now(v).date()


def lines(s: str) -> list[str]:
    return s.replace("\r\n", "\n").replace("\r", "\n").split("\n")
