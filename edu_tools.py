"""Tools 81-90: education."""
import re
from decimal import Decimal, InvalidOperation

from .common import BN_DIGITS, L, Result, ToolError, code, esc, fmt, integer, num

BN99 = ("শূন্য এক দুই তিন চার পাঁচ ছয় সাত আট নয় দশ এগারো বারো তেরো চৌদ্দ পনেরো ষোলো সতেরো আঠারো উনিশ "
        "বিশ একুশ বাইশ তেইশ চব্বিশ পঁচিশ ছাব্বিশ সাতাশ আটাশ ঊনত্রিশ ত্রিশ একত্রিশ বত্রিশ তেত্রিশ চৌত্রিশ পঁয়ত্রিশ ছত্রিশ সাঁইত্রিশ আটত্রিশ ঊনচল্লিশ "
        "চল্লিশ একচল্লিশ বিয়াল্লিশ তেতাল্লিশ চুয়াল্লিশ পঁয়তাল্লিশ ছেচল্লিশ সাতচল্লিশ আটচল্লিশ ঊনপঞ্চাশ পঞ্চাশ একান্ন বায়ান্ন তিপ্পান্ন চুয়ান্ন পঞ্চান্ন ছাপ্পান্ন সাতান্ন আটান্ন ঊনষাট "
        "ষাট একষট্টি বাষট্টি তেষট্টি চৌষট্টি পঁয়ষট্টি ছেষট্টি সাতষট্টি আটষট্টি ঊনসত্তর সত্তর একাত্তর বাহাত্তর তিয়াত্তর চুয়াত্তর পঁচাত্তর ছিয়াত্তর সাতাত্তর আটাত্তর ঊনআশি "
        "আশি একাশি বিরাশি তিরাশি চুরাশি পঁচাশি ছিয়াশি সাতাশি আটাশি ঊননব্বই নব্বই একানব্বই বিরানব্বই তিরানব্বই চুরানব্বই পঁচানব্বই ছিয়ানব্বই সাতানব্বই আটানব্বই নিরানব্বই").split()
EN20 = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
        "fifteen sixteen seventeen eighteen nineteen").split()
TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split()


def words_bn(n: int) -> str:
    if n < 100:
        return BN99[n]
    out = []
    for size, name in ((10 ** 7, "কোটি"), (10 ** 5, "লক্ষ"), (1000, "হাজার"), (100, "শত")):
        if n >= size:
            q, n = divmod(n, size)
            out.append(f"{words_bn(q)} {name}")
    if n:
        out.append(BN99[n])
    return " ".join(out)


