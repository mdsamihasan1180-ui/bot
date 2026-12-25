"""Bot behaviour, independent of aiogram: input in, list of Reply objects out."""
import logging
import secrets
from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

import config
import keyboards as kb
from keyboards import Btn
from tool_registry import BY_NUM, CATEGORIES, search
from tools.common import MAX_TEXT, ToolError, esc
from translations import t

log = logging.getLogger("liveprobot.engine")
TIMEZONES = ["Asia/Dhaka", "Asia/Kolkata", "Asia/Dubai", "Asia/Riyadh", "Europe/London", "America/New_York"]


@dataclass
class Reply:
    text: str
    buttons: list = field(default_factory=list)
    edit: bool = False
    filename: str | None = None
    data: bytes | None = None
    is_photo: bool = False


class Engine:
    def __init__(self, db, ads_enabled=config.ads_enabled):
        self.db = db
        self.ads_enabled = ads_enabled

    # ---------- entry points ----------
    def start(self, uid):
        self.db.set_state(uid, None)
        lang = self.db.user(uid)["lang"]
        return [self.home(lang)] if lang else [Reply(t("en", "choose_lang"), kb.languages())]

    def home(self, lang, edit=False):
        return Reply(t(lang, "welcome"), kb.main_menu(lang), edit)

    def callback(self, uid: int, data: str) -> list[Reply]:
        user = self.db.user(uid)
        lang = user["lang"]
        cmd, _, arg = data.partition(":")
        if cmd == "lang" and arg in ("bn", "en"):
            self.db.set_lang(uid, arg)
            self.db.set_state(uid, None)
            return [self.home(arg, True)]
        if not lang:
            return [Reply(t("en", "choose_lang"), kb.languages())]
        try:
            return self._route(uid, lang, cmd, arg)
        except (ValueError, KeyError, IndexError):
            log.warning("Stale or malformed callback: %r", data[:40])
            self.db.set_state(uid, None)
            return [self.home(lang)]

    def _route(self, uid, lang, cmd, arg):
        if cmd == "home":
            self.db.set_state(uid, None)
            return [self.home(lang, True)]
        if cmd in ("cat", "nc"):
            cat, _, page = arg.partition(":")
            CATEGORIES[cat]
            self.db.set_state(uid, None)
            if cmd == "cat":
                gate = self._ad_gate(uid, lang, f"nc:{cat}:0")
                if gate:
                    return gate
            return [self._category(lang, cat, int(page or 0))]
        if cmd == "t":
            tool = BY_NUM[int(arg)]
            self.db.set_state(uid, None)
            return self._ad_gate(uid, lang, f"rs:{tool.num}") or self.open_tool(uid, lang, tool)
        if cmd == "rs":
            return self.open_tool(uid, lang, BY_NUM[int(arg)])
        if cmd == "ch":
            return self._choice(uid, lang, arg)
        if cmd == "fav":
            tool = BY_NUM[int(arg)]
            status = self.db.toggle_favorite(uid, tool.num)
            if status == "full":
                return [Reply(t(lang, "fav_full"))]
            running = bool((self.db.state(uid) or {}).get("tool") == tool.num)
            return [Reply("⭐ " + esc(tool.name(lang)),
                          kb.tool_controls(tool, lang, status == "added", running))]
        if cmd == "it":
            return self._item_action(uid, lang, arg)
        if cmd == "cancel":
            self.db.set_state(uid, None)
            return [Reply(t(lang, "cancelled"), [kb.home_row(lang)])]
        if cmd == "stoptimer":
            self.db.cancel_timers(uid)
            return [Reply(t(lang, "timer_stopped"), [kb.home_row(lang)])]
        if cmd == "skipad":
            return self._skip_ad(uid, lang, arg)
        if cmd == "search":
            self.db.set_state(uid, {"mode": "search"})
            return [Reply(t(lang, "search_prompt"), [kb.home_row(lang)], True)]
        if cmd in ("favs", "recent"):
            self.db.set_state(uid, None)
            nums = self.db.favorites(uid) if cmd == "favs" else self.db.recent(uid)
            tools = [BY_NUM[n] for n in nums if n in BY_NUM]
            title = t(lang, "favorites" if cmd == "favs" else "recent")
            body = title if tools else f"{title}\n{t(lang, 'empty')}"
            return [Reply(body, kb.tool_buttons(tools, lang) + [kb.home_row(lang, "home")], True)]
        if cmd == "profile":
            return [self._profile(uid, lang)]
        if cmd == "settings":
            return [self._settings(uid, lang)]
        if cmd == "tz":
            tz = TIMEZONES[int(arg)]
            self.db.set_tz(uid, tz)
            return [self._settings(uid, lang)]
        if cmd == "wipe":
            if arg != "yes":
                return [Reply(t(lang, "delete_confirm"),
                              [[Btn(t(lang, "yes_delete"), "wipe:yes", "danger")], kb.home_row(lang, "settings")], True)]
            self.db.delete_user(uid)
            return [Reply(t(lang, "deleted"), edit=True)]
        if cmd in ("help", "about"):
            return [Reply(t(lang, f"{cmd}_text"), [kb.home_row(lang, "home")])]
        raise ValueError("unknown command")

    def text(self, uid: int, text: str) -> list[Reply]:
        lang = self.db.user(uid)["lang"]
        if not lang:
            return [Reply(t("en", "choose_lang"), kb.languages())]
        state = self.db.state(uid)
        if state and state.get("tool"):
            return self._input(uid, lang, state, text)
        return self._search(lang, text)  # search mode, or free text

    def document(self, uid: int, size: int, content: bytes | None) -> list[Reply]:
        """content is the downloaded file; None when it was too large to download."""
        lang = self.db.user(uid)["lang"] or "en"
        state = self.db.state(uid)
        tool = BY_NUM.get((state or {}).get("tool"))
        if not tool or tool.fields[state["step"]].kind != "data":
            return [Reply(t(lang, "file_unexpected"), [kb.home_row(lang)])]
        if content is None or size > config.MAX_UPLOAD or len(content) > config.MAX_UPLOAD:
            return [Reply(t(lang, "file_too_big"))]
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            return [Reply(t(lang, "file_not_text"))]
        if "\x00" in text:
            return [Reply(t(lang, "file_not_text"))]
        return self._input(uid, lang, state, text, from_file=True)

    # ---------- screens ----------
    def _category(self, lang, cat, page):
        rows, page, pages = kb.category(cat, page, lang)
        icon, bn, en = CATEGORIES[cat]
        head = f"{icon} <b>{esc(bn if lang == 'bn' else en)}</b>\n"
        return Reply(head + t(lang, "choose_tool", page=page + 1, pages=pages), rows, True)

    def _search(self, lang, query):
        query = query.strip()[:60]
        found = search(query)
        if not found:
            return [Reply(t(lang, "search_none"), [kb.home_row(lang)])]
        return [Reply(t(lang, "search_results", q=esc(query), n=len(found)),
                      kb.tool_buttons(found, lang) + [kb.home_row(lang)])]

    def _profile(self, uid, lang):
        u = self.db.user(uid)
        names = lambda nums: ", ".join(BY_NUM[n].name(lang) for n in nums if n in BY_NUM) or "-"
        joined = datetime.fromtimestamp(u["created"], ZoneInfo(u["tz"])).strftime("%Y-%m-%d")
        return Reply(t(lang, "profile_text", id=u["id"], username=esc("@" + u["username"] if u["username"] else "-"),
                       name=esc(u["first_name"] or "-"), tz=u["tz"], uses=u["total_uses"],
                       favs=esc(names(self.db.favorites(uid)[:10])), recent=esc(names(self.db.recent(uid, 5))),
                       joined=joined), [kb.home_row(lang, "home")], True)

    def _settings(self, uid, lang):
        tz = self.db.user(uid)["tz"]
        rows = kb.languages()
        rows += kb.grid([Btn(("✅ " if z == tz else "") + z, f"tz:{i}") for i, z in enumerate(TIMEZONES)])
        rows.append([Btn(t(lang, "delete_data"), "wipe:ask", "danger")])
        rows.append(kb.home_row(lang, "home"))
        return Reply(t(lang, "settings_text", tz=tz), rows, True)

    # ---------- ads ----------
    def _ad_gate(self, uid, lang, target):
        if not self.ads_enabled() or not self.db.ad_due(uid, config.AD_EVERY, config.AD_MIN_INTERVAL):
            return None
        token = secrets.token_urlsafe(18)
        self.db.create_ad_session(uid, token, target)
        rows = [[Btn(t(lang, "ad_watch"), web_app=f"{config.MINIAPP_URL}/?s={token}", style="primary")]]
        if not config.AD_REQUIRED:
            rows.append([Btn(t(lang, "ad_skip"), f"skipad:{token}")])
        rows.append(kb.home_row(lang))
        return [Reply(t(lang, "ad_offer_required" if config.AD_REQUIRED else "ad_offer"), rows)]

    def _skip_ad(self, uid, lang, token):
        s = self.db.ad_session(token)
        if not s or s["user_id"] != uid or config.AD_REQUIRED or not self.db.finish_ad(token):
            return [self.home(lang)]
        return self._route(uid, lang, *s["target"].split(":", 1))

    def after_ad(self, uid, target):
        """Called by the Mini App server once the countdown has been verified."""
        user = self.db.user(uid)
        if not user:
            return []
        replies = self.callback(uid, target)
        for r in replies:
            r.edit = False
        return replies

    # ---------- tool flow ----------
    def open_tool(self, uid, lang, tool):
        fav = tool.num in self.db.favorites(uid)
        self.db.record_use(uid, tool.num)
        head = f"<b>{tool.num}. {esc(tool.name(lang))}</b>\n<i>{esc(tool.desc(lang))}</i>"
        if tool.kind == "list":
            self.db.set_state(uid, {"tool": tool.num, "step": 0, "values": {}})
            return [self._list_screen(uid, lang, tool)]
        if not tool.fields:
            self.db.set_state(uid, None)
            return self._run(uid, lang, tool, {})
        self.db.set_state(uid, {"tool": tool.num, "step": 0, "values": {}})
        return [self._prompt(tool, lang, 0, fav, head)]

    def _prompt(self, tool, lang, step, fav, head=""):
        f = tool.fields[step]
        rows = []
        if f.kind == "choice":
            rows = kb.grid([Btn(bn if lang == "bn" else en, f"ch:{tool.num}:{step}:{i}")
                            for i, (_, bn, en) in enumerate(f.choices)], 3)
        text = (head + "\n\n" if head else "") + "👉 " + esc(f.bn if lang == "bn" else f.en)
        return Reply(text, rows + kb.tool_controls(tool, lang, fav, running=True))

    def _choice(self, uid, lang, arg):
        num, step, index = map(int, arg.split(":"))
        state = self.db.state(uid)
        if not state or state.get("tool") != num or state.get("step") != step or index < 0:
            return [self.home(lang)]  # button from an older prompt
        value = BY_NUM[num].fields[step].choices[index][0]
        return self._advance(uid, lang, state, value)

    def _input(self, uid, lang, state, text, from_file=False):
        tool = BY_NUM[state["tool"]]
        field_ = tool.fields[state["step"]]
        if field_.kind == "choice":
            return [Reply(t(lang, "use_buttons"))]
        if len(text) > (config.MAX_UPLOAD if from_file else MAX_TEXT):
            return [Reply(t(lang, "too_long"))]
        if not text.strip():
            return [Reply(t(lang, "send_text"))]
        if tool.kind == "list":
            return self._add_items(uid, lang, tool, text)
        return self._advance(uid, lang, state, text)

    def _context(self, uid, lang):
        return {"_lang": lang, "_tz": self.db.user(uid)["tz"]}

    def _advance(self, uid, lang, state, value):
        tool = BY_NUM[state["tool"]]
        state["values"][tool.fields[state["step"]].key] = value
        state["step"] += 1
        fav = tool.num in self.db.favorites(uid)
        if state["step"] < len(tool.fields):
            self.db.set_state(uid, state)
            return [self._prompt(tool, lang, state["step"], fav)]
        return self._run(uid, lang, tool, state["values"])

    def _run(self, uid, lang, tool, values):
        fav = tool.num in self.db.favorites(uid)
        controls = kb.tool_controls(tool, lang, fav)
        try:
            result = tool.func({**values, **self._context(uid, lang)})
            if tool.kind == "timer":
                result, plan = result
                self.db.set_timers(uid, plan)
                controls = [[Btn(t(lang, "stop_timer"), "stoptimer", "danger")]] + controls
        except ToolError as e:
            # Keep earlier answers; ask the last question again.
            if not tool.fields:
                return [Reply("⚠️ " + esc(e.message(lang)), controls)]
            step = len(tool.fields) - 1
            self.db.set_state(uid, {"tool": tool.num, "step": step, "values": values})
            return [Reply("⚠️ " + esc(e.message(lang))), self._prompt(tool, lang, step, fav)]
        except Exception:
            log.exception("Tool %s failed", tool.num)  # inputs are deliberately not logged
            self.db.set_state(uid, None)
            return [Reply(t(lang, "error"), controls)]
        self.db.set_state(uid, None)
        return [Reply(result.text, controls, filename=result.filename, data=result.data,
                      is_photo=result.is_photo)]

    # ---------- saved lists ----------
    def _list_screen(self, uid, lang, tool):
        items = self.db.items(uid, tool.num)
        body, actions = tool.view(self._context(uid, lang), items)
        if not items:
            body = t(lang, "empty")
        rows = kb.grid([Btn(label, f"it:{action}:{item_id}") for item_id, action, label in actions], 4)
        rows += kb.grid([Btn(f"🗑 {n}", f"it:del:{i['id']}") for n, i in enumerate(self._shown(uid, lang, tool, items), 1)], 5)
        if items:
            rows.append([Btn(t(lang, "delete_all"), f"it:askclear:{tool.num}", "danger")])
        f = tool.fields[0]
        text = (f"<b>{esc(tool.name(lang))}</b>\n\n{body}\n\n{t(lang, 'add_hint')} "
                f"<i>{esc(f.bn if lang == 'bn' else f.en)}</i>")
        fav = tool.num in self.db.favorites(uid)
        rows += kb.tool_controls(tool, lang, fav, running=True)
        if len(text) > 4000:  # keep HTML valid: send long lists as a file
            import html, re
            plain = html.unescape(re.sub(r"</?(b|i)>", "", text))
            return Reply(f"<b>{esc(tool.name(lang))}</b>", rows, filename="list.txt", data=plain.encode())
        return Reply(text, rows)

    def _shown(self, uid, lang, tool, items):
        """Items in the same order as the numbers on screen."""
        ids = [i["id"] for i in items]
        if tool.en == "Daily Planner":
            day = datetime.now(ZoneInfo(self.db.user(uid)["tz"])).date().isoformat()
            return sorted((i for i in items if i["meta"]["date"] == day), key=lambda x: x["meta"]["time"])
        if tool.en == "Daily Expense Calculator":
            day = datetime.now(ZoneInfo(self.db.user(uid)["tz"])).date().isoformat()
            return [i for i in items if i["meta"]["date"] == day]
        if tool.en == "Event Countdown":
            return sorted(items, key=lambda x: x["meta"]["at"])
        return [i for i in items if i["id"] in ids]

    def _add_items(self, uid, lang, tool, text):
        try:
            rows = tool.func(self._context(uid, lang), text)
        except ToolError as e:
            return [Reply("⚠️ " + esc(e.message(lang)))]
        for title, meta in rows:
            if not self.db.add_item(uid, tool.num, title, meta):
                return [Reply(t(lang, "saved_full")), self._list_screen(uid, lang, tool)]
        return [self._list_screen(uid, lang, tool)]

    def _item_action(self, uid, lang, arg):
        action, _, raw = arg.partition(":")
        if action in ("askclear", "clear"):
            tool = BY_NUM[int(raw)]
            if tool.kind != "list":
                raise ValueError("not a list")
            if action == "askclear":
                return [Reply(t(lang, "delete_all") + "?", [[Btn(t(lang, "delete_all"), f"it:clear:{tool.num}", "danger")],
                                                            kb.home_row(lang, f"rs:{tool.num}")])]
            for i in self.db.items(uid, tool.num):
                self.db.delete_item(uid, i["id"])
        else:
            item = self.db.item(uid, int(raw))  # scoped to this user
            if not item:
                return [self.home(lang)]
            tool = BY_NUM[item["tool"]]
            meta = item["meta"]
            if action == "del":
                self.db.delete_item(uid, item["id"])
            elif action == "toggle" and "done" in meta:
                meta["done"] = not meta["done"]
                self.db.update_item(uid, item["id"], meta)
            elif action == "checkin" and "days" in meta:
                from tools.productivity_tools import habit_checkin
                habit_checkin(self._context(uid, lang), meta)
                self.db.update_item(uid, item["id"], meta)
            elif action in ("plus1", "plus10") and "target" in meta:
                meta["value"] += 1 if action == "plus1" else 10
                self.db.update_item(uid, item["id"], meta)
            else:
                raise ValueError("bad action")
        self.db.set_state(uid, {"tool": tool.num, "step": 0, "values": {}})
        screen = self._list_screen(uid, lang, tool)
        screen.edit = True
        return [screen]
