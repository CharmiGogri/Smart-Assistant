# Setup Guide

## 1. Supabase

1. Go to https://supabase.com → New project
2. Open SQL Editor → paste contents of `backend/supabase_schema.sql` → Run
3. Go to Project Settings → API → copy:
   - Project URL → `SUPABASE_URL`
   - anon/public key → `SUPABASE_ANON_KEY`
   - service_role key → `SUPABASE_SERVICE_KEY`

## 2. Telegram Bot

1. Message @BotFather on Telegram → `/newbot`
2. Copy the token → `TELEGRAM_BOT_TOKEN`
3. After deploying to Render, register the webhook:
   ```
   curl -X POST https://api.telegram.org/bot<TOKEN>/setWebhook \
     -d url=https://your-render-app.onrender.com/webhook/<TOKEN_SUFFIX>
   ```
   TOKEN_SUFFIX = everything after the colon in your bot token

## 3. Groq API

1. Go to https://console.groq.com → API Keys → Create
2. Copy key → `GROQ_API_KEY`

## 4. Google OAuth

1. Go to https://console.cloud.google.com
2. Create a project → APIs & Services → Credentials
3. Create OAuth 2.0 Client ID (Web application)
4. Add Authorized JavaScript origins:
   - `http://localhost:3000`
   - `https://your-vercel-app.vercel.app`
5. Copy Client ID → `NEXT_PUBLIC_GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_ID`
6. Copy Client Secret → `GOOGLE_CLIENT_SECRET`

## 5. Backend (Render)

1. Push `backend/` folder to a GitHub repo
2. Go to https://render.com → New Web Service
3. Connect repo, set:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add all env vars from `.env.example`
5. Set `FRONTEND_URL` to your Vercel URL
6. Set `SUPERADMIN_EMAIL` to your Google email

## 6. Frontend (Vercel)

1. Push `frontend/` folder to a GitHub repo
2. Go to https://vercel.com → New Project → Import repo
3. Add env vars:
   - `NEXT_PUBLIC_API_URL` = your Render URL (e.g. https://nutrition-assistant-api.onrender.com)
   - `NEXT_PUBLIC_GOOGLE_CLIENT_ID` = your Google Client ID

## 7. UptimeRobot (keep Render awake)

1. Go to https://uptimerobot.com → Add Monitor
2. Type: HTTP(s)
3. URL: `https://your-render-app.onrender.com/health`
4. Interval: 5 minutes

## 8. Register Telegram Webhook

After backend is live on Render:
```bash
curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=https://your-render-app.onrender.com/webhook/<TOKEN_SUFFIX>"
```

## Local Development

### Backend
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # fill in values
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
cp .env.local.example .env.local   # fill in values
npm run dev
```
