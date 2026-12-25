"""Tools 1-10: calculators and math."""
import ast
import math
import operator
from datetime import date
from functools import reduce

from .common import (BN_DIGITS, L, Result, ToolError, code, esc, fmt, money, num, numbers,
                     parse_date, today)

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}
_CONST = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _fact(x):
    if x != int(x) or not 0 <= x <= 170:
        raise ToolError("factorial শুধু ০–১৭০ পূর্ণ সংখ্যায়।", "factorial needs an integer 0-170.")
    return float(math.factorial(int(x)))


_FUNCS = {
    "sqrt": math.sqrt, "abs": abs, "round": round, "floor": math.floor, "ceil": math.ceil,
    "log": math.log, "log10": math.log10, "log2": math.log2, "ln": math.log, "exp": math.exp,
    "sin": lambda x: math.sin(math.radians(x)), "cos": lambda x: math.cos(math.radians(x)),
    "tan": lambda x: math.tan(math.radians(x)), "asin": lambda x: math.degrees(math.asin(x)),
    "acos": lambda x: math.degrees(math.acos(x)), "atan": lambda x: math.degrees(math.atan(x)),
    "factorial": _fact,
}


def safe_eval(expr: str, scientific: bool) -> float:
    """Evaluate arithmetic by walking the AST; never uses eval()."""
    expr = (expr.translate(BN_DIGITS).replace("×", "*").replace("÷", "/")
            .replace("−", "-").replace("^", "**").replace(",", " " if scientific else ""))
    if scientific:
        expr = expr.replace(" ", ",")  # allow log(100, 10)
        while ",," in expr:
            expr = expr.replace(",,", ",")
        for op in "+-*/%()":
            expr = expr.replace("," + op, op).replace(op + ",", op)
    if len(expr) > 200:
        raise ToolError("হিসাবটি খুব বড়।", "Expression is too long.")

    def walk(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](walk(n.left), walk(n.right))
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
            a, b = walk(n.left), walk(n.right)
            if abs(b) > 1000:
                raise ToolError("ঘাত খুব বড়।", "Exponent is too large.")
            return math.pow(a, b)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            x = walk(n.operand)
            return -x if isinstance(n.op, ast.USub) else x
        if scientific and isinstance(n, ast.Name) and n.id in _CONST:
            return _CONST[n.id]
        if (scientific and isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                and n.func.id in _FUNCS and not n.keywords and 1 <= len(n.args) <= 2):
            return float(_FUNCS[n.func.id](*[walk(a) for a in n.args]))
        raise ToolError("অসমর্থিত অক্ষর বা ফাংশন।", "Unsupported symbol or function.")

    try:
        result = walk(ast.parse(expr.strip(), mode="eval").body)
    except ZeroDivisionError:
        raise ToolError("শূন্য দিয়ে ভাগ করা যায় না।", "Cannot divide by zero.")
    except (SyntaxError, ValueError, TypeError, OverflowError, RecursionError):
        raise ToolError("হিসাবটি সঠিক নয়।", "Invalid expression.")
    if not math.isfinite(result):
        raise ToolError("ফলাফল খুব বড়।", "Result is too large.")
    return result


def basic_calc(v):
    return Result(f"= <code>{fmt(safe_eval(v['expr'], False), 10)}</code>")


def scientific_calc(v):
    return Result(f"= <code>{fmt(safe_eval(v['expr'], True), 10)}</code>")


def percentage(v):
    a, b = num(v["a"]), num(v["b"])
    if v["mode"] == "of":
        return Result(f"{fmt(a)}% × {fmt(b)} = <b>{fmt(a * b / 100)}</b>")
    if not b and v["mode"] == "what" or not a and v["mode"] == "change":
        raise ToolError("ভাজক শূন্য হতে পারে না।", "The base value cannot be zero.")
    if v["mode"] == "what":
        return Result(f"{fmt(a)} / {fmt(b)} = <b>{fmt(a / b * 100, 4)}%</b>")
    return Result(L(v, "পরিবর্তন", "Change") + f": <b>{fmt((b - a) / abs(a) * 100, 4)}%</b>")


