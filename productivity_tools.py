"""Tools 30 and 101-110: saved lists, timers and planners.

A *_add function turns user input into rows: [(title, meta_dict)].
A *_view function renders saved items into (text, [(item_id, action, label)]).
"""
from datetime import datetime, timedelta

from .common import (BN_DIGITS, L, Result, ToolError, esc, fmt, integer, money, now, num,
                     parse_clock, parse_date, parse_datetime, today)


def _text(s: str, limit: int) -> str:
    s = s.strip()
    if not 1 <= len(s) <= limit:
        raise ToolError(f"১–{limit} অক্ষরের মধ্যে লিখুন।", f"Write 1-{limit} characters.")
    return s


def _pipe(s: str):
    if "|" not in s:
        raise ToolError("ফরম্যাট: নাম | মান", "Format: name | value")
    a, b = s.rsplit("|", 1)
    return _text(a, 100), b.strip()


# ---------- To-Do ----------
def todo_add(v, s):
    return [(_text(s, 200), {"done": False})]


def todo_view(v, items):
    out = [f"{'✅' if i['meta']['done'] else '⬜'} {n}. {esc(i['title'])}" for n, i in enumerate(items, 1)]
    btns = [(i["id"], "toggle", f"✔️ {n}") for n, i in enumerate(items, 1)]
    return "\n".join(out), btns


# ---------- Notes ----------
def note_add(v, s):
    return [(_text(s, 1000), {"date": today(v).isoformat()})]


def note_view(v, items):
    out = [f"📝 <b>{n}.</b> <i>{i['meta']['date']}</i>\n{esc(i['title'])}" for n, i in enumerate(items, 1)]
    return "\n\n".join(out), []


# ---------- Checklist ----------
def checklist_add(v, s):
    rows = [x.strip() for x in s.split("\n") if x.strip()]
    if not rows:
        raise ToolError("প্রতি লাইনে একটি আইটেম দিন।", "One item per line.")
    return [(_text(x, 100), {"done": False}) for x in rows]


def checklist_view(v, items):
    done = sum(i["meta"]["done"] for i in items)
    text, btns = todo_view(v, items)
    head = f"{L(v, 'সম্পন্ন', 'Completed')}: {done}/{len(items)}\n" if items else ""
    return head + text, btns


# ---------- Habit ----------
def habit_add(v, s):
    return [(_text(s, 100), {"days": []})]


def habit_checkin(v, meta):
    meta["days"] = sorted(set(meta["days"]) | {today(v).isoformat()})[-400:]


def habit_view(v, items):
    out, btns = [], []
    for n, i in enumerate(items, 1):
        days, d, streak = set(i["meta"]["days"]), today(v), 0
        if d.isoformat() not in days:
            d -= timedelta(days=1)  # streak still alive until midnight
        while d.isoformat() in days:
            streak, d = streak + 1, d - timedelta(days=1)
        mark = "✅" if today(v).isoformat() in days else "⬜"
        out.append(f"{mark} {n}. {esc(i['title'])} — 🔥 {streak} ({L(v, 'মোট', 'total')} {len(days)})")
        btns.append((i["id"], "checkin", f"✔️ {n}"))
    return "\n".join(out), btns


# ---------- Goal ----------
def goal_add(v, s):
    name, target = _pipe(s)
    return [(name, {"target": num(target, positive=True), "value": 0})]


