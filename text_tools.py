"""Tools 11-20: text and writing."""
import re
import unicodedata

from .common import L, Result, ToolError, integer, lines, output


def word_counter(v):
    t = v["text"]
    words = t.split()
    sentences = len([s for s in re.split(r"[.!?।]+", t) if s.strip()])
    paragraphs = len([p for p in re.split(r"\n\s*\n", t) if p.strip()])
    minutes = max(1, round(len(words) / 200)) if words else 0
    return Result(L(v, f"শব্দ: <b>{len(words)}</b>\nবাক্য: {sentences}\nঅনুচ্ছেদ: {paragraphs}\nপড়তে সময়: ~{minutes} মিনিট",
                    f"Words: <b>{len(words)}</b>\nSentences: {sentences}\nParagraphs: {paragraphs}\nReading time: ~{minutes} min"))


def character_counter(v):
    t = v["text"]
    spaces = sum(c.isspace() for c in t)
    letters = sum(unicodedata.category(c)[0] in "LM" for c in t)
    digits = sum(c.isdigit() for c in t)
    return Result(L(v, f"মোট অক্ষর (code point): <b>{len(t)}</b>\nস্পেস ছাড়া: {len(t) - spaces}\nবর্ণ ও কার: {letters}\nঅঙ্ক: {digits}\nUTF-8 বাইট: {len(t.encode())}",
                    f"Characters (code points): <b>{len(t)}</b>\nWithout spaces: {len(t) - spaces}\nLetters and marks: {letters}\nDigits: {digits}\nUTF-8 bytes: {len(t.encode())}"))


def case_converter(v):
    t, m = v["text"], v["mode"]
    if m == "upper":
        r = t.upper()
    elif m == "lower":
        r = t.lower()
    elif m == "title":
        r = re.sub(r"[A-Za-z]+(?:'[A-Za-z]+)?", lambda x: x[0].capitalize(), t)
    elif m == "sentence":
        r = re.sub(r"(^|[.!?]\s+)([a-z])", lambda x: x[1] + x[2].upper(), t.lower())
    else:
        r = t.swapcase()
    return output(r)


def remove_spaces(v):
    return output("\n".join(" ".join(x.split()) for x in lines(v["text"])).strip())


def dedupe_lines(v):
    return output("\n".join(dict.fromkeys(lines(v["text"]))))


def sort_lines(v):
    items = [x for x in lines(v["text"]) if x.strip()]
    mode = v["mode"]
    if mode == "num":
        def key(s):
            m = re.match(r"\s*-?\d+(\.\d+)?", s)
            return (0, float(m[0])) if m else (1, 0.0)
        items.sort(key=key)
    else:
        items.sort(key=str.casefold, reverse=mode == "za")
    return output("\n".join(items))


def _graphemes(s: str) -> list[str]:
    """Keep vowel signs and conjuncts with their base letter (works for Bangla)."""
    out: list[str] = []
    for c in s:
        if out and (unicodedata.category(c).startswith("M") or c in "\u200c\u200d"
                    or out[-1][-1] in "\u09cd\u200d"):
            out[-1] += c
        else:
            out.append(c)
    return out


def reverse_text(v):
    if v["mode"] == "words":
        return output("\n".join(" ".join(x.split()[::-1]) for x in lines(v["text"])))
    return output("".join(_graphemes(v["text"])[::-1]))


def slugify(v):
    t = unicodedata.normalize("NFKC", v["text"]).lower()
    cleaned = "".join(c if unicodedata.category(c)[0] in "LNM" else " " for c in t)
    slug = "-".join(cleaned.split())
    if not slug:
        raise ToolError("slug বানানোর মতো কোনো অক্ষর নেই।", "Nothing to build a slug from.")
    return output(slug)


def find_replace(v):
    if not v["find"]:
        raise ToolError("খোঁজার লেখা খালি হতে পারে না।", "Search text cannot be empty.")
    t = v["text"]
    n = t.count(v["find"])
    new = "" if v["replace"] == "-" else v["replace"]
    if len(t) + n * (len(new) - len(v["find"])) > 500_000:
        raise ToolError("ফলাফল খুব বড়।", "Result is too large.")
    r = output(t.replace(v["find"], new))
    r.text = L(v, f"বদলানো হয়েছে: {n}টি\n", f"Replacements: {n}\n") + r.text
    return r


def text_repeater(v):
    n = integer(v["times"], 1, 500)
    if len(v["text"]) * n > 100_000:
        raise ToolError("ফলাফল ১ লাখ অক্ষরের বেশি হবে।", "Result would exceed 100,000 characters.")
    return output("\n".join([v["text"]] * n))
