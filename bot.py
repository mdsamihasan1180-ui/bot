"""LiveProBot entry point: polling, Mini App server, timers and backups."""
import asyncio
import logging
import sys
from logging.handlers import RotatingFileHandler

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import BotCommand
from aiohttp import web

import config
from advertisements import create_app
from database import Database
from engine import Engine
from handlers import build_router, send

log = logging.getLogger("liveprobot")


def setup_logging():
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    handlers = [logging.StreamHandler(),
                RotatingFileHandler(config.LOG_DIR / "bot.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8")]
    logging.basicConfig(level=logging.INFO, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)  # URLs carry session tokens


async def timer_loop(bot: Bot, db: Database):
    while True:
        try:
            for row in db.due_timers():
                try:
                    await bot.send_message(row["user_id"], row["message"])
                except TelegramForbiddenError:
                    pass  # user blocked the bot
                db.delete_timer(row["id"])
        except Exception:
            log.exception("Timer loop error")  # undelivered timers are retried
        await asyncio.sleep(5)


async def backup_loop(db: Database):
    while True:
        try:
            log.info("Backup written: %s", db.backup().name)
        except Exception:
            log.exception("Backup failed")
        await asyncio.sleep(config.BACKUP_HOURS * 3600)


async def main():
    setup_logging()
    if not config.BOT_TOKEN:
        sys.exit("BOT_TOKEN is not set. Copy .env.example to .env and fill it in.")
    db = Database()
    engine = Engine(db)
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()
    dp.include_router(build_router(engine))

    async def deliver(uid: int, target: str):
        await send(bot, uid, engine.after_ad(uid, target))

    runner = web.AppRunner(create_app(db, deliver))
    await runner.setup()
    await web.TCPSite(runner, config.WEB_HOST, config.WEB_PORT).start()
    log.info("Mini App server on %s:%s; ads %s", config.WEB_HOST, config.WEB_PORT,
             "ON" if config.ads_enabled() else "OFF")

    tasks = [asyncio.create_task(timer_loop(bot, db)), asyncio.create_task(backup_loop(db))]
    try:
        await bot.set_my_commands([BotCommand(command="start", description="Start / শুরু"),
                                   BotCommand(command="menu", description="Main menu / মেনু"),
                                   BotCommand(command="search", description="Search tools / খুঁজুন"),
                                   BotCommand(command="settings", description="Settings / সেটিংস"),
                                   BotCommand(command="cancel", description="Cancel / বাতিল"),
                                   BotCommand(command="help", description="Help / সাহায্য")])
        await bot.set_my_description("All Your Daily Tools in One Place.")
        await bot.delete_webhook()
        await dp.start_polling(bot)
    finally:
        for task in tasks:
            task.cancel()
        await runner.cleanup()
        db.backup()
        db.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
