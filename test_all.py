"""Run: python -m unittest discover -s tests -v   (needs no token or network)."""
import hashlib
import hmac
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import urlencode

TMP = Path(tempfile.mkdtemp())
os.environ.update(DATA_DIR=str(TMP / "data"), BACKUP_DIR=str(TMP / "backups"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import advertisements as ads  # noqa: E402
import config  # noqa: E402
import database  # noqa: E402
import engine as engine_mod  # noqa: E402
from tool_registry import BY_NUM, CATEGORIES, TOOLS, search  # noqa: E402
from translations import T  # noqa: E402

try:
    import segno  # noqa: F401
    HAS_SEGNO = True
except ImportError:
    HAS_SEGNO = False

# For each tool: the answers to its fields (choice fields use the value), and expected text.
CASES = {
    "Basic Calculator": (["(25+5)*3"], "90"), "Scientific Calculator": (["sqrt(16)+sin(30)"], "4.5"),
    "Percentage Calculator": (["of", "20", "150"], "30"), "Discount Calculator": (["1000", "25"], "750.00"),
    "Profit & Loss Calculator": (["100", "125"], "25%"), "Age Calculator": (["2000-01-15"], "years"),
    "Date Difference Calculator": (["2026-01-01", "2026-03-01"], "59"), "Average Calculator": (["2 4 9"], "5"),
    "Ratio Calculator": (["4:6", "100"], "2:3"), "EMI Calculator": (["120000", "12", "12"], "10,661.85"),
    "Word Counter": (["আমি বাংলায় গান গাই।"], "4"), "Character Counter": (["abc 12"], "6"),
    "Text Case Converter": (["hello world", "title"], "Hello World"), "Remove Extra Spaces": (["a    b"], "a b"),
    "Duplicate Line Remover": (["a\nb\na"], "a\nb"), "Sort Text Lines": (["b\na", "az"], "a\nb"),
    "Reverse Text": (["কিছু", "chars"], "ছুকি"), "Text to Slug": (["Hello, World!"], "hello-world"),
    "Find & Replace": (["cat cat", "cat", "dog"], "dog dog"), "Text Repeater": (["ha", "3"], "ha\nha\nha"),
    "BMI Calculator": (["70", "175"], "22.9"), "Unit Price Calculator": (["120 500\n200 1000"], "#2: 0.2 / unit ✅"),
    "Electricity Bill Estimator": (["100", "50:5,0:10", "0", "0"], "750.00"),
    "Savings Calculator": (["0", "1000", "0", "12"], "12,000.00"),
    "Loan Calculator": (["100000", "12", "24", "1000"], "Saved"), "Tip Calculator": (["200", "10"], "220.00"),
    "Split Bill Calculator": (["A 100\nB 0"], "B → A: 50.00"), "Time Duration Calculator": (["22:00", "02:30", "30"], "4 h 0 min"),
    "Countdown Calculator": (["2099-01-01 00:00"], "Remaining"),
    "Temperature Converter": (["°C", "°F", "100"], "212"),
    "World Clock": ([], "Dhaka"), "Calendar Generator": (["2026", "12"], "December 2026"),
    "Leap Year Checker": (["2024"], "is a leap year"), "Day Finder": (["2026-12-24"], "Thursday"),
    "Week Number Finder": (["2026-12-24"], "2026-W52"), "Birthday Countdown": (["2000-02-29"], "days left"),
    "Unix Timestamp Converter": (["0"], "1970-01-01 00:00:00"),
    "Time Zone Converter": (["2026-12-24 12:00", "Dhaka", "London"], "06:00"),
    "Working Days Calculator": (["2026-12-20", "2026-12-26", "frisat", "-"], "Working days: <b>5"),
    "Date Format Converter": (["2026-12-24"], "24/12/2026"),
    "JSON Formatter": (['{"a":1}', "2"], '"a": 1'), "JSON Validator": (['[1,2]'], "Valid JSON"),
    "Base64 Encoder": (["hello"], "aGVsbG8="), "Base64 Decoder": (["aGVsbG8="], "hello"),
    "URL Encoder": (["a b&c"], "a%20b%26c"), "URL Decoder": (["a%20b"], "a b"),
    "HTML Entity Encoder": (["<b>"], "&amp;lt;b&amp;gt;"), "HTML Entity Decoder": (["&amp;amp;"], "&amp;amp;"),
    "MD5 Hash Generator": (["abc"], "900150983cd24fb0d6963f7d28e17f72"), "UUID Generator": (["1"], "-4"),
    "Random Number Generator": (["5", "5", "1"], "5"), "Random Password Generator": (["16", "yes"], "bits"),
    "Random Name Generator": (["1"], " "), "Random Color Generator": (["1"], "rgb("),
    "Coin Toss": (["10"], "Heads"), "Dice Simulator": (["2", "6"], "Total"), "PIN Generator": (["4"], "PIN"),
    "OTP Demo Generator": (["6"], "testing only"), "Random List Picker": (["a, b, c", "3"], "🎯"),
    "Passphrase Generator": (["4"], "bits"),
    "HEX to RGB": (["#1E90FF"], "rgb(30, 144, 255)"), "RGB to HEX": (["30,144,255"], "#1E90FF"),
    "HSL Converter": (["#FF0000"], "hsl(0, 100%, 50%)"), "Color Mixer": (["#000000", "#FFFFFF", "50"], "#808080"),
    "Color Palette Generator": (["#FF0000", "triadic"], "#00FF00"),
    "CSS Gradient Generator": (["#000", "#fff", "90"], "linear-gradient(90deg"),
    "Contrast Ratio Calculator": (["#000", "#fff"], "21.0:1"), "Complementary Color Finder": (["#FF0000"], "#00FFFF"),
    "CSS Shadow Generator": (["2", "4", "8", "0", "#000", "0.3"], "box-shadow: 2px 4px 8px"),
    "Border Radius Generator": (["10 20", "px"], "10px 20px"),
    "GPA Calculator": (["4", "4 3\n3 3"], "3.50"), "CGPA Calculator": (["3 10\n4 30"], "3.75"),
    "Exam Percentage Calculator": (["40 50\n45 50"], "85.00%"), "Grade Calculator": (["82"], "A+"),
    "Multiplication Table": (["7", "10"], "7 × 10 = 70"), "Number to Words": (["125000"], "এক লক্ষ পঁচিশ হাজার"),
    "Roman Number Converter": (["MMXXVI"], "2026"), "Binary Converter": (["dec2bin", "10"], "1010"),
    "Decimal to Hex": (["dec2hex", "255"], "0xFF"), "Scientific Notation Converter": (["123000"], "1.23 × 10^5"),
    "CSV to JSON": (["a,b\n1,2"], '"b": "2"'), "JSON to CSV": (['[{"a":"=1+1"}]'], "'=1+1"),
    "Text File Generator": (["n", "hi"], "hi"), "QR Code Generator": (["hi"], "QR"),
    "Markdown Preview": (["# T <script>x</script>"], "<h1>T &lt;script&gt;"),
    "XML Formatter": (["<a><b>1</b></a>"], "&lt;b&gt;1&lt;/b&gt;"), "XML Validator": (["<a/>"], "Well-formed"),
    "YAML to JSON": (["a: 1"], '"a": 1'), "JSON to YAML": (['{"a":1}'], "a: 1"),
    "Text File Analyzer": (["x x y"], "Words: 3"),
    "Study Timer": (["math", "1"], "timer started"), "Pomodoro Timer": (["25", "5", "2"], "rounds started"),
    "Meeting Duration Calculator": (["10:00", "11:30", "4", "100"], "600.00"),
    "IPv4 Validator": (["8.8.8.8"], "Public"), "IPv4 to Binary": (["192.168.0.1"], "11000000.10101000"),
    "Subnet Calculator": (["192.168.1.10/24"], "192.168.1.255"), "MAC Address Formatter": (["aabb.ccdd.eeff"], "AA:BB:CC:DD:EE:FF"),
    "Domain Name Formatter": (["https://www.Example.com/x"], "example.com"),
    "URL Parser": (["https://a.com:81/p?q=1"], "q = 1"),
    "User-Agent Parser": (["Mozilla/5.0 (Linux; Android 14) Chrome/120.0 Mobile Safari/537.36"], "Android 14"),
    "HTTP Status Code Reference": (["404"], "Not Found"), "MIME Type Finder": ([".pdf"], "application/pdf"),
    "Port Number Reference": (["443"], "HTTPS"),
}
# Unit converters: from -> to, value, expected
CASES.update({
    "Length Converter": (["km", "m", "2"], "2000"), "Weight Converter": (["kg", "g", "2"], "2000"),
    "Area Converter": (["acre", "shotok", "1"], "100"), "Volume Converter": (["L", "ml", "1"], "1000"),
    "Speed Converter": (["m/s", "km/h", "10"], "36"), "Time Unit Converter": (["day", "hour", "1"], "24"),
    "Data Storage Converter": (["GiB", "MiB", "1"], "1024"), "Pressure Converter": (["bar", "Pa", "1"], "100000"),
    "Energy Converter": (["kWh", "J", "1"], "3600000"),
})
LIST_CASES = {
    "Daily Expense Calculator": ("120 bus", "120.00"), "To-Do List": ("buy milk", "buy milk"),
    "Personal Notes": ("a <note>", "a &lt;note&gt;"), "Checklist Maker": ("one\ntwo", "0/2"),
    "Habit Tracker": ("walk", "walk"), "Goal Tracker": ("books | 10", "0/10"),
    "Event Countdown": ("exam | 2099-01-01 10:00", "exam"), "Daily Planner": ("09:30 study", "09:30 study"),
}


def make_engine(ads_on=False):
    shutil.rmtree(config.BACKUP_DIR, ignore_errors=True)  # no auto-restore between tests
    path = Path(tempfile.mkdtemp(dir=TMP)) / "t.db"
    db = database.Database(path)
    db.touch_user(1, "tester", "Test")
    db.set_lang(1, "en")
    return engine_mod.Engine(db, ads_enabled=lambda: ads_on), db


def run_tool(eng, tool, answers):
    replies = eng.callback(1, f"t:{tool.num}")
    for step, answer in enumerate(answers):
        field = tool.fields[step]
        if field.kind == "choice":
            index = [c[0] for c in field.choices].index(answer)
            replies = eng.callback(1, f"ch:{tool.num}:{step}:{index}")
        else:
            replies = eng.text(1, answer)
    return replies


def output_of(replies):
    return "\n".join(r.text + "\n" + (r.data.decode("utf-8", "ignore") if r.data and not r.is_photo else "")
                     for r in replies)


class ToolTests(unittest.TestCase):
    def test_exactly_120_distinct_tools(self):
        self.assertEqual(len(TOOLS), 120)
        self.assertEqual(len({t.en for t in TOOLS}), 120)
        self.assertEqual(len({t.bn for t in TOOLS}), 120)
        self.assertEqual(len({t.func for t in TOOLS}), 120)
        self.assertEqual({t.en for t in TOOLS}, set(CASES) | set(LIST_CASES))

    def test_every_tool_through_the_engine(self):
        eng, _ = make_engine()
        for tool in TOOLS:
            with self.subTest(tool=tool.en):
                if tool.kind == "list":
                    text, expected = LIST_CASES[tool.en]
                    eng.callback(1, f"t:{tool.num}")
                    replies = eng.text(1, text)
                else:
                    answers, expected = CASES[tool.en]
                    self.assertEqual(len(answers), len(tool.fields))
                    if tool.en == "QR Code Generator" and not HAS_SEGNO:
                        continue
                    replies = run_tool(eng, tool, answers)
                out = output_of(replies)
                self.assertNotIn("⚠️ Something", out)
                self.assertIn(expected, out)

    def test_every_tool_in_bangla(self):
        eng, db = make_engine()
        db.set_lang(1, "bn")
        for tool in TOOLS:
            with self.subTest(tool=tool.en):
                self.assertIn(tool.bn.replace("&", "&amp;"), eng.callback(1, f"t:{tool.num}")[0].text) if tool.fields else eng.callback(1, f"t:{tool.num}")
                if tool.kind != "list" and not (tool.en == "QR Code Generator" and not HAS_SEGNO):
                    self.assertNotIn("সমস্যা হয়েছে", output_of(run_tool(eng, tool, CASES[tool.en][0])))

    def test_hostile_input_never_crashes(self):
        eng, _ = make_engine()
        junk = ["x", "-1", "0", "9" * 400, "1e999", "nan", "<a>&", "9**9**9", "0001-01-01", "9999-12-31", "|", "a\x00b"]
        for tool in TOOLS:
            for value in junk:
                with self.subTest(tool=tool.en, value=value[:12]), self.assertNoLogs("liveprobot.engine", "ERROR"):
                    eng.callback(1, f"t:{tool.num}")
                    for _ in range(len(tool.fields) + 1):
                        state = eng.db.state(1)
                        if not state:
                            break
                        field = tool.fields[state["step"]]
                        if field.kind == "choice":
                            eng.callback(1, f"ch:{tool.num}:{state['step']}:0")
                        else:
                            eng.text(1, value)

    def test_calculator_rejects_code(self):
        eng, _ = make_engine()
        for bad in ["__import__('os')", "().__class__", "open('x')"]:
            self.assertIn("⚠️", output_of(run_tool(eng, BY_NUM[2], [bad])))


class NavigationTests(unittest.TestCase):
    def walk(self, lang):
        eng, db = make_engine()
        db.set_lang(1, lang)
        start = eng.start(1)
        queue = [b.data for r in start for row in r.buttons for b in row]
        seen = set()
        while queue:
            data = queue.pop()
            if data in seen or data.startswith(("wipe:yes", "lang:", "it:clear")):
                continue
            seen.add(data)
            replies = eng.callback(1, data)
            self.assertTrue(replies and replies[0].text, data)
            for r in replies:
                for row in r.buttons:
                    for b in row:
                        self.assertLessEqual(len(b.data.encode()), 64)
                        queue.append(b.data)
        return seen

    def test_no_dead_buttons(self):
        for lang in ("bn", "en"):
            seen = self.walk(lang)
            self.assertTrue({f"t:{n}" for n in BY_NUM} <= seen)
            self.assertTrue({f"cat:{c}" for c in CATEGORIES} <= seen)

    def test_start_and_language(self):
        eng, db = make_engine()
        db.touch_user(2, None, "New")
        self.assertEqual(eng.start(2)[0].buttons[0][0].data, "lang:bn")
        self.assertIn("স্বাগতম", eng.callback(2, "lang:bn")[0].text)
        self.assertIn("Welcome", eng.callback(2, "lang:en")[0].text)

    def test_translations_complete(self):
        self.assertTrue(all(bn and en for bn, en in T.values()))
        for tool in TOOLS:
            self.assertTrue(tool.desc_bn and tool.desc_en)
            for f in tool.fields:
                self.assertTrue(f.bn and f.en)

    def test_search(self):
        for query in ["Calculator", "হিসাব", "Age Calculator", "বয়স", "JSON", "Password", "Text", "পাসওয়ার্ড"]:
            self.assertTrue(search(query), query)
        self.assertEqual(search("Age Calculator")[0].en, "Age Calculator")

    def test_malformed_callbacks(self):
        eng, _ = make_engine()
        for data in ["t:999", "cat:zzz", "ch:1:0:99", "it:del:abc", "tz:99", "", "zzz"]:
            self.assertTrue(eng.callback(1, data))


class DataTests(unittest.TestCase):
    def test_favorites_recent_and_profile(self):
        eng, db = make_engine()
        eng.callback(1, "t:1")
        eng.callback(1, "t:2")
        eng.callback(1, "fav:1")
        self.assertEqual(db.favorites(1), [1])
        self.assertEqual(db.recent(1), [2, 1])
        self.assertIn("Total tool uses: 2", eng.callback(1, "profile")[0].text)
        eng.callback(1, "fav:1")
        self.assertEqual(db.favorites(1), [])

    def test_users_cannot_touch_each_others_items(self):
        eng, db = make_engine()
        db.touch_user(2, "b", "B")
        db.set_lang(2, "en")
        eng.callback(1, "t:101")
        eng.text(1, "secret task")
        item = db.items(1, 101)[0]["id"]
        eng.callback(2, f"it:del:{item}")
        self.assertEqual(len(db.items(1, 101)), 1)
        self.assertNotIn("secret", output_of(eng.callback(2, "rs:101")))

    def test_item_actions_and_limit(self):
        eng, db = make_engine()
        for num, text, action, key, want in [(101, "a", "toggle", "done", True), (107, "g | 5", "plus1", "value", 1)]:
            eng.callback(1, f"t:{num}")
            eng.text(1, text)
            eng.callback(1, f"it:{action}:{db.items(1, num)[0]['id']}")
            self.assertEqual(db.items(1, num)[0]["meta"][key], want)
        eng.callback(1, "rs:102")
        for _ in range(config.MAX_ITEMS + 1):
            eng.text(1, "n" * 1000)
        self.assertEqual(len(db.items(1, 102)), config.MAX_ITEMS)
        self.assertEqual(eng.callback(1, "rs:102")[0].filename, "list.txt")

    def test_delete_my_data_cascades(self):
        eng, db = make_engine()
        eng.callback(1, "t:101")
        eng.text(1, "x")
        eng.callback(1, "wipe:yes")
        for table in ("users", "items", "history"):
            self.assertEqual(db.one(f"SELECT COUNT(*) c FROM {table}")["c"], 0)

    def test_upload_checks(self):
        eng, _ = make_engine()
        eng.callback(1, "t:91")
        self.assertIn("UTF-8", eng.document(1, 2, b"\xff\xfe")[0].text)
        self.assertIn("1 MB", eng.document(1, 9_000_000, None)[0].text)
        self.assertEqual(eng.document(1, 8, b"a,b\n1,2\n")[0].filename, "data.json")

    def test_timers_persist_across_restart(self):
        eng, db = make_engine()
        run_tool(eng, BY_NUM[104], ["math", "1"])
        path = db.path
        db.close()
        again = database.Database(path)
        self.assertEqual(len(again.due_timers(time.time() + 120)), 1)
        self.assertEqual(again.user(1)["lang"], "en")

    def test_backup_restore_and_corruption_recovery(self):
        shutil.rmtree(config.BACKUP_DIR, ignore_errors=True)
        eng, db = make_engine()
        eng.callback(1, "fav:5")
        backup = db.backup()
        path = db.path
        db.close()
        for suffix in ("", "-wal", "-shm"):
            Path(str(path) + suffix).unlink(missing_ok=True)
        self.assertEqual(database.Database(path).favorites(1), [5])   # missing file
        path.write_bytes(b"garbage" * 1000)
        self.assertEqual(database.Database(path).favorites(1), [5])   # corrupt file
        database.restore(backup, path)
        self.assertEqual(database.Database(path).favorites(1), [5])


class AdTests(unittest.TestCase):
    def setUp(self):
        self.saved = config.MINIAPP_URL, config.AD_REQUIRED
        config.MINIAPP_URL, config.AD_REQUIRED = "https://example.test", False

    def tearDown(self):
        config.MINIAPP_URL, config.AD_REQUIRED = self.saved

    def gate(self):
        eng, db = make_engine(ads_on=True)
        for _ in range(config.AD_EVERY - 1):
            self.assertNotIn("Sponsored", eng.callback(1, "t:1")[0].text)
        reply = eng.callback(1, "t:3")[0]
        self.assertIn("Sponsored", reply.text)
        token = reply.buttons[0][0].web_app.split("s=")[1]
        return eng, db, reply, token

    def test_frequency_skip_and_one_use(self):
        eng, _, reply, token = self.gate()
        self.assertEqual(reply.buttons[1][0].data, f"skipad:{token}")
        self.assertIn("Percentage", eng.callback(1, f"skipad:{token}")[0].text)
        self.assertIn("Welcome", eng.callback(1, f"skipad:{token}")[0].text)

    def test_navigation_never_shows_ads(self):
        eng, db = make_engine(ads_on=True)
        db.q("UPDATE users SET ad_opens=100")
        for data in ["home", "nc:math:0", "cancel", "rs:1", "help"]:
            self.assertNotIn("Sponsored", eng.callback(1, data)[0].text)

    def test_server_enforces_countdown(self):
        _, db, _, token = self.gate()
        s = db.ad_session(token)
        self.assertEqual(ads.check_completion(s, 2, "watched"), "invalid")
        self.assertEqual(ads.check_completion(s, 1, "watched"), "invalid")  # never shown
        db.mark_ad_shown(token)
        s = db.ad_session(token)
        self.assertEqual(ads.check_completion(s, 1, "watched"), "too_early")
        self.assertIsNone(ads.check_completion(s, 1, "watched", s["shown"] + config.AD_COUNTDOWN))
        self.assertIsNone(ads.check_completion(s, 1, "noad"))
        self.assertTrue(db.finish_ad(token))
        self.assertFalse(db.finish_ad(token))

    def test_impressions_counted_once(self):
        _, db, _, token = self.gate()
        self.assertTrue(db.ad_event(token, "impression"))
        self.assertFalse(db.ad_event(token, "impression"))

    def test_init_data_signature(self):
        token = "1:TEST"
        data = {"auth_date": str(int(time.time())), "user": json.dumps({"id": 7})}
        secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
        data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        self.assertEqual(ads.validate_init_data(urlencode(data), token), 7)
        self.assertIsNone(ads.validate_init_data(urlencode(data), "2:OTHER"))

    def test_creative_filtering(self):
        c = ads.clean_creative({"title": "t", "click_url": "javascript:alert(1)", "x": 1})
        self.assertEqual(c, {"title": "t"})


if __name__ == "__main__":
    unittest.main()
