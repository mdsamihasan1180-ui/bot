"""Tools 21-29: daily life (30, Daily Expense, is in productivity_tools)."""
from datetime import timedelta

from .common import (BN_DIGITS, L, Result, ToolError, esc, fmt, integer, money, now, num,
                     parse_clock, parse_datetime)
from .math_tools import emi_amount


def bmi(v):
    kg, cm = num(v["kg"], 2, 500), num(v["cm"], 40, 275)
    b = kg / (cm / 100) ** 2
    cats = [(18.5, "কম ওজন", "Underweight"), (25, "স্বাভাবিক", "Normal"),
            (30, "বেশি ওজন", "Overweight"), (10 ** 9, "স্থূলতা", "Obesity")]
    name = next(L(v, bn, en) for limit, bn, en in cats if b < limit)
    return Result(f"BMI: <b>{b:.1f}</b> — {name}\n" + L(v,
        "(WHO প্রাপ্তবয়স্ক মান। এটি রোগনির্ণয় নয়; শিশু ও গর্ভবতীদের জন্য প্রযোজ্য নয়।)",
        "(WHO adult ranges. Not a diagnosis; not for children or pregnancy.)"))


def unit_price(v):
    items = []
    for i, line in enumerate(v["items"].translate(BN_DIGITS).split("\n"), 1):
        p = line.split()
        if not p:
            continue
        if len(p) != 2:
            raise ToolError("প্রতি লাইনে: দাম পরিমাণ", "Each line: price quantity")
        items.append((num(p[0], 0) / num(p[1], positive=True), i))
    if not items:
        raise ToolError("অন্তত একটি পণ্য দিন।", "Enter at least one item.")
    best = min(items)[1]
    return Result("\n".join(f"#{i}: {fmt(u, 4)} / unit" + (" ✅" if i == best else "") for u, i in items))


def electricity(v):
    """Slabs like '75:5, 125:7, 0:9' = first 75 units at 5, next 125 at 7, rest at 9."""
    units = num(v["units"], 0, 1e7)
    spec = v["slabs"].translate(BN_DIGITS).replace(" ", "")
    remaining, energy = units, 0.0
    if ":" in spec:
        for part in spec.split(","):
            if part.count(":") != 1:
                raise ToolError("ফরম্যাট: 75:5,125:7,0:9", "Format: 75:5,125:7,0:9")
            size, rate = part.split(":")
            size, rate = num(size, 0), num(rate, 0)
            take = remaining if size == 0 else min(remaining, size)
            energy += take * rate
            remaining -= take
        if remaining > 1e-9:
            raise ToolError("শেষ স্ল্যাব 0:রেট দিন।", "End with 0:rate for the remaining units.")
    else:
        energy = units * num(spec, 0)
    fixed, vat = num(v["fixed"], 0), num(v["vat"], 0, 100)
    tax = (energy + fixed) * vat / 100
    return Result(f"{L(v, 'বিদ্যুৎ খরচ', 'Energy charge')}: {money(energy)}\n"
                  f"{L(v, 'ফিক্সড চার্জ', 'Fixed charge')}: {money(fixed)}\nVAT: {money(tax)}\n"
                  f"{L(v, 'আনুমানিক বিল', 'Estimated bill')}: <b>{money(energy + fixed + tax)}</b>")


def savings(v):
    start, monthly = num(v["start"], 0), num(v["monthly"], 0)
    rate, months = num(v["rate"], 0, 100), integer(v["months"], 1, 600)
    bal = start
    for _ in range(months):
        bal = bal * (1 + rate / 1200) + monthly
    deposit = start + monthly * months
    return Result(f"{L(v, 'মোট জমা', 'Deposited')}: {money(deposit)}\n"
                  f"{L(v, 'মুনাফা', 'Interest')}: {money(bal - deposit)}\n"
                  f"{L(v, 'মেয়াদ শেষে', 'Final balance')}: <b>{money(bal)}</b>")


