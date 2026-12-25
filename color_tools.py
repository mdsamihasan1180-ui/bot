"""Tools 71-80: color and design."""
import colorsys
import io
import re

from .common import BN_DIGITS, L, Result, ToolError, code, num

HEX_RE = re.compile(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})")


def parse_hex(s: str) -> tuple[int, int, int]:
    m = HEX_RE.fullmatch(s.strip())
    if not m:
        raise ToolError("HEX রঙ দিন, যেমন #1E90FF", "Enter a HEX color, e.g. #1E90FF")
    h = m[1]
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(round(c) for c in rgb)


def swatch(colors: list[str], text: str) -> Result:
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return Result(text)
    img = Image.new("RGB", (120 * len(colors), 160))
    draw = ImageDraw.Draw(img)
    for i, c in enumerate(colors):
        draw.rectangle([i * 120, 0, i * 120 + 119, 159], fill=c)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Result(text, "color.png", buf.getvalue(), is_photo=True)


def _hsl(rgb):
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    return round(h * 360) % 360, round(s * 100), round(l * 100)


def _from_hsl(h, s, l):
    return to_hex([c * 255 for c in colorsys.hls_to_rgb((h % 360) / 360, l / 100, s / 100)])


def _rgb_input(s: str):
    p = re.findall(r"-?\d+(?:\.\d+)?", s.translate(BN_DIGITS))
    if len(p) != 3:
        raise ToolError("৩টি মান দিন, যেমন 30,144,255", "Give 3 values, e.g. 30,144,255")
    return tuple(int(num(x, 0, 255)) for x in p)


def hex_to_rgb(v):
    r, g, b = parse_hex(v["hex"])
    return swatch([to_hex((r, g, b))], f"<code>rgb({r}, {g}, {b})</code>")


def rgb_to_hex(v):
    h = to_hex(_rgb_input(v["rgb"]))
    return swatch([h], f"<code>{h}</code>")


def hsl_converter(v):
    """Accepts a HEX color or 'H,S,L'."""
    s = v["value"].strip()
    if HEX_RE.fullmatch(s):
        h, sat, lig = _hsl(parse_hex(s))
        return swatch([to_hex(parse_hex(s))], f"<code>hsl({h}, {sat}%, {lig}%)</code>")
    p = re.findall(r"\d+(?:\.\d+)?", s.translate(BN_DIGITS))
    if len(p) != 3:
        raise ToolError("HEX অথবা H,S,L দিন।", "Give HEX or H,S,L.")
    hx = _from_hsl(num(p[0], 0, 360), num(p[1], 0, 100), num(p[2], 0, 100))
    r, g, b = parse_hex(hx)
    return swatch([hx], f"<code>{hx}</code>\n<code>rgb({r}, {g}, {b})</code>")


def color_mixer(v):
    a, b = parse_hex(v["a"]), parse_hex(v["b"])
    w = num(v["weight"], 0, 100) / 100
    m = to_hex([x * w + y * (1 - w) for x, y in zip(a, b)])
    return swatch([to_hex(a), m, to_hex(b)], f"<code>{m}</code>")


def palette(v):
    h, s, l = _hsl(parse_hex(v["hex"]))
    kind = v["mode"]
    if kind == "analogous":
        cols = [_from_hsl(h + d, s, l) for d in (-60, -30, 0, 30, 60)]
    elif kind == "triadic":
        cols = [_from_hsl(h + d, s, l) for d in (0, 120, 240)]
    elif kind == "split":
        cols = [_from_hsl(h + d, s, l) for d in (0, 150, 210)]
    else:
        cols = [_from_hsl(h, s, x) for x in (20, 35, 50, 65, 80)]
    return swatch(cols, code("\n".join(cols)))


def css_gradient(v):
    a, b = to_hex(parse_hex(v["a"])), to_hex(parse_hex(v["b"]))
    deg = num(v["angle"], 0, 360)
    return Result(code(f"background: linear-gradient({deg:g}deg, {a}, {b});"))


def _luminance(rgb):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = map(ch, rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b) -> float:
    x, y = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (x + 0.05) / (y + 0.05)


def contrast(v):
    r = contrast_ratio(parse_hex(v["a"]), parse_hex(v["b"]))
    mark = lambda need: "✅" if r >= need else "❌"
    return Result(f"{L(v, 'অনুপাত', 'Ratio')}: <b>{int(r * 100) / 100}:1</b>\n"
                  f"AA normal (4.5) {mark(4.5)}\nAA large (3) {mark(3)}\nAAA normal (7) {mark(7)}")


def complementary(v):
    rgb = parse_hex(v["hex"])
    h, s, l = _hsl(rgb)
    c = _from_hsl(h + 180, s, l)
    return swatch([to_hex(rgb), c], f"{to_hex(rgb)} ↔ <code>{c}</code>")


def css_shadow(v):
    x, y = num(v["x"], -200, 200), num(v["y"], -200, 200)
    blur, spread = num(v["blur"], 0, 300), num(v["spread"], -100, 100)
    r, g, b = parse_hex(v["color"])
    a = num(v["alpha"], 0, 1)
    return Result(code(f"box-shadow: {x:g}px {y:g}px {blur:g}px {spread:g}px rgba({r}, {g}, {b}, {a:g});"))


def border_radius(v):
    p = v["values"].translate(BN_DIGITS).replace(",", " ").split()
    if len(p) not in (1, 2, 4):
        raise ToolError("১, ২ বা ৪টি মান দিন।", "Give 1, 2 or 4 values.")
    vals = " ".join(f"{num(x, 0, 1000):g}{v['unit']}" for x in p)
    return Result(code(f"border-radius: {vals};"))