def goal_view(v, items):
    out, btns = [], []
    for n, i in enumerate(items, 1):
        m = i["meta"]
        pct = min(100, m["value"] / m["target"] * 100)
        bar = "█" * int(pct // 10) + "░" * (10 - int(pct // 10))
        out.append(f"{n}. {esc(i['title'])}\n{bar} {pct:.0f}% ({fmt(m['value'])}/{fmt(m['target'])})")
        btns += [(i["id"], "plus1", f"{n}: +1"), (i["id"], "plus10", f"{n}: +10")]
    return "\n".join(out), btns


# ---------- Event countdown ----------
def event_add(v, s):
    name, when = _pipe(s)
    return [(name, {"at": parse_datetime(when).isoformat()})]


def event_view(v, items):
    here = now(v).replace(tzinfo=None)
    out = []
    for n, i in enumerate(sorted(items, key=lambda x: x["meta"]["at"]), 1):
        secs = int((datetime.fromisoformat(i["meta"]["at"]) - here).total_seconds())
        if secs < 0:
            left = L(v, "পেরিয়ে গেছে", "passed")
        else:
            d, r = divmod(secs, 86400)
            left = L(v, f"বাকি {d} দিন {r // 3600} ঘণ্টা {r % 3600 // 60} মিনিট",
                     f"{d}d {r // 3600}h {r % 3600 // 60}m left")
        out.append(f"📅 {n}. {esc(i['title'])} — {left}")
    return "\n".join(out), []


# ---------- Daily planner ----------
def planner_add(v, s):
    parts = s.strip().split(None, 1)
    if len(parts) != 2:
        raise ToolError("ফরম্যাট: 09:30 কাজ", "Format: 09:30 task")
    t = parse_clock(parts[0])
    return [(_text(parts[1], 150), {"time": f"{t // 60:02d}:{t % 60:02d}",
                                    "date": today(v).isoformat(), "done": False})]


def planner_view(v, items):
    day = today(v).isoformat()
    mine = sorted((i for i in items if i["meta"]["date"] == day), key=lambda x: x["meta"]["time"])
    out = [f"{'✅' if i['meta']['done'] else '⬜'} {n}. {i['meta']['time']} {esc(i['title'])}"
           for n, i in enumerate(mine, 1)]
    return f"📆 {day}\n" + "\n".join(out), [(i["id"], "toggle", f"✔️ {n}") for n, i in enumerate(mine, 1)]


# ---------- Daily expense ----------
def expense_add(v, s):
    parts = s.strip().split(None, 1)
    if len(parts) != 2:
        raise ToolError("ফরম্যাট: 120 রিকশা ভাড়া", "Format: 120 bus fare")
    return [(_text(parts[1], 100), {"amount": num(parts[0], positive=True), "date": today(v).isoformat()})]


def expense_view(v, items):
    day = today(v).isoformat()
    mine = [i for i in items if i["meta"]["date"] == day]
    month = sum(i["meta"]["amount"] for i in items if i["meta"]["date"][:7] == day[:7])
    out = [f"{n}. {esc(i['title'])} — {money(i['meta']['amount'])}" for n, i in enumerate(mine, 1)]
    out.append(f"\n{L(v, 'আজ মোট', 'Today')}: <b>{money(sum(i['meta']['amount'] for i in mine))}</b>"
               f"\n{L(v, 'এ মাসে', 'This month')}: <b>{money(month)}</b>")
    return "\n".join(out), []


# ---------- Timers: return [(seconds_from_now, message)] ----------
def study_timer(v):
    minutes = integer(v["minutes"], 1, 600)
    subject = _text(v["subject"], 80)
    return Result(L(v, f"⏱ {esc(subject)}: {minutes} মিনিটের টাইমার চালু।", f"⏱ {esc(subject)}: {minutes}-minute timer started.")), [
        (minutes * 60, L(v, f"🔔 {esc(subject)} — পড়ার সময় শেষ!", f"🔔 {esc(subject)}: study time is up!"))]


def pomodoro_timer(v):
    work, rest = integer(v["work"], 1, 90), integer(v["rest"], 1, 30)
    rounds = integer(v["rounds"], 1, 8)
    plan, t = [], 0
    for r in range(1, rounds + 1):
        t += work * 60
        if r == rounds:
            plan.append((t, L(v, "🎉 সব Pomodoro শেষ!", "🎉 All Pomodoro rounds finished!")))
            break
        plan.append((t, L(v, f"☕ রাউন্ড {r} শেষ, {rest} মিনিট বিরতি।", f"☕ Round {r} done, take {rest} minutes.")))
        t += rest * 60
        plan.append((t, L(v, f"🍅 রাউন্ড {r + 1} শুরু করুন।", f"🍅 Start round {r + 1}.")))
    return Result(L(v, f"🍅 {rounds} রাউন্ড চালু: {work} মিনিট কাজ, {rest} মিনিট বিরতি।",
                    f"🍅 {rounds} rounds started: {work} min work, {rest} min break.")), plan


def meeting_duration(v):
    a, b = parse_clock(v["start"]), parse_clock(v["end"])
    people, rate = integer(v["people"], 1, 10000), num(v["rate"], 0)
    mins = (b - a) % 1440
    ph = mins / 60 * people
    out = L(v, f"সময়কাল: <b>{mins // 60} ঘণ্টা {mins % 60} মিনিট</b>\nজন-ঘণ্টা: {fmt(ph, 2)}",
            f"Duration: <b>{mins // 60} h {mins % 60} min</b>\nPerson-hours: {fmt(ph, 2)}")
    if rate:
        out += "\n" + L(v, "আনুমানিক খরচ: ", "Estimated cost: ") + money(ph * rate)
    return Result(out)