def loan(v):
    """Payoff schedule summary, with an optional extra monthly payment."""
    p, rate = num(v["p"], positive=True), num(v["rate"], 0, 200)
    n, extra = integer(v["months"], 1, 600), num(v["extra"], 0)
    pay = emi_amount(p, rate, n)

    def run(payment):
        bal, interest, m = p, 0.0, 0
        while bal > 0.005 and m < n:
            i = bal * rate / 1200
            interest += i
            bal = bal + i - min(payment, bal + i)
            m += 1
        return m, interest

    m0, i0 = run(pay)
    m1, i1 = run(pay + extra)
    return Result(L(v, f"মাসিক কিস্তি: <b>{money(pay)}</b>\nসাধারণ: {m0} মাস, সুদ {money(i0)}\n"
                       f"অতিরিক্তসহ: {m1} মাস, সুদ {money(i1)}\nসাশ্রয়: <b>{money(i0 - i1)}</b>",
                    f"Monthly installment: <b>{money(pay)}</b>\nNormal: {m0} months, interest {money(i0)}\n"
                    f"With extra: {m1} months, interest {money(i1)}\nSaved: <b>{money(i0 - i1)}</b>"))


def tip(v):
    bill, pct = num(v["bill"], 0), num(v["pct"], 0, 100)
    t = bill * pct / 100
    return Result(f"Tip: <b>{money(t)}</b>\n{L(v, 'মোট', 'Total')}: <b>{money(bill + t)}</b>")


def split_bill(v):
    """Lines of 'name paid'; shows who pays whom."""
    paid: dict[str, float] = {}
    for line in v["people"].split("\n"):
        p = line.rsplit(None, 1)
        if not p:
            continue
        if len(p) != 2:
            raise ToolError("প্রতি লাইনে: নাম টাকা", "Each line: name amount")
        paid[p[0].strip()] = paid.get(p[0].strip(), 0) + num(p[1], 0)
    if not 2 <= len(paid) <= 50:
        raise ToolError("২–৫০ জন দিন।", "Enter 2-50 people.")
    share = sum(paid.values()) / len(paid)
    debt = [[k, share - a] for k, a in paid.items() if share - a > 0.005]
    cred = [[k, a - share] for k, a in paid.items() if a - share > 0.005]
    out = [f"{L(v, 'জনপ্রতি', 'Per person')}: <b>{money(share)}</b>"]
    while debt and cred:
        amt = min(debt[0][1], cred[0][1])
        out.append(f"{esc(debt[0][0])} → {esc(cred[0][0])}: {money(amt)}")
        debt[0][1] -= amt
        cred[0][1] -= amt
        if debt[0][1] < 0.005:
            debt.pop(0)
        if cred[0][1] < 0.005:
            cred.pop(0)
    return Result("\n".join(out))


def time_duration(v):
    a, b = parse_clock(v["start"]), parse_clock(v["end"])
    brk = integer(v["brk"], 0, 1439)
    total = (b - a) % 1440 - brk
    if total < 0:
        raise ToolError("বিরতি মোট সময়ের চেয়ে বেশি।", "Break is longer than the duration.")
    h, m = divmod(total, 60)
    return Result(L(v, f"<b>{h} ঘণ্টা {m} মিনিট</b> (মোট {total} মিনিট)",
                    f"<b>{h} h {m} min</b> ({total} minutes)"))


def countdown(v):
    target = parse_datetime(v["target"])
    delta = target - now(v).replace(tzinfo=None)
    past = delta < timedelta(0)
    secs = int(abs(delta.total_seconds()))
    d, r = divmod(secs, 86400)
    h, r = divmod(r, 3600)
    s = L(v, f"{d} দিন {h} ঘণ্টা {r // 60} মিনিট", f"{d} days {h} hours {r // 60} minutes")
    return Result((L(v, "পেরিয়ে গেছে: ", "Passed: ") if past else L(v, "বাকি: ", "Remaining: ")) + f"<b>{s}</b>")
