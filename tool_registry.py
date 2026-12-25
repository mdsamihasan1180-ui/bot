"""The 120 tools: names, descriptions, input fields, search keywords."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from tools import (color_tools as co, daily_tools as da, date_tools as dt, dev_tools as dv,
                   edu_tools as ed, file_tools as fi, math_tools as ma, network_tools as nw,
                   productivity_tools as pr, random_tools as rn, text_tools as tx, unit_tools as un)

CATEGORIES = {
    "math": ("🧮", "ক্যালকুলেটর ও গণিত", "Calculator & Math"),
    "text": ("✍️", "লেখা", "Text & Writing"),
    "daily": ("🏠", "দৈনন্দিন টুল", "Daily Life Tools"),
    "unit": ("📏", "ইউনিট কনভার্টার", "Unit Converter"),
    "date": ("📅", "তারিখ ও সময়", "Date & Time"),
    "dev": ("💻", "ডেভেলপার টুল", "Developer Tools"),
    "random": ("🔐", "পাসওয়ার্ড ও র‍্যান্ডম", "Password & Random"),
    "color": ("🎨", "রঙ ও ডিজাইন", "Color & Design"),
    "edu": ("🎓", "শিক্ষা টুল", "Education Tools"),
    "file": ("📁", "ফাইল ও ডেটা", "File & Data"),
    "prod": ("✅", "প্রোডাক্টিভিটি", "Productivity"),
    "net": ("🌐", "ইন্টারনেট ও নেটওয়ার্ক", "Internet & Network"),
}


@dataclass(frozen=True)
class Field:
    key: str
    bn: str
    en: str
    kind: str = "text"          # text | choice | data (text or uploaded file)
    choices: tuple = ()         # ((value, bn, en), ...)


@dataclass(frozen=True)
class Tool:
    num: int
    cat: str
    en: str
    bn: str
    desc_bn: str
    desc_en: str
    func: Callable
    fields: tuple = ()
    keywords: str = ""
    kind: str = "simple"        # simple | list | timer
    view: Callable | None = field(default=None)

    def name(self, lang):
        return self.bn if lang == "bn" else self.en

    def desc(self, lang):
        return self.desc_bn if lang == "bn" else self.desc_en


F = Field


def C(key, bn, en, *choices):
    return Field(key, bn, en, "choice", tuple(c if isinstance(c, tuple) else (c, c, c) for c in choices))


def D(key, bn="ডেটা লিখুন অথবা ফাইল পাঠান", en="Send the data as text or a file"):
    return Field(key, bn, en, "data")


TEXT = F("text", "লেখাটি পাঠান", "Send the text")
DATE = F("date", "তারিখ দিন (YYYY-MM-DD)", "Enter a date (YYYY-MM-DD)")
DOB = F("dob", "জন্মতারিখ দিন (YYYY-MM-DD)", "Enter birth date (YYYY-MM-DD)")
START = F("start", "শুরুর সময় (HH:MM)", "Start time (HH:MM)")
END = F("end", "শেষ সময় (HH:MM)", "End time (HH:MM)")
YES_NO = (("yes", "হ্যাঁ", "Yes"), ("no", "না", "No"))
RATE = F("rate", "বার্ষিক সুদের হার (%)", "Annual interest rate (%)")
MONTHS = F("months", "মেয়াদ (মাস)", "Term (months)")


def units(table):
    names = list(table)
    return (C("from", "কোন একক থেকে?", "Convert from?", *names),
            C("to", "কোন এককে?", "Convert to?", *names),
            F("value", "মান লিখুন", "Enter the value"))


def count(bn="কয়টি?", en="How many?", *choices):
    return C("count", bn, en, *(choices or ("1", "5", "10")))


TOOLS: list[Tool] = []


def add(cat, en, bn, desc_bn, desc_en, func, fields=(), keywords="", **kw):
    TOOLS.append(Tool(len(TOOLS) + 1, cat, en, bn, desc_bn, desc_en, func, tuple(fields), keywords, **kw))


# 1-10 math
add("math", "Basic Calculator", "সাধারণ ক্যালকুলেটর", "যোগ, বিয়োগ, গুণ, ভাগ", "Add, subtract, multiply, divide", ma.basic_calc,
    [F("expr", "হিসাব লিখুন, যেমন (25+5)*3", "Enter a calculation, e.g. (25+5)*3")], "হিসাব গণনা calculator")
add("math", "Scientific Calculator", "সায়েন্টিফিক ক্যালকুলেটর", "sin, cos, log, sqrt সহ (কোণ ডিগ্রিতে)", "sin, cos, log, sqrt (angles in degrees)", ma.scientific_calc,
    [F("expr", "যেমন sqrt(16)+sin(30)", "e.g. sqrt(16)+sin(30)")], "হিসাব বিজ্ঞান calculator")
add("math", "Percentage Calculator", "শতকরা ক্যালকুলেটর", "শতকরা হিসাব", "Percentage calculations", ma.percentage,
    [C("mode", "কী বের করবেন?", "What to find?", ("of", "B-এর A%", "A% of B"), ("what", "A, B-এর কত %", "A is what % of B"), ("change", "A→B পরিবর্তন %", "% change A→B")),
     F("a", "প্রথম সংখ্যা (A)", "First number (A)"), F("b", "দ্বিতীয় সংখ্যা (B)", "Second number (B)")], "শতাংশ পার্সেন্ট হিসাব percent")
add("math", "Discount Calculator", "ডিসকাউন্ট ক্যালকুলেটর", "ছাড়ের পর দাম", "Price after discount", ma.discount,
    [F("price", "মূল দাম", "Original price"), F("pct", "ছাড় (%)", "Discount (%)")], "ছাড় দাম হিসাব")
add("math", "Profit & Loss Calculator", "লাভ-ক্ষতি ক্যালকুলেটর", "লাভ বা ক্ষতি ও হার", "Profit or loss and rate", ma.profit_loss,
    [F("cost", "ক্রয়মূল্য", "Cost price"), F("sell", "বিক্রয়মূল্য", "Selling price")], "লাভ ক্ষতি ব্যবসা হিসাব")
add("math", "Age Calculator", "বয়স ক্যালকুলেটর", "সঠিক বয়স", "Exact age", ma.age, [DOB], "বয়স জন্ম হিসাব")
add("math", "Date Difference Calculator", "দুই তারিখের ব্যবধান", "দুই তারিখের মধ্যে সময়", "Time between two dates", ma.date_diff,
    [F("a", "প্রথম তারিখ (YYYY-MM-DD)", "First date (YYYY-MM-DD)"), F("b", "দ্বিতীয় তারিখ", "Second date")], "তারিখ দিন পার্থক্য")
add("math", "Average Calculator", "গড় ক্যালকুলেটর", "গড়, মধ্যক, যোগফল", "Mean, median, sum", ma.average,
    [F("nums", "সংখ্যাগুলো স্পেস বা কমা দিয়ে লিখুন", "Numbers separated by space or comma")], "গড় যোগফল হিসাব mean")
add("math", "Ratio Calculator", "অনুপাত ক্যালকুলেটর", "অনুপাত সরল ও ভাগ", "Simplify and split by ratio", ma.ratio,
    [F("ratio", "অনুপাত, যেমন 2:3:5", "Ratio, e.g. 2:3:5"), F("total", "যে পরিমাণ ভাগ করবেন (না হলে 0)", "Amount to split (0 if none)")], "অনুপাত ভাগ")
add("math", "EMI Calculator", "EMI ক্যালকুলেটর", "মাসিক কিস্তি ও মোট সুদ", "Monthly installment and total interest", ma.emi,
    [F("p", "ঋণের পরিমাণ", "Loan amount"), RATE, MONTHS], "কিস্তি ঋণ হিসাব")

# 11-20 text
add("text", "Word Counter", "শব্দ গণনা", "শব্দ, বাক্য, অনুচ্ছেদ গণনা", "Count words, sentences, paragraphs", tx.word_counter, [TEXT], "text লেখা শব্দ")
add("text", "Character Counter", "অক্ষর গণনা", "অক্ষর ও বাইট গণনা", "Count characters and bytes", tx.character_counter, [TEXT], "text লেখা অক্ষর")
add("text", "Text Case Converter", "Case কনভার্টার", "বড়/ছোট হাতের অক্ষর (ইংরেজি)", "Change letter case", tx.case_converter,
    [TEXT, C("mode", "কোন ধরন?", "Which case?", "upper", "lower", "title", "sentence", "swap")], "text uppercase lowercase লেখা")
add("text", "Remove Extra Spaces", "বাড়তি স্পেস মুছুন", "অতিরিক্ত ফাঁকা সরায়", "Remove extra whitespace", tx.remove_spaces, [TEXT], "text space লেখা")
add("text", "Duplicate Line Remover", "ডুপ্লিকেট লাইন মুছুন", "একই লাইন একবার রাখে", "Keep each line once", tx.dedupe_lines, [TEXT], "text লাইন লেখা")
add("text", "Sort Text Lines", "লাইন সাজান", "লাইন বর্ণ বা সংখ্যাক্রমে", "Sort lines", tx.sort_lines,
    [TEXT, C("mode", "ক্রম?", "Order?", ("az", "A→Z / অ→হ", "A→Z"), ("za", "উল্টো", "Z→A"), ("num", "সংখ্যা", "Numeric"))], "text sort লেখা")
add("text", "Reverse Text", "উল্টো লেখা", "অক্ষর বা শব্দ উল্টায়", "Reverse letters or words", tx.reverse_text,
    [TEXT, C("mode", "কী উল্টাবেন?", "Reverse what?", ("chars", "অক্ষর", "Letters"), ("words", "শব্দক্রম", "Word order"))], "text reverse লেখা")
add("text", "Text to Slug", "Slug তৈরি", "URL-উপযোগী slug", "URL-friendly slug", tx.slugify, [TEXT], "text url লেখা")
add("text", "Find & Replace", "খুঁজুন ও বদলান", "লেখা খুঁজে বদলায়", "Find and replace text", tx.find_replace,
    [TEXT, F("find", "কী খুঁজবেন?", "Find what?"), F("replace", "কী দিয়ে বদলাবেন? (মুছতে - লিখুন)", "Replace with? (send - to delete)")], "text লেখা")
add("text", "Text Repeater", "লেখা পুনরাবৃত্তি", "লেখা বারবার", "Repeat text", tx.text_repeater,
    [TEXT, F("times", "কতবার? (১–৫০০)", "How many times? (1-500)")], "text repeat লেখা")

# 21-30 daily
add("daily", "BMI Calculator", "BMI ক্যালকুলেটর", "উচ্চতা ও ওজন থেকে BMI", "BMI from height and weight", da.bmi,
    [F("kg", "ওজন (কেজি)", "Weight (kg)"), F("cm", "উচ্চতা (সেমি)", "Height (cm)")], "ওজন স্বাস্থ্য হিসাব")
add("daily", "Unit Price Calculator", "একক দাম তুলনা", "কোন প্যাকেট সস্তা", "Which pack is cheaper", da.unit_price,
    [F("items", "প্রতি লাইনে: দাম পরিমাণ\n120 500\n200 1000", "Each line: price quantity\n120 500\n200 1000")], "দাম বাজার হিসাব")
add("daily", "Electricity Bill Estimator", "বিদ্যুৎ বিল হিসাব", "আপনার রেট দিয়ে আনুমানিক বিল", "Estimate with your own rates", da.electricity,
    [F("units", "ব্যবহৃত ইউনিট (kWh)", "Units used (kWh)"),
     F("slabs", "প্রতি ইউনিট রেট, বা স্ল্যাব: 75:5,125:7,0:9", "Rate per unit, or slabs: 75:5,125:7,0:9"),
     F("fixed", "ফিক্সড/ডিমান্ড চার্জ (না হলে 0)", "Fixed charge (0 if none)"), F("vat", "VAT (%)", "VAT (%)")], "বিল কারেন্ট হিসাব")
add("daily", "Savings Calculator", "সঞ্চয় ক্যালকুলেটর", "মাসিক জমায় মেয়াদ শেষে টাকা", "Growth of monthly savings", da.savings,
    [F("start", "শুরুর টাকা", "Starting amount"), F("monthly", "মাসিক জমা", "Monthly deposit"), RATE, MONTHS], "সঞ্চয় টাকা হিসাব")
add("daily", "Loan Calculator", "ঋণ পরিশোধ ক্যালকুলেটর", "বাড়তি কিস্তিতে কত সাশ্রয়", "Payoff with extra payments", da.loan,
    [F("p", "ঋণের পরিমাণ", "Loan amount"), RATE, MONTHS, F("extra", "মাসে বাড়তি পরিশোধ (না হলে 0)", "Extra per month (0 if none)")], "লোন ঋণ হিসাব")
add("daily", "Tip Calculator", "টিপ ক্যালকুলেটর", "বকশিশ ও মোট", "Tip and total", da.tip,
    [F("bill", "বিল", "Bill amount"), F("pct", "টিপ (%)", "Tip (%)")], "বকশিশ হিসাব")
add("daily", "Split Bill Calculator", "বিল ভাগাভাগি", "কে কাকে কত দেবে", "Who owes whom", da.split_bill,
    [F("people", "প্রতি লাইনে: নাম কত দিয়েছে\nরহিম 500\nকরিম 0", "Each line: name amount-paid\nRahim 500\nKarim 0")], "বিল ভাগ হিসাব")
add("daily", "Time Duration Calculator", "সময়কাল হিসাব", "শুরু থেকে শেষ, বিরতি বাদে", "Start to end minus break", da.time_duration,
    [START, END, F("brk", "বিরতি (মিনিট, না হলে 0)", "Break (minutes, 0 if none)")], "সময় ঘণ্টা হিসাব")
add("daily", "Countdown Calculator", "কাউন্টডাউন ক্যালকুলেটর", "নির্দিষ্ট সময় পর্যন্ত বাকি", "Time left until a moment", da.countdown,
    [F("target", "YYYY-MM-DD HH:MM", "YYYY-MM-DD HH:MM")], "বাকি সময়")
add("daily", "Daily Expense Calculator", "দৈনিক খরচ", "খরচ লিখে রাখুন ও মোট দেখুন", "Track spending and totals", pr.expense_add,
    [F("item", "যেমন: 120 রিকশা ভাড়া", "e.g. 120 bus fare")], "খরচ টাকা হিসাব", kind="list", view=pr.expense_view)

# 31-40 units
for en, bn, func, table, kw in [
        ("Length Converter", "দৈর্ঘ্য কনভার্টার", un.length, un.LENGTH, "মিটার ফুট ইঞ্চি"),
        ("Weight Converter", "ওজন কনভার্টার", un.weight, un.WEIGHT, "কেজি পাউন্ড তোলা মণ"),
        ("Temperature Converter", "তাপমাত্রা কনভার্টার", un.temperature, un.TEMP, "সেলসিয়াস ফারেনহাইট"),
        ("Area Converter", "ক্ষেত্রফল কনভার্টার", un.area, un.AREA, "জমি শতক কাঠা একর"),
        ("Volume Converter", "আয়তন কনভার্টার", un.volume, un.VOLUME, "লিটার"),
        ("Speed Converter", "গতি কনভার্টার", un.speed, un.SPEED, "বেগ"),
        ("Time Unit Converter", "সময় একক কনভার্টার", un.time_unit, un.TIME, "ঘণ্টা মিনিট"),
        ("Data Storage Converter", "ডেটা স্টোরেজ কনভার্টার", un.data_storage, un.DATA, "MB GB"),
        ("Pressure Converter", "চাপ কনভার্টার", un.pressure, un.PRESSURE, "চাপ"),
        ("Energy Converter", "শক্তি কনভার্টার", un.energy, un.ENERGY, "ক্যালরি শক্তি")]:
    add("unit", en, bn, f"{bn}: একক বদলান", f"Convert between units", func, units(table), kw + " convert")

# 41-50 date
add("date", "World Clock", "বিশ্ব ঘড়ি", "বড় শহরগুলোর সময়", "Time in major cities", dt.world_clock, (), "সময় ঘড়ি")
add("date", "Calendar Generator", "ক্যালেন্ডার", "যেকোনো মাসের ক্যালেন্ডার", "Calendar for any month", dt.calendar_gen,
    [F("year", "সাল", "Year"), C("month", "মাস?", "Month?", *[str(i) for i in range(1, 13)])], "মাস ক্যালেন্ডার")
add("date", "Leap Year Checker", "অধিবর্ষ পরীক্ষা", "অধিবর্ষ কি না", "Is it a leap year?", dt.leap_year, [F("year", "সাল লিখুন", "Enter a year")], "লিপ ইয়ার সাল")
add("date", "Day Finder", "বার বের করুন", "তারিখটি কী বার", "Weekday of a date", dt.day_finder, [DATE], "বার দিন")
add("date", "Week Number Finder", "সপ্তাহ নম্বর", "ISO সপ্তাহ নম্বর", "ISO week number", dt.week_number, [DATE], "সপ্তাহ")
add("date", "Birthday Countdown", "জন্মদিন কাউন্টডাউন", "জন্মদিন আর কত দিন", "Days to next birthday", dt.birthday_countdown, [DOB], "জন্মদিন বয়স")
add("date", "Unix Timestamp Converter", "Unix টাইমস্ট্যাম্প", "Timestamp ↔ তারিখ", "Timestamp ↔ date", dt.unix_timestamp,
    [F("value", "Timestamp, তারিখ-সময়, বা now", "Timestamp, date-time, or now")], "epoch সময়")
add("date", "Time Zone Converter", "টাইম জোন কনভার্টার", "এক জোন থেকে আরেক জোন", "Convert between zones", dt.timezone_convert,
    [F("time", "YYYY-MM-DD HH:MM", "YYYY-MM-DD HH:MM"), F("from", "কোন জোন? (যেমন Dhaka)", "From zone (e.g. Dhaka)"),
     F("to", "কোন জোনে? (যেমন London)", "To zone (e.g. London)")], "সময় timezone")
add("date", "Working Days Calculator", "কর্মদিবস হিসাব", "ছুটি বাদে কর্মদিবস", "Working days excluding days off", dt.working_days,
    [F("a", "শুরুর তারিখ", "Start date"), F("b", "শেষ তারিখ", "End date"),
     C("weekend", "সাপ্তাহিক ছুটি?", "Weekend?", ("frisat", "শুক্র-শনি", "Fri-Sat"), ("satsun", "শনি-রবি", "Sat-Sun"), ("fri", "শুক্র", "Friday"), ("sun", "রবি", "Sunday")),
     F("holidays", "অন্য ছুটির তারিখ (কমা দিয়ে), না থাকলে -", "Other holidays (comma separated) or -")], "অফিস ছুটি দিন")
add("date", "Date Format Converter", "তারিখ ফরম্যাট", "বিভিন্ন ফরম্যাটে তারিখ", "Date in many formats", dt.date_format, [DATE], "তারিখ format")

# 51-60 developer
add("dev", "JSON Formatter", "JSON ফরম্যাটার", "JSON সুন্দর বা ছোট করুন", "Pretty-print or minify", dv.json_format,
    [D("text"), C("mode", "ফরম্যাট?", "Format?", ("2", "2 space", "2 spaces"), ("4", "4 space", "4 spaces"), ("min", "ছোট", "Minify"))], "json")
add("dev", "JSON Validator", "JSON যাচাই", "JSON সঠিক কি না", "Check JSON syntax", dv.json_validate, [D("text")], "json")
add("dev", "Base64 Encoder", "Base64 এনকোডার", "লেখা → Base64", "Text → Base64", dv.base64_encode, [TEXT], "encode")
add("dev", "Base64 Decoder", "Base64 ডিকোডার", "Base64 → লেখা", "Base64 → text", dv.base64_decode, [TEXT], "decode")
add("dev", "URL Encoder", "URL এনকোডার", "URL এনকোড", "Percent-encode", dv.url_encode, [TEXT], "encode")
add("dev", "URL Decoder", "URL ডিকোডার", "URL ডিকোড", "Percent-decode", dv.url_decode, [TEXT], "decode")
add("dev", "HTML Entity Encoder", "HTML Entity এনকোডার", "< > & এনকোড", "Escape HTML", dv.html_encode, [TEXT], "html")
add("dev", "HTML Entity Decoder", "HTML Entity ডিকোডার", "Entity → অক্ষর", "Unescape HTML", dv.html_decode, [TEXT], "html")
add("dev", "MD5 Hash Generator", "MD5 হ্যাশ", "checksum-এর জন্য MD5", "MD5 checksum", dv.md5_hash, [TEXT], "hash")
add("dev", "UUID Generator", "UUID জেনারেটর", "র‍্যান্ডম UUID v4", "Random UUID v4", dv.uuid_gen, [count()], "guid id")

# 61-70 random
add("random", "Random Number Generator", "র‍্যান্ডম সংখ্যা", "সীমার মধ্যে সংখ্যা", "Numbers in a range", rn.random_number,
    [F("lo", "সর্বনিম্ন", "Minimum"), F("hi", "সর্বোচ্চ", "Maximum"), count()], "সংখ্যা লটারি")
add("random", "Random Password Generator", "পাসওয়ার্ড জেনারেটর", "শক্ত পাসওয়ার্ড", "Strong password", rn.password,
    [C("length", "দৈর্ঘ্য?", "Length?", "12", "16", "20", "32"), C("symbols", "চিহ্ন থাকবে?", "Include symbols?", *YES_NO)], "password পাসওয়ার্ড গোপন")
add("random", "Random Name Generator", "র‍্যান্ডম নাম", "নমুনা নাম", "Sample names", rn.random_name, [count()], "নাম")
add("random", "Random Color Generator", "র‍্যান্ডম রঙ", "যেকোনো রঙ", "Random colors", rn.random_color, [count("কয়টি?", "How many?", "1", "5", "10")], "রঙ color")
add("random", "Coin Toss", "কয়েন টস", "হেড না টেল", "Heads or tails", rn.coin_toss, [count("কতবার?", "How many tosses?", "1", "10", "100")], "টস")
add("random", "Dice Simulator", "ডাইস", "ছক্কা ফেলুন", "Roll dice", rn.dice,
    [count("কয়টি ডাইস?", "How many dice?", "1", "2", "3", "5"), C("sides", "কয় পাশ?", "Sides?", "6", "8", "12", "20", "100")], "ছক্কা লুডু")
add("random", "PIN Generator", "PIN জেনারেটর", "সংখ্যার PIN", "Numeric PIN", rn.pin, [C("length", "কয় অঙ্ক?", "Digits?", "4", "6", "8", "12")], "password পিন")
add("random", "OTP Demo Generator", "OTP ডেমো", "পরীক্ষার জন্য নমুনা OTP", "Sample OTP for testing", rn.otp_demo, [C("length", "কয় অঙ্ক?", "Digits?", "4", "6", "8")], "otp code")
add("random", "Random List Picker", "তালিকা থেকে বাছাই", "তালিকা থেকে লটারি", "Pick from your list", rn.list_picker,
    [F("items", "আইটেম লিখুন (লাইন বা কমা দিয়ে)", "Items (lines or commas)"), F("count", "কয়টি বাছবেন?", "How many to pick?")], "লটারি বাছাই")
add("random", "Passphrase Generator", "পাসফ্রেজ জেনারেটর", "মনে রাখার মতো পাসফ্রেজ", "Memorable passphrase", rn.passphrase,
    [C("count", "কয়টি শব্দ?", "Words?", "4", "6", "8")], "password পাসওয়ার্ড")

# 71-80 color
HEXF = F("hex", "HEX রঙ দিন, যেমন #1E90FF", "HEX color, e.g. #1E90FF")
A = F("a", "প্রথম রঙ (HEX)", "First color (HEX)")
B = F("b", "দ্বিতীয় রঙ (HEX)", "Second color (HEX)")
add("color", "HEX to RGB", "HEX থেকে RGB", "HEX → RGB", "HEX → RGB", co.hex_to_rgb, [HEXF], "রঙ color")
add("color", "RGB to HEX", "RGB থেকে HEX", "RGB → HEX", "RGB → HEX", co.rgb_to_hex, [F("rgb", "যেমন 30,144,255", "e.g. 30,144,255")], "রঙ color")
add("color", "HSL Converter", "HSL কনভার্টার", "HEX ↔ HSL", "HEX ↔ HSL", co.hsl_converter, [F("value", "HEX অথবা H,S,L", "HEX or H,S,L")], "রঙ color")
add("color", "Color Mixer", "রঙ মিশ্রণ", "দুই রঙ মেশান", "Mix two colors", co.color_mixer,
    [A, B, F("weight", "প্রথম রঙ কত %? (যেমন 50)", "Share of first color % (e.g. 50)")], "রঙ color")
add("color", "Color Palette Generator", "কালার প্যালেট", "মানানসই রঙের সেট", "Matching color sets", co.palette,
    [HEXF, C("mode", "ধরন?", "Type?", "analogous", "triadic", "split", "shades")], "রঙ color")
add("color", "CSS Gradient Generator", "CSS গ্রেডিয়েন্ট", "gradient কোড", "Gradient CSS", co.css_gradient,
    [A, B, F("angle", "কোণ (০–৩৬০)", "Angle (0-360)")], "রঙ css")
add("color", "Contrast Ratio Calculator", "কনট্রাস্ট অনুপাত", "WCAG পাঠযোগ্যতা", "WCAG readability", co.contrast, [A, B], "রঙ accessibility")
add("color", "Complementary Color Finder", "পরিপূরক রঙ", "বিপরীত রঙ", "Opposite hue", co.complementary, [HEXF], "রঙ color")
add("color", "CSS Shadow Generator", "CSS শ্যাডো", "box-shadow কোড", "box-shadow CSS", co.css_shadow,
    [F("x", "ডানে-বামে (px)", "X offset (px)"), F("y", "উপরে-নিচে (px)", "Y offset (px)"), F("blur", "Blur (px)", "Blur (px)"),
     F("spread", "Spread (px)", "Spread (px)"), F("color", "রঙ (HEX)", "Color (HEX)"), F("alpha", "স্বচ্ছতা (0–1)", "Opacity (0-1)")], "css design")
add("color", "Border Radius Generator", "বর্ডার রেডিয়াস", "border-radius কোড", "border-radius CSS", co.border_radius,
    [F("values", "১, ২ বা ৪টি মান, যেমন 10 20", "1, 2 or 4 values, e.g. 10 20"), C("unit", "একক?", "Unit?", "px", "%", "rem")], "css design")

# 81-90 education
add("edu", "GPA Calculator", "GPA ক্যালকুলেটর", "এক সেমিস্টারের GPA", "GPA for one semester", ed.gpa,
    [C("scale", "স্কেল?", "Scale?", "4", "5"), F("courses", "প্রতি লাইনে: গ্রেড_পয়েন্ট ক্রেডিট\n3.75 3", "Each line: grade_point credit\n3.75 3")], "রেজাল্ট হিসাব")
add("edu", "CGPA Calculator", "CGPA ক্যালকুলেটর", "সব সেমিস্টারের CGPA", "CGPA across semesters", ed.cgpa,
    [F("semesters", "প্রতি লাইনে: GPA ক্রেডিট\n3.50 18", "Each line: GPA credits\n3.50 18")], "রেজাল্ট হিসাব")
add("edu", "Exam Percentage Calculator", "পরীক্ষার শতকরা", "সব বিষয়ের শতকরা", "Percentage over subjects", ed.exam_percentage,
    [F("marks", "প্রতি লাইনে: প্রাপ্ত মোট\n78 100", "Each line: obtained total\n78 100")], "পরীক্ষা নম্বর হিসাব")
add("edu", "Grade Calculator", "গ্রেড ক্যালকুলেটর", "নম্বর থেকে গ্রেড", "Letter grade from mark", ed.grade, [F("marks", "নম্বর (১০০-তে)", "Mark (out of 100)")], "গ্রেড পরীক্ষা")
add("edu", "Multiplication Table", "নামতা", "যেকোনো সংখ্যার নামতা", "Times table", ed.multiplication_table,
    [F("n", "কোন সংখ্যার নামতা?", "Table of which number?"), C("upto", "কত পর্যন্ত?", "Up to?", "10", "20", "50")], "গুণ নামতা")
add("edu", "Number to Words", "সংখ্যা থেকে কথায়", "বাংলা ও ইংরেজিতে", "In Bangla and English", ed.number_to_words, [F("n", "সংখ্যা লিখুন", "Enter a number")], "কথায় টাকা")
add("edu", "Roman Number Converter", "রোমান সংখ্যা", "রোমান ↔ সাধারণ", "Roman ↔ number", ed.roman, [F("value", "সংখ্যা বা রোমান", "Number or numeral")], "রোমান")
add("edu", "Binary Converter", "বাইনারি কনভার্টার", "Binary ↔ Decimal", "Binary ↔ Decimal", ed.binary,
    [C("mode", "দিক?", "Direction?", ("dec2bin", "Dec → Bin", "Dec → Bin"), ("bin2dec", "Bin → Dec", "Bin → Dec")), F("value", "মান", "Value")], "বাইনারি")
add("edu", "Decimal to Hex", "Decimal থেকে Hex", "Decimal ↔ Hex", "Decimal ↔ Hex", ed.dec_hex,
    [C("mode", "দিক?", "Direction?", ("dec2hex", "Dec → Hex", "Dec → Hex"), ("hex2dec", "Hex → Dec", "Hex → Dec")), F("value", "মান", "Value")], "hexadecimal")
add("edu", "Scientific Notation Converter", "বৈজ্ঞানিক সংকেত", "বৈজ্ঞানিক রূপ", "Scientific notation", ed.scientific_notation,
    [F("value", "যেমন 123000 বা 1.2e-5", "e.g. 123000 or 1.2e-5")], "বিজ্ঞান")

# 91-100 files
add("file", "CSV to JSON", "CSV থেকে JSON", "CSV → JSON ফাইল", "CSV → JSON file", fi.csv_to_json, [D("data")], "ফাইল json convert")
add("file", "JSON to CSV", "JSON থেকে CSV", "JSON → CSV ফাইল", "JSON → CSV file", fi.json_to_csv, [D("data")], "ফাইল excel convert")
add("file", "Text File Generator", "টেক্সট ফাইল তৈরি", ".txt ফাইল বানান", "Make a .txt file", fi.text_file,
    [F("name", "ফাইলের নাম", "File name"), TEXT], "ফাইল text")
add("file", "QR Code Generator", "QR কোড", "লেখা বা লিংকের QR", "QR for text or link", fi.qr_code, [TEXT], "কিউআর qr")
add("file", "Markdown Preview", "Markdown প্রিভিউ", "HTML প্রিভিউ ফাইল", "HTML preview file", fi.markdown_preview, [D("data")], "md")
add("file", "XML Formatter", "XML ফরম্যাটার", "XML সাজান", "Indent XML", fi.xml_format, [D("data")], "xml")
add("file", "XML Validator", "XML যাচাই", "XML সুগঠিত কি না", "Check well-formedness", fi.xml_validate, [D("data")], "xml")
add("file", "YAML to JSON", "YAML থেকে JSON", "YAML → JSON", "YAML → JSON", fi.yaml_to_json, [D("data")], "yaml convert")
add("file", "JSON to YAML", "JSON থেকে YAML", "JSON → YAML", "JSON → YAML", fi.json_to_yaml, [D("data")], "yaml convert")
add("file", "Text File Analyzer", "টেক্সট ফাইল বিশ্লেষণ", "ফাইলের পরিসংখ্যান", "Statistics of a text file", fi.text_analyzer, [D("data")], "ফাইল text")

# 101-110 productivity
ITEM = F("item", "নতুন আইটেম লিখুন", "Write the new item")
add("prod", "To-Do List", "টু-ডু লিস্ট", "কাজের তালিকা", "Task list", pr.todo_add, [ITEM], "কাজ todo", kind="list", view=pr.todo_view)
add("prod", "Personal Notes", "ব্যক্তিগত নোট", "নোট সংরক্ষণ", "Save notes", pr.note_add,
    [F("item", "নোট লিখুন", "Write the note")], "নোট note", kind="list", view=pr.note_view)
add("prod", "Checklist Maker", "চেকলিস্ট", "একসাথে অনেক আইটেম", "Many items at once", pr.checklist_add,
    [F("item", "প্রতি লাইনে একটি আইটেম", "One item per line")], "তালিকা", kind="list", view=pr.checklist_view)
add("prod", "Study Timer", "পড়ার টাইমার", "সময় শেষে জানাবে", "Notifies when time is up", pr.study_timer,
    [F("subject", "বিষয়", "Subject"), F("minutes", "কত মিনিট?", "How many minutes?")], "পড়া সময়", kind="timer")
add("prod", "Pomodoro Timer", "পোমোডোরো টাইমার", "কাজ ও বিরতির চক্র", "Work and break cycles", pr.pomodoro_timer,
    [C("work", "কাজ (মিনিট)?", "Work minutes?", "25", "50"), C("rest", "বিরতি?", "Break minutes?", "5", "10"), C("rounds", "রাউন্ড?", "Rounds?", "1", "2", "4")], "ফোকাস", kind="timer")
add("prod", "Habit Tracker", "অভ্যাস ট্র্যাকার", "প্রতিদিন টিক দিন", "Daily check-ins", pr.habit_add,
    [F("item", "অভ্যাসের নাম", "Habit name")], "অভ্যাস", kind="list", view=pr.habit_view)
add("prod", "Goal Tracker", "লক্ষ্য ট্র্যাকার", "অগ্রগতি দেখুন", "Track progress", pr.goal_add,
    [F("item", "নাম | লক্ষ্য সংখ্যা (যেমন: বই পড়া | 12)", "name | target (e.g. Read books | 12)")], "লক্ষ্য", kind="list", view=pr.goal_view)
add("prod", "Event Countdown", "ইভেন্ট কাউন্টডাউন", "ইভেন্ট সংরক্ষণ ও বাকি সময়", "Saved events with time left", pr.event_add,
    [F("item", "নাম | YYYY-MM-DD HH:MM", "name | YYYY-MM-DD HH:MM")], "অনুষ্ঠান", kind="list", view=pr.event_view)
add("prod", "Meeting Duration Calculator", "মিটিং সময় হিসাব", "সময়, জন-ঘণ্টা ও খরচ", "Time, person-hours, cost", pr.meeting_duration,
    [START, END, F("people", "কতজন?", "How many people?"), F("rate", "জনপ্রতি ঘণ্টার খরচ (না হলে 0)", "Hourly cost per person (0 to skip)")], "মিটিং সময়")
add("prod", "Daily Planner", "দৈনিক পরিকল্পনা", "আজকের রুটিন", "Today's schedule", pr.planner_add,
    [F("item", "যেমন: 09:30 পড়াশোনা", "e.g. 09:30 study")], "রুটিন প্ল্যান", kind="list", view=pr.planner_view)

# 111-120 network
IP = F("ip", "IPv4 ঠিকানা", "IPv4 address")
add("net", "IPv4 Validator", "IPv4 যাচাই", "IP সঠিক ও ধরন", "Validate and classify", nw.ipv4_validate, [IP], "ip")
add("net", "IPv4 to Binary", "IPv4 থেকে Binary", "IP বাইনারিতে", "IP in binary", nw.ipv4_binary, [IP], "ip")
add("net", "Subnet Calculator", "সাবনেট ক্যালকুলেটর", "CIDR হিসাব", "CIDR details", nw.subnet, [F("cidr", "যেমন 192.168.1.10/24", "e.g. 192.168.1.10/24")], "ip হিসাব")
add("net", "MAC Address Formatter", "MAC ফরম্যাটার", "বিভিন্ন MAC ফরম্যাট", "MAC formats", nw.mac_format, [F("mac", "MAC ঠিকানা", "MAC address")], "mac")
add("net", "Domain Name Formatter", "ডোমেইন ফরম্যাটার", "ডোমেইন পরিষ্কার করুন", "Clean a domain name", nw.domain_format, [F("domain", "ডোমেইন বা লিংক", "Domain or link")], "domain")
add("net", "URL Parser", "URL পার্সার", "URL-এর অংশ", "Split a URL", nw.url_parser, [F("url", "পূর্ণ URL", "Full URL")], "link লিংক")
add("net", "User-Agent Parser", "User-Agent পার্সার", "ব্রাউজার ও OS", "Browser and OS", nw.user_agent, [F("ua", "User-Agent লেখা", "User-Agent string")], "browser")
add("net", "HTTP Status Code Reference", "HTTP স্ট্যাটাস কোড", "কোডের অর্থ", "Meaning of a code", nw.http_status, [F("code", "কোড, যেমন 404", "Code, e.g. 404")], "http error")
add("net", "MIME Type Finder", "MIME টাইপ", "extension ↔ MIME", "extension ↔ MIME", nw.mime_type, [F("value", "যেমন .pdf বা image/png", "e.g. .pdf or image/png")], "file type")
add("net", "Port Number Reference", "পোর্ট নম্বর", "পোর্ট ও সার্ভিস", "Ports and services", nw.port_reference, [F("value", "পোর্ট বা সার্ভিসের নাম", "Port or service name")], "port")

BY_NUM = {t.num: t for t in TOOLS}


def by_category(cat: str) -> list[Tool]:
    return [t for t in TOOLS if t.cat == cat]


def search(query: str, limit: int = 20) -> list[Tool]:
    words = query.casefold().split()
    if not words:
        return []
    scored = []
    for t in TOOLS:
        names = f"{t.en} {t.bn}".casefold()
        cat = CATEGORIES[t.cat]
        hay = f"{names} {t.keywords} {t.desc_bn} {t.desc_en} {cat[1]} {cat[2]}".casefold()
        if all(w in hay for w in words):
            name_words = names.split()
            exact = query.casefold().strip() in (t.en.casefold(), t.bn.casefold())
            prefix = sum(any(n.startswith(w) for n in name_words) for w in words)
            scored.append(((not exact, -prefix, -sum(w in names for w in words)), t.num, t))
    return [t for _, _, t in sorted(scored)][:limit]