def discount(v):
    price, pct = num(v["price"], 0), num(v["pct"], 0, 100)
    off = price * pct / 100
    return Result(f"{L(v, 'ছাড়', 'Discount')}: <b>{money(off)}</b>\n"
                  f"{L(v, 'দিতে হবে', 'You pay')}: <b>{money(price - off)}</b>")


def profit_loss(v):
    cost, sell = num(v["cost"], positive=True), num(v["sell"], 0)
    d = sell - cost
    label = L(v, "লাভ", "Profit") if d > 0 else L(v, "ক্ষতি", "Loss") if d < 0 else L(v, "সমান", "Break-even")
    return Result(f"{label}: <b>{money(abs(d))}</b> ({fmt(abs(d) / cost * 100, 2)}%)")


def _add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    y += d.year
    m += 1
    for day in range(d.day, 27, -1):
        try:
            return date(y, m, day)
        except ValueError:
            pass
    return date(y, m, min(d.day, 28))


def ymd(start: date, end: date) -> tuple[int, int, int]:
    months = (end.year - start.year) * 12 + end.month - start.month
    if _add_months(start, months) > end:
        months -= 1
    return months // 12, months % 12, (end - _add_months(start, months)).days


def age(v):
    dob, t = parse_date(v["dob"]), today(v)
    if dob > t:
        raise ToolError("জন্মতারিখ ভবিষ্যতে হতে পারে না।", "Birth date cannot be in the future.")
    y, m, d = ymd(dob, t)
    return Result(L(v, f"বয়স: <b>{y} বছর {m} মাস {d} দিন</b>\nমোট দিন: {(t - dob).days}",
                    f"Age: <b>{y} years {m} months {d} days</b>\nTotal days: {(t - dob).days}"))


def date_diff(v):
    a, b = sorted([parse_date(v["a"]), parse_date(v["b"])])
    y, m, d = ymd(a, b)
    n = (b - a).days
    return Result(L(v, f"<b>{n}</b> দিন ({n // 7} সপ্তাহ {n % 7} দিন)\n{y} বছর {m} মাস {d} দিন",
                    f"<b>{n}</b> days ({n // 7} weeks {n % 7} days)\n{y} years {m} months {d} days"))


def average(v):
    xs = sorted(numbers(v["nums"]))
    n = len(xs)
    median = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    return Result(L(v, "সংখ্যা", "Count") + f": {n}\n" + L(v, "যোগফল", "Sum") + f": {fmt(sum(xs))}\n"
                  + L(v, "গড়", "Mean") + f": <b>{fmt(sum(xs) / n)}</b>\n"
                  + L(v, "মধ্যক", "Median") + f": {fmt(median)}\nMin: {fmt(xs[0])}  Max: {fmt(xs[-1])}")


def ratio(v):
    parts = v["ratio"].translate(BN_DIGITS).replace(":", " ").split()
    if not 2 <= len(parts) <= 6:
        raise ToolError("যেমন 4:6 বা 2:3:5 লিখুন।", "Write e.g. 4:6 or 2:3:5.")
    xs = [num(p, 0, 1e9, positive=True) for p in parts]
    scaled = [round(x * 10000) for x in xs]
    g = reduce(math.gcd, scaled)
    if not g:
        raise ToolError("সংখ্যাগুলো খুব ছোট।", "Values are too small.")
    total = num(v["total"], 0)
    shares = "\n".join(f"{fmt(x)} → {money(total * x / sum(xs))}" for x in xs)
    return Result(L(v, "সরল অনুপাত", "Simplified") + f": <b>{':'.join(str(s // g) for s in scaled)}</b>\n"
                  + L(v, "ভাগ", "Shares") + f":\n{esc(shares)}")


def emi_amount(principal: float, annual_rate: float, months: int) -> float:
    r = annual_rate / 1200
    if not r:
        return principal / months
    return principal * r / (1 - (1 + r) ** -months)


def emi(v):
    p, rate = num(v["p"], positive=True), num(v["rate"], 0, 200)
    n = int(num(v["months"], 1, 600))
    e = emi_amount(p, rate, n)
    return Result(f"EMI: <b>{money(e)}</b>\n{L(v, 'মোট পরিশোধ', 'Total payment')}: {money(e * n)}\n"
                  f"{L(v, 'মোট সুদ', 'Total interest')}: {money(e * n - p)}")
