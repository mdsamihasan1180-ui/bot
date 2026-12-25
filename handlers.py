"""aiogram 3 adapter: Telegram updates -> Engine -> Telegram messages."""
import asyncio
import io
import logging
import time
from collections import defaultdict, deque

from aiogram import BaseMiddleware, Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.filters import Command, CommandStart
from aiogram.types import (BufferedInputFile, CallbackQuery, ErrorEvent, InlineKeyboardButton,
                           InlineKeyboardMarkup, Message, WebAppInfo)

import config
from engine import Engine, Reply
from translations import t

log = logging.getLogger("liveprobot.handlers")


def markup(rows):
    if not rows:
        return None
    keyboard = []
    for row in rows:
        keyboard.append([
            InlineKeyboardButton(
                text=b.text, callback_data=b.data,
                web_app=WebAppInfo(url=b.web_app) if b.web_app else None,
                **({"style": b.style} if b.style else {}))
            for b in row])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


async def _send_one(bot: Bot, chat_id: int, r: Reply, source: Message | None):
    kb = markup(r.buttons)
    if r.data is not None:
        file = BufferedInputFile(r.data, filename=r.filename)
        method = bot.send_photo if r.is_photo else bot.send_document
        await method(chat_id, file, caption=r.text if len(r.text) <= 1000 else None, reply_markup=kb)
        return
    if r.edit and source and source.text:
        try:
            await source.edit_text(r.text, reply_markup=kb)
            return
        except TelegramBadRequest as e:
            if "message is not modified" in str(e):
                return
    await bot.send_message(chat_id, r.text, reply_markup=kb)


async def send(bot: Bot, chat_id: int, replies: list[Reply], source: Message | None = None):
    for r in replies:
        try:
            await _send_one(bot, chat_id, r, source)
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after)
            await _send_one(bot, chat_id, r, source)


class RateLimit(BaseMiddleware):
    """Sliding window per user; also serialises each user's updates."""

    def __init__(self):
        self.hits = defaultdict(deque)
        self.warned = {}
        self.locks = defaultdict(asyncio.Lock)

    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if not user:
            return
        now = time.monotonic()
        q = self.hits[user.id]
        while q and now - q[0] > config.RATE_SECONDS:
            q.popleft()
        if len(q) >= config.RATE_REQUESTS:
            if now - self.warned.get(user.id, 0) > config.RATE_SECONDS:
                self.warned[user.id] = now
                text = t("bn", "rate") + "\n" + t("en", "rate")
                if isinstance(event, CallbackQuery):
                    await event.answer(text[:200], show_alert=True)
                else:
                    await event.answer(text)
            return
        q.append(now)
        async with self.locks[user.id]:
            return await handler(event, data)


def build_router(engine: Engine) -> Router:
    router = Router()
    # private chats only, so one user's data is never shown in a group
    router.message.filter(F.chat.type == "private")
    router.callback_query.filter(F.message.chat.type == "private")
    limiter = RateLimit()
    router.message.middleware(limiter)
    router.callback_query.middleware(limiter)

    def touch(user):
        engine.db.touch_user(user.id, user.username, user.first_name)

    async def reply(message: Message, replies):
        await send(message.bot, message.chat.id, replies)

    @router.message(CommandStart())
    async def start(message: Message):
        touch(message.from_user)
        await reply(message, engine.start(message.from_user.id))

    @router.message(Command("menu"))
    async def menu(message: Message):
        touch(message.from_user)
        await reply(message, engine.start(message.from_user.id))

    @router.message(Command("help", "search", "cancel", "settings"))
    async def commands(message: Message):
        touch(message.from_user)
        name = message.text.split()[0][1:].split("@")[0].lower()
        await reply(message, engine.callback(message.from_user.id, name))

    @router.message(F.document)
    async def document(message: Message):
        touch(message.from_user)
        doc = message.document
        size = doc.file_size or 0
        content = None
        if size <= config.MAX_UPLOAD:
            buf = io.BytesIO()  # memory only; the file name is never used as a path
            await message.bot.download(doc, destination=buf)
            content = buf.getvalue()
        await reply(message, engine.document(message.from_user.id, size, content))

    @router.message(F.text)
    async def text(message: Message):
        touch(message.from_user)
        await reply(message, engine.text(message.from_user.id, message.text))

    @router.message()
    async def other(message: Message):
        touch(message.from_user)
        lang = engine.db.user(message.from_user.id)["lang"]
        await message.answer(t(lang, "send_text"))

    @router.callback_query()
    async def callback(query: CallbackQuery):
        await query.answer()
        if not query.data:
            return
        touch(query.from_user)
        source = query.message if isinstance(query.message, Message) else None
        await send(query.bot, query.from_user.id, engine.callback(query.from_user.id, query.data), source)

    @router.errors()
    async def errors(event: ErrorEvent):
        log.error("Update failed: %s", type(event.exception).__name__, exc_info=event.exception)
        upd = event.update
        target = upd.message or (upd.callback_query and upd.callback_query.message)
        if target:
            try:
                await target.answer(t("bn", "error") + "\n" + t("en", "error"))
            except Exception:
                log.warning("Could not report the error to the user")
        return True

    return router
