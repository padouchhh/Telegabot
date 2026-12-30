"""Mini App «подписчику»: Telegram-бот + раздача страницы с розой.

Переменные окружения:
  BOT_TOKEN       токен от @BotFather (без него поднимется только страница для просмотра)
  PUBLIC_URL      публичный https-адрес сервиса (на Render берётся из RENDER_EXTERNAL_URL)
  WEBHOOK_SECRET  секрет для проверки, что вебхук пришёл от Telegram (иначе генерируется)
  BOT_MODE        webhook (по умолчанию, если есть PUBLIC_URL) или polling
  PORT            порт сервиса (по умолчанию 8000)
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import secrets
from pathlib import Path

import aiohttp
from aiohttp import web

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("rose")

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "web" / "index.html"
PORT = int(os.environ.get("PORT", "8000"))
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
PUBLIC_URL = (os.environ.get("PUBLIC_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "").strip() or secrets.token_urlsafe(24)
API = f"https://api.telegram.org/bot{BOT_TOKEN}/"

BOT_TEXT = "<b><i>подписчику</i></b> 🫰"


def app_url() -> str:
    return f"{PUBLIC_URL}/app" if PUBLIC_URL else ""


def start_keyboard() -> dict:
    return {
        "inline_keyboard": [[
            {"text": "открыть", "web_app": {"url": app_url()}},
        ]]
    }


async def tg_call(session: aiohttp.ClientSession, method: str, **payload) -> dict:
    async with session.post(API + method, json=payload) as resp:
        data = await resp.json(content_type=None)
    if not data.get("ok"):
        log.warning("Telegram API %s -> %s", method, data)
    return data


async def handle_update(session: aiohttp.ClientSession, update: dict) -> None:
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()
    if not chat_id or not text.startswith("/start"):
        return
    if not app_url().startswith("https://"):
        await tg_call(session, "sendMessage", chat_id=chat_id,
                      text="Привет! Чтобы открыть розу, сервису нужен публичный https-адрес (PUBLIC_URL).")
        return
    await tg_call(session, "sendMessage", chat_id=chat_id, text=BOT_TEXT,
                  parse_mode="HTML", reply_markup=start_keyboard())
    log.info("sent rose button to chat %s", chat_id)


# ----------------------------- HTTP -----------------------------

async def index(request: web.Request) -> web.StreamResponse:
    resp = web.FileResponse(INDEX, headers={"Cache-Control": "no-store", "Content-Type": "text/html; charset=utf-8"})
    return resp


async def favicon(_: web.Request) -> web.StreamResponse:
    return web.Response(status=204)


async def healthz(_: web.Request) -> web.StreamResponse:
    return web.Response(text="ok")


async def webhook(request: web.Request) -> web.StreamResponse:
    if WEBHOOK_SECRET and request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        raise web.HTTPUnauthorized()
    try:
        update = await request.json()
    except Exception:
        return web.Response(text="bad request", status=400)
    session: aiohttp.ClientSession = request.app["session"]
    asyncio.create_task(handle_update(session, update))
    return web.Response(text="ok")


# ----------------------------- запуск -----------------------------

async def setup_webhook(session: aiohttp.ClientSession) -> None:
    url = f"{PUBLIC_URL}/webhook"
    if PUBLIC_URL.startswith("https://"):
        data = await tg_call(session, "setWebhook", url=url, secret_token=WEBHOOK_SECRET,
                             allowed_updates=["message"], drop_pending_updates=True)
        log.info("setWebhook %s -> ok=%s %s", url, data.get("ok"), data.get("description", ""))
    else:
        log.warning("PUBLIC_URL не задан или не https — вебхук не установлен, бот отвечать не будет")


async def polling_loop(app: web.Application) -> None:
    session: aiohttp.ClientSession = app["session"]
    offset = 0
    log.info("polling mode: getUpdates")
    while True:
        try:
            data = await tg_call(session, "getUpdates", offset=offset, timeout=25, allowed_updates=["message"])
            for upd in data.get("result", []):
                offset = max(offset, upd["update_id"] + 1)
                await handle_update(session, upd)
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # сеть моргнула — пробуем ещё раз
            log.warning("polling error: %s", exc)
            await asyncio.sleep(3)


async def on_startup(app: web.Application) -> None:
    app["session"] = aiohttp.ClientSession()
    if not BOT_TOKEN:
        log.warning("BOT_TOKEN не задан: работает только страница /app (режим предпросмотра)")
        return
    mode = os.environ.get("BOT_MODE", "webhook" if PUBLIC_URL.startswith("https://") else "polling").strip().lower()
    if mode == "polling":
        await tg_call(app["session"], "deleteWebhook", drop_pending_updates=True)
        app["poller"] = asyncio.create_task(polling_loop(app))
    else:
        await setup_webhook(app["session"])


async def on_cleanup(app: web.Application) -> None:
    poller = app.get("poller")
    if poller:
        poller.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await poller
    session = app.get("session")
    if session:
        await session.close()


def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/app", index)
    app.router.add_get("/app/", index)
    app.router.add_get("/favicon.ico", favicon)
    app.router.add_get("/healthz", healthz)
    app.router.add_post("/webhook", webhook)
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app


if __name__ == "__main__":
    web.run_app(create_app(), host="0.0.0.0", port=PORT, print=None)
