"""Mini App web server and ad providers.

adsgram : the AdsGram SDK shows the ad inside the Mini App and counts impressions/clicks itself.
direct  : AD_API_URL (with AD_API_KEY) returns a creative as JSON; see README for the contract.
"""
import hashlib
import hmac
import json
import logging
import time
from urllib.parse import parse_qsl

import config

log = logging.getLogger("liveprobot.ads")


def validate_init_data(init_data: str, bot_token: str, max_age: int = 3600) -> int | None:
    """Verify Telegram WebApp initData and return the user id, or None."""
    try:
        pairs = dict(parse_qsl(init_data, strict_parsing=True))
        received = pairs.pop("hash")
        check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, received):
            return None
        if not -60 <= time.time() - int(pairs["auth_date"]) <= max_age:
            return None
        return int(json.loads(pairs["user"])["id"])
    except (ValueError, KeyError, TypeError):
        return None


def check_completion(session, uid: int, outcome: str, now: float | None = None) -> str | None:
    """Return an error code, or None when the session may be completed."""
    now = now or time.time()
    if not session or session["user_id"] != uid:
        return "invalid"
    if session["done"]:
        return "used"
    if now - session["created"] > 3600:
        return "expired"
    if outcome == "noad":                     # provider had no ad: never trap the user
        return None
    if outcome != "watched" or not session["shown"]:
        return "invalid"
    if now - session["shown"] < config.AD_COUNTDOWN - 0.5:
        return "too_early"
    return None


def clean_creative(data) -> dict | None:
    """Accept only the expected fields, with https links."""
    if not isinstance(data, dict):
        return None
    out = {}
    for key in ("title", "text", "button_text", "image_url", "click_url", "impression_url"):
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            if key.endswith("_url") and not value.startswith("https://"):
                continue
            out[key] = value[:600]
    return out if out.get("title") or out.get("text") or out.get("image_url") else None


async def fetch_creative(http, uid: int, lang: str) -> dict | None:
    try:
        async with http.get(config.AD_API_URL, params={"user_id": str(uid), "language": lang},
                            headers={"Authorization": f"Bearer {config.AD_API_KEY}"}) as r:
            if r.status != 200:
                return None
            return clean_creative(await r.json(content_type=None))
    except Exception as e:  # network errors must not block the user
        log.warning("Ad provider error: %s", type(e).__name__)
        return None


def create_app(db, deliver):
    """deliver(uid, target) sends the chosen tool to the chat."""
    from aiohttp import ClientSession, ClientTimeout, web

    static = config.BASE / "miniapp"

    async def session_of(request):
        try:
            body = await request.json()
            uid = validate_init_data(str(body["initData"]), config.BOT_TOKEN)
            token = str(body["session"])[:64]
        except (ValueError, KeyError, TypeError):
            raise web.HTTPBadRequest()
        session = db.ad_session(token)
        if uid is None or not session or session["user_id"] != uid:
            raise web.HTTPForbidden()
        return body, uid, token, session

    async def ad(request):
        _, uid, token, session = await session_of(request)
        lang = db.user(uid)["lang"] or "en"
        base = {"provider": config.AD_PROVIDER, "lang": lang, "seconds": config.AD_COUNTDOWN,
                "required": config.AD_REQUIRED, "done": bool(session["done"])}
        if config.AD_PROVIDER == "adsgram":
            base.update(sdk=config.AD_SDK_URL, blockId=config.AD_BLOCK_ID)
        elif config.AD_PROVIDER == "direct":
            creative = await fetch_creative(request.app["http"], uid, lang)
            if creative:
                db.mark_ad_shown(token, json.dumps(creative))
                base["creative"] = {k: v for k, v in creative.items() if k != "impression_url"}
        return web.json_response(base)

    async def event(request):
        body, _, token, session = await session_of(request)
        kind = body.get("kind")
        if session["done"] or kind not in ("shown", "impression", "click"):
            return web.json_response({"ok": False})
        if kind == "shown":
            db.mark_ad_shown(token)
        elif db.ad_event(token, kind) and kind == "impression" and session["creative"]:
            url = json.loads(session["creative"]).get("impression_url")
            if url:  # reported once, only after the creative was visible
                try:
                    async with request.app["http"].get(url) as r:
                        await r.read()
                except Exception as e:
                    log.warning("Impression report failed: %s", type(e).__name__)
        return web.json_response({"ok": True})

    async def complete(request):
        body, uid, token, session = await session_of(request)
        error = check_completion(session, uid, body.get("outcome"))
        if not error and not db.finish_ad(token):
            error = "used"
        if error:
            return web.json_response({"ok": False, "error": error}, status=409)
        await deliver(uid, session["target"])
        return web.json_response({"ok": True})

    def page(name):
        async def handler(_):
            return web.FileResponse(static / name, headers={"Cache-Control": "no-cache"})
        return handler

    async def context(app):
        app["http"] = ClientSession(timeout=ClientTimeout(total=8))
        yield
        await app["http"].close()

    async def health(_):
        return web.json_response({"status": "ok"})

    app = web.Application(client_max_size=16 * 1024)
    app.cleanup_ctx.append(context)
    app.add_routes([web.get("/", page("index.html")), web.get("/style.css", page("style.css")),
                    web.get("/app.js", page("app.js")), web.get("/health", health),
                    web.post("/api/ad", ad), web.post("/api/event", event),
                    web.post("/api/complete", complete)])
    return app
