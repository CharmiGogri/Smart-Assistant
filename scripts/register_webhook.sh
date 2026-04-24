#!/usr/bin/env bash
# Usage: ./scripts/register_webhook.sh
# Reads TELEGRAM_BOT_TOKEN and RENDER_URL from .env or environment.

set -euo pipefail

if [ -f "backend/.env" ]; then
  export $(grep -v '^#' backend/.env | xargs)
fi

if [ -z "${TELEGRAM_BOT_TOKEN:-}" ]; then
  echo "Error: TELEGRAM_BOT_TOKEN is not set"
  exit 1
fi

if [ -z "${RENDER_URL:-}" ]; then
  echo "Error: RENDER_URL is not set (e.g. https://your-app.onrender.com)"
  exit 1
fi

TOKEN_SUFFIX="${TELEGRAM_BOT_TOKEN##*:}"
WEBHOOK_URL="${RENDER_URL}/webhook/${TOKEN_SUFFIX}"

echo "Registering webhook: ${WEBHOOK_URL}"

RESPONSE=$(curl -s -X POST \
  "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/setWebhook" \
  -d "url=${WEBHOOK_URL}")

echo "${RESPONSE}" | python3 -c "
import sys, json
r = json.load(sys.stdin)
if r.get('ok'):
    print('Webhook registered successfully.')
else:
    print(f'Failed: {r}')
    sys.exit(1)
"
