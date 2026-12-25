"""Tools 41-50: date and time."""
import calendar
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .common import (BN_DIGITS, L, Result, ToolError, code, integer, now, parse_date,
                     parse_datetime, today)

DAYS_BN = ["সোমবার", "মঙ্গলবার", "বুধবার", "বৃহস্পতিবার", "শুক্রবার", "শনিবার", "রবিবার"]
CITIES = [("Dhaka", "Asia/Dhaka"), ("Kolkata", "Asia/Kolkata"), ("Dubai", "Asia/Dubai"),
          ("Riyadh", "Asia/Riyadh"), ("Kuala Lumpur", "Asia/Kuala_Lumpur"), ("Tokyo", "Asia/Tokyo"),
          ("London", "Europe/London"), ("Rome", "Europe/Rome"), ("New York", "America/New_York"),
          ("Los Angeles", "America/Los_Angeles"), ("Sydney", "Australia/Sydney"), ("UTC", "UTC")]


def _zone(name: str) -> ZoneInfo:
    name = name.strip()
    name = dict((c.lower(), z) for c, z in CITIES).get(name.lower(), name)
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise ToolError("অজানা টাইম জোন। যেমন: Asia/Dhaka, London", "Unknown time zone, e.g. Asia/Dhaka, London")


def _day(v, d: date) -> str:
    return DAYS_BN[d.weekday()] if v.get("_lang") == "bn" else d.strftime("%A")


def world_clock(v):
    rows = []
    for city, z in CITIES:
        t = datetime.now(ZoneInfo(z))
        rows.append(f"{city:<13}{t:%H:%M  %d %b}")
    return Result(code("\n".join(rows)))


def calendar_gen(v):
    y, m = integer(v["year"], 1, 9998), integer(v["month"], 1, 12)
    return Result(code(calendar.TextCalendar(firstweekday=6).formatmonth(y, m)))


def leap_year(v):
    y = integer(v["year"], 1, 9999)
    yes = calendar.isleap(y)
    nxt = y + 1
    while not calendar.isleap(nxt):
        nxt += 1
    msg = L(v, f"{y} " + ("অধিবর্ষ ✅" if yes else "অধিবর্ষ নয় ❌"),
            f"{y} is " + ("a leap year ✅" if yes else "not a leap year ❌"))
    return Result(msg + "\n" + L(v, "পরবর্তী অধিবর্ষ: ", "Next leap year: ") + str(nxt))


def day_finder(v):
    d = parse_date(v["date"])
    return Result(f"{d.isoformat()} → <b>{_day(v, d)}</b>")


def week_number(v):
    d = parse_date(v["date"])
    y, w, wd = d.isocalendar()
    return Result(f"ISO {L(v, 'সপ্তাহ', 'week')}: <b>{y}-W{w:02d}</b> ({L(v, 'দিন', 'day')} {wd})\n"
                  f"{L(v, 'বছরের', 'Day of year')}: {d.timetuple().tm_yday}")


def birthday_countdown(v):
    dob, t = parse_date(v["dob"]), today(v)
    if dob > t:
        raise ToolError("জন্মতারিখ ভবিষ্যতে।", "Birth date is in the future.")

    def on(year):
        try:
            return dob.replace(year=year)
        except ValueError:
            return date(year, 3, 1)

    nxt = on(t.year) if on(t.year) >= t else on(t.year + 1)
    n = (nxt - t).days
    turning = nxt.year - dob.year
    if not n:
        return Result(L(v, f"🎉 শুভ জন্মদিন! বয়স হলো {turning}।", f"🎉 Happy birthday! You turn {turning}."))
    return Result(L(v, f"🎂 জন্মদিন বাকি <b>{n}</b> দিন ({_day(v, nxt)}, {nxt}) — হবে {turning} বছর",
                    f"🎂 <b>{n}</b> days left ({_day(v, nxt)}, {nxt}); you will turn {turning}"))


def unix_timestamp(v):
    s = v["value"].translate(BN_DIGITS).strip()
    if s.lower() == "now":
        t = now(v)
        return Result(f"Unix: <code>{int(t.timestamp())}</code>")
    if s.lstrip("-").isdigit():
        n = int(s)
        try:
            if abs(n) > 10 ** 11:
                n /= 1000  # milliseconds
            u = datetime.fromtimestamp(n, timezone.utc)
            local = u.astimezone(_zone(v.get("_tz", "Asia/Dhaka")))
        except (OverflowError, ValueError, OSError):
            raise ToolError("Timestamp সীমার বাইরে।", "Timestamp out of range.")
        return Result(f"UTC: {u:%Y-%m-%d %H:%M:%S}\nLocal: {local:%Y-%m-%d %H:%M:%S %Z}")
    t = parse_datetime(s).replace(tzinfo=_zone(v.get("_tz", "Asia/Dhaka")))
    return Result(f"Unix: <code>{int(t.timestamp())}</code>")


def timezone_convert(v):
    src, dst = _zone(v["from"]), _zone(v["to"])
    t = parse_datetime(v["time"]).replace(tzinfo=src)
    try:
        r = t.astimezone(dst)
    except OverflowError:
        raise ToolError("তারিখ সীমার বাইরে।", "Date out of range.")
    return Result(f"{t:%Y-%m-%d %H:%M} ({src.key})\n→ <b>{r:%Y-%m-%d %H:%M}</b> ({dst.key})")


def working_days(v):
    a, b = sorted([parse_date(v["a"]), parse_date(v["b"])])
    if (b - a).days > 36600:
        raise ToolError("সর্বোচ্চ ১০০ বছর।", "Maximum range is 100 years.")
    off = {"frisat": {4, 5}, "satsun": {5, 6}, "fri": {4}, "sun": {6}}[v["weekend"]]
    hol = set()
    if v["holidays"].strip() not in ("", "-"):
        hol = {parse_date(x) for x in v["holidays"].replace(",", " ").split()}
    work = total = 0
    d = a
    while d <= b:
        total += 1
        work += d.weekday() not in off and d not in hol
        d += timedelta(days=1)
    return Result(L(v, f"কর্মদিবস: <b>{work}</b>\nছুটি: {total - work}\nমোট: {total} (দুই তারিখসহ)",
                    f"Working days: <b>{work}</b>\nDays off: {total - work}\nTotal: {total} (inclusive)"))


def date_format(v):
    d = parse_date(v["date"])
    return Result(code("\n".join([
        d.isoformat(), f"{d:%d/%m/%Y}", f"{d:%m/%d/%Y}", f"{d.day} {d:%B %Y}",
        f"{d:%b} {d.day}, {d.year}", f"{d:%A}, {d.day} {d:%B %Y}", d.strftime("%Y%m%d")])))
