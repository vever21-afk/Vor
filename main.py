import os
import logging
import asyncio
from fastapi import FastAPI, Request
import uvicorn
from aiogram import Bot, Dispatcher, F
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import CommandStart
from aiogram.types import Message

from .config import settings
from .gpt import call_gpt, transcribe_audio

logging.basicConfig(level=logging.INFO)

if not settings.bot_token:
    raise RuntimeError("BOT_TOKEN is empty — проверь файл .env")

bot = Bot(settings.bot_token)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()

@dp.message(CommandStart())
async def start(m: Message):
    await m.answer("Привет! Я работаю на вебхуках (Render) или локально в polling. Напиши текст или пришли voice.")

@dp.message(F.voice)
async def handle_voice(m: Message):
    import os
    from tempfile import NamedTemporaryFile
    tmp = NamedTemporaryFile(delete=False, suffix=".ogg")
    await m.bot.download(m.voice.file_id, tmp)
    tmp.close()
    try:
        text = await transcribe_audio(tmp.name)
        reply = await call_gpt([{"role": "user", "content": text}])
        await m.answer(f"🗣️ Распознал: «{text}»\n\n{reply}")
    finally:
        try:
            os.remove(tmp.name)
        except Exception:
            pass

@dp.message()
async def dialog(m: Message):
    reply = await call_gpt([{"role": "user", "content": m.text or ""}])
    await m.answer(reply)

@app.on_event("startup")
async def on_startup():
    mode = "webhook" if settings.is_render() else (settings.mode or "polling")
    if mode == "webhook":
        base_url = os.getenv("RENDER_EXTERNAL_URL") or settings.webhook_url
        if not base_url:
            logging.error("No base URL for webhook. Set RENDER_EXTERNAL_URL or WEBHOOK_URL.")
            return
        webhook_url = f"{base_url}/webhook/{settings.webhook_secret}"
        await bot.set_webhook(webhook_url, drop_pending_updates=True)
        logging.info(f"Webhook set to: {webhook_url}")
    else:
        async def _poll():
            try:
                await bot.delete_webhook(drop_pending_updates=True)
            except Exception:
                pass
        # запуск polling в фоне
            logging.info("Starting polling...")
            await dp.start_polling(bot, close_bot_session=True)
        asyncio.get_event_loop().create_task(_poll())

@app.on_event("shutdown")
async def on_shutdown():
    try:
        await bot.delete_webhook(drop_pending_updates=False)
    except Exception:
        pass

@app.post("/webhook/{secret}")
async def tg_webhook(secret: str, request: Request):
    if secret != settings.webhook_secret:
        return {"ok": False, "error": "forbidden"}
    update = await request.json()
    logging.info("WEBHOOK UPDATE: %s", str(update)[:500])
    await dp.feed_webhook_update(bot, update)
    return {"ok": True}

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.get("/diag")
async def diag():
    v = os.getenv("OPENAI_API_KEY")
    return {"has_key": bool(v), "prefix": (v[:6] if v else None), "len": (len(v) if v else 0)}

if __name__ == "__main__":
    port = int(os.getenv("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