def words_en(n: int) -> str:
    if n < 20:
        return EN20[n]
    if n < 100:
        return TENS[n // 10] + (f"-{EN20[n % 10]}" if n % 10 else "")
    for size, name in ((10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"),
                       (1000, "thousand"), (100, "hundred")):
        if n >= size:
            q, r = divmod(n, size)
            return f"{words_en(q)} {name}" + (f" {words_en(r)}" if r else "")


def _rows(text: str, cols: int, hint_bn: str, hint_en: str):
    rows = [ln.split() for ln in text.translate(BN_DIGITS).split("\n") if ln.strip()]
    if not rows or len(rows) > 100 or any(len(r) != cols for r in rows):
        raise ToolError(f"প্রতি লাইনে: {hint_bn}", f"Each line: {hint_en}")
    return rows


def gpa(v):
    """One semester: grade point and credit per course."""
    rows = _rows(v["courses"], 2, "গ্রেড_পয়েন্ট ক্রেডিট", "grade_point credit")
    scale = num(v["scale"], 4, 5)
    pts = [(num(g, 0, scale), num(c, 0, 30, positive=True)) for g, c in rows]
    total = sum(c for _, c in pts)
    return Result(f"GPA: <b>{sum(g * c for g, c in pts) / total:.2f}</b> / {scale:g}\n"
                  f"{L(v, 'মোট ক্রেডিট', 'Total credits')}: {fmt(total)}")


def cgpa(v):
    """Across semesters: semester GPA weighted by semester credits."""
    rows = _rows(v["semesters"], 2, "সেমিস্টার_GPA ক্রেডিট", "semester_GPA credits")
    pts = [(num(g, 0, 5), num(c, 0, 100, positive=True)) for g, c in rows]
    total = sum(c for _, c in pts)
    return Result(f"CGPA: <b>{sum(g * c for g, c in pts) / total:.2f}</b>\n"
                  f"{L(v, 'সেমিস্টার', 'Semesters')}: {len(pts)}, {L(v, 'ক্রেডিট', 'credits')}: {fmt(total)}")


def exam_percentage(v):
    rows = _rows(v["marks"], 2, "প্রাপ্ত মোট", "obtained total")
    pairs = []
    for o, t in rows:
        t = num(t, 0, 10000, positive=True)
        pairs.append((num(o, 0, t), t))
    o, t = sum(a for a, _ in pairs), sum(b for _, b in pairs)
    return Result(f"{fmt(o)} / {fmt(t)} = <b>{o / t * 100:.2f}%</b>")


def grade(v):
    """Bangladesh SSC/HSC style letter grade from a mark out of 100."""
    m = num(v["marks"], 0, 100)
    for low, g, p in ((80, "A+", 5), (70, "A", 4), (60, "A-", 3.5), (50, "B", 3), (40, "C", 2), (33, "D", 1), (0, "F", 0)):
        if m >= low:
            return Result(f"Grade: <b>{g}</b>\nGrade point: {p}\n" + L(v, "(বাংলাদেশ SSC/HSC স্কেল)", "(Bangladesh SSC/HSC scale)"))


def multiplication_table(v):
    n, upto = integer(v["n"], -100000, 100000), integer(v["upto"], 1, 50)
    return Result(code("\n".join(f"{n} × {i} = {n * i}" for i in range(1, upto + 1))))


def number_to_words(v):
    n = integer(v["n"], -999_999_999_999, 999_999_999_999)
    neg = n < 0
    n = abs(n)
    return Result(f"🇧🇩 {'ঋণাত্মক ' if neg else ''}{words_bn(n)}\n🇬🇧 {'minus ' if neg else ''}{words_en(n)}")


ROMAN = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"),
         (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))


def to_roman(n: int) -> str:
    out = ""
    for val, sym in ROMAN:
        q, n = divmod(n, val)
        out += sym * q
    return out


def roman(v):
    s = v["value"].translate(BN_DIGITS).strip().upper()
    if s.isdigit():
        return Result(f"<b>{to_roman(integer(s, 1, 3999))}</b>")
    if not re.fullmatch(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s) or not s:
        raise ToolError("সঠিক রোমান সংখ্যা বা ১–৩৯৯৯ দিন।", "Enter a valid numeral or 1-3999.")
    total, i = 0, 0
    for val, sym in ROMAN:
        while s.startswith(sym, i):
            total += val
            i += len(sym)
    return Result(f"<b>{total}</b>")


def binary(v):
    s = v["value"].translate(BN_DIGITS).strip().replace(" ", "")
    limit = 10 ** 18
    if v["mode"] == "bin2dec":
        if not re.fullmatch(r"[01]{1,64}", s):
            raise ToolError("শুধু ০ ও ১ (সর্বোচ্চ ৬৪ বিট)।", "Only 0 and 1 (up to 64 bits).")
        return Result(f"Decimal: <code>{int(s, 2)}</code>")
    if not re.fullmatch(r"\d{1,19}", s) or int(s) > limit:
        raise ToolError("০ বা ধনাত্মক পূর্ণ সংখ্যা দিন।", "Enter a non-negative integer.")
    return Result(f"Binary: <code>{int(s):b}</code>\nOctal: <code>{int(s):o}</code>")


def dec_hex(v):
    s = v["value"].translate(BN_DIGITS).strip()
    if v["mode"] == "hex2dec":
        if not re.fullmatch(r"(0[xX])?[0-9a-fA-F]{1,16}", s):
            raise ToolError("সঠিক Hex দিন।", "Enter valid hex.")
        return Result(f"Decimal: <code>{int(s, 16)}</code>")
    if not re.fullmatch(r"\d{1,19}", s):
        raise ToolError("০ বা ধনাত্মক পূর্ণ সংখ্যা দিন।", "Enter a non-negative integer.")
    return Result(f"Hex: <code>0x{int(s):X}</code>")


def scientific_notation(v):
    s = v["value"].translate(BN_DIGITS).replace(",", "").replace("×10^", "e").replace("x10^", "e").strip()
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise ToolError("সঠিক সংখ্যা দিন।", "Enter a valid number.")
    if len(s) > 60 or not d.is_finite() or (d and abs(d.adjusted()) > 300):
        raise ToolError("সংখ্যাটি সীমার বাইরে।", "Number out of range.")
    mant, exp = f"{d:E}".split("E")
    if "." in mant:
        mant = mant.rstrip("0").rstrip(".")
    return Result(f"{esc(mant)} × 10^{int(exp) if d else 0}\nE: <code>{mant}E{int(exp) if d else 0}</code>\n"
                  f"{L(v, 'সাধারণ', 'Plain')}: <code>{d:f}</code>")
