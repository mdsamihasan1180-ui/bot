"""Keyboard layouts as plain data; handlers.py turns them into aiogram markup."""
from dataclasses import dataclass

import config
from tool_registry import CATEGORIES, by_category
from translations import t


@dataclass(frozen=True)
class Btn:
    text: str
    data: str | None = None
    style: str | None = None     # primary | success | danger
    web_app: str | None = None


def grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def home_row(lang, back: str | None = None):
    row = [Btn(t(lang, "back"), back)] if back else []
    return row + [Btn(t(lang, "home"), "home")]


def languages():
    return [[Btn("🇧🇩 বাংলা", "lang:bn", "success"), Btn("🇬🇧 English", "lang:en", "primary")]]


def main_menu(lang):
    cats = [Btn(f"{icon} {bn if lang == 'bn' else en}", f"cat:{key}")
            for key, (icon, bn, en) in CATEGORIES.items()]
    rows = grid(cats)
    rows.append([Btn(t(lang, "search"), "search", "primary")])
    rows.append([Btn(t(lang, "favorites"), "favs"), Btn(t(lang, "recent"), "recent")])
    rows.append([Btn(t(lang, "profile"), "profile"), Btn(t(lang, "settings"), "settings")])
    rows.append([Btn(t(lang, "help"), "help"), Btn(t(lang, "about"), "about")])
    return rows


def tool_buttons(tools, lang):
    return grid([Btn(tool.name(lang), f"t:{tool.num}") for tool in tools])


def category(cat, page, lang):
    tools = by_category(cat)
    pages = max(1, -(-len(tools) // config.PER_PAGE))
    page = max(0, min(page, pages - 1))
    rows = tool_buttons(tools[page * config.PER_PAGE:(page + 1) * config.PER_PAGE], lang)
    nav = []
    if page > 0:
        nav.append(Btn(t(lang, "prev"), f"nc:{cat}:{page - 1}"))
    if page < pages - 1:
        nav.append(Btn(t(lang, "next"), f"nc:{cat}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append(home_row(lang, "home"))
    return rows, page, pages


def tool_controls(tool, lang, is_favorite, running=False):
    """Buttons under a tool prompt (running) or under its result."""
    fav = Btn(t(lang, "fav_remove" if is_favorite else "fav_add"), f"fav:{tool.num}")
    first = [Btn(t(lang, "restart"), f"rs:{tool.num}", "success"), fav]
    second = [Btn(t(lang, "back"), f"nc:{tool.cat}:0")]
    if running:
        second.append(Btn(t(lang, "cancel"), "cancel", "danger"))
    second += [Btn(t(lang, "help"), "help"), Btn(t(lang, "home"), "home")]
    return [first, second]
