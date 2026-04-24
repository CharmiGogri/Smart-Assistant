# Setup Guide

## 1. Telegram Bot

1. Message @BotFather on Telegram → `/newbot`
2. Copy the token → `TELEGRAM_BOT_TOKEN`

## 2. Google OAuth

1. Go to https://console.cloud.google.com
2. Create a project → APIs & Services → Credentials
3. Create OAuth 2.0 Client ID (Web application)
4. Add Authorized JavaScript origins:
   - `http://localhost:3000`
   - `https://your-vercel-app.vercel.app`
5. Copy Client ID → `NEXT_PUBLIC_GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_ID`
6. Copy Client Secret → `GOOGLE_CLIENT_SECRET`

## 3. Backend (Render)

1. Push code to GitHub
2. Go to https://render.com → New → PostgreSQL
   - Name: `nutrition-db`, Plan: Free → Create
3. New → Web Service → Connect repo → select `backend/` folder
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add env vars:
   - `DATABASE_URL` → copy Internal Database URL from the PostgreSQL service
   - `TELEGRAM_BOT_TOKEN`
   - `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`
   - `JWT_SECRET` (any random 32+ char string)
   - `FRONTEND_URL` → your Vercel URL
   - `SUPERADMIN_EMAIL` → your Google email (gets superadmin on first login)
   - `GROQ_API_KEY` → optional, can also be set from admin panel after deploy

> Tables are created automatically on first startup — no migration needed.

## 4. Frontend (Vercel)

1. Go to https://vercel.com → New Project → Import `frontend/` folder
2. Add env vars:
   - `NEXT_PUBLIC_API_URL` = your Render web service URL
   - `NEXT_PUBLIC_GOOGLE_CLIENT_ID` = your Google Client ID

## 5. Register Telegram Webhook

After backend is live:
```bash
./scripts/register_webhook.sh
# or manually:
curl "https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://your-render-app.onrender.com/webhook/<TOKEN_SUFFIX>"
```
TOKEN_SUFFIX = everything after the `:` in your bot token

## 6. Set Groq API Key

Two options:
- **Env var**: Set `GROQ_API_KEY` in Render dashboard
- **Admin panel**: Log in → Configuration page → enter key (takes priority over env var)

Get your key at https://console.groq.com → API Keys (free tier)

## 7. UptimeRobot (keep Render awake)

1. https://uptimerobot.com → Add Monitor
2. URL: `https://your-render-app.onrender.com/health`
3. Interval: 5 minutes

## Local Development

### Backend
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # fill in values, set DATABASE_URL=sqlite+aiosqlite:///./dev.db
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
cp .env.local.example .env.local
npm run dev
```
