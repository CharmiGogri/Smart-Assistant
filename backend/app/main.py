from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from telegram import Update
from app.config import get_settings
from app.database import create_tables
from app.services.bot import build_application
from app.routers import auth, transcriptions, settings, users, stats, config

telegram_app = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global telegram_app
    await create_tables()
    token = get_settings().telegram_bot_token
    if token and not token.startswith("PLACEHOLDER"):
        try:
            telegram_app = build_application()
            await telegram_app.initialize()
            await telegram_app.start()
        except Exception as e:
            print(f"[WARN] Telegram bot failed to start: {e}")
            telegram_app = None
    else:
        print("[WARN] TELEGRAM_BOT_TOKEN not set — bot disabled until token is configured")
    yield
    if telegram_app:
        await telegram_app.stop()
        await telegram_app.shutdown()


app = FastAPI(title="Nutrition Assistant API", lifespan=lifespan)

cfg = get_settings()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.frontend_url, "https://*.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(transcriptions.router)
app.include_router(settings.router)
app.include_router(users.router)
app.include_router(stats.router)
app.include_router(config.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/webhook/{token}")
async def telegram_webhook(token: str, request: Request):
    if not telegram_app:
        raise HTTPException(status_code=503, detail="Bot not configured")
    settings = get_settings()
    if token != settings.telegram_bot_token.split(":")[1]:
        raise HTTPException(status_code=403, detail="Forbidden")
    data = await request.json()
    update = Update.de_json(data, telegram_app.bot)
    await telegram_app.process_update(update)
    return Response(status_code=200)
