# Telegram maintenance agent (100% free)

Reads Telegram messages -> if one mentions maintenance, calls your API to turn
maintenance ON and auto-OFF after 1 hour. A "maintenance completed" message turns it OFF early.

## Setup
1. Telegram: talk to @BotFather -> `/newbot` -> copy the token.
   - Group: add the bot, and in BotFather `/setprivacy` -> Disable.
   - Channel: add the bot as admin.
2. Run (Python 3, no installs):
```
export TELEGRAM_BOT_TOKEN=...
export MAINT_ON_URL=https://your-api/maintenance/on
export MAINT_OFF_URL=https://your-api/maintenance/off
export MAINT_API_AUTH="Bearer <token>"      # optional
export ALLOWED_CHAT_IDS=-100123456          # optional but recommended
python3 agent.py
```
Test without calling your API: `DRY_RUN=1 python3 agent.py`.

## Free hosting
GitHub Actions cron is not suited to 24/7 polling; use Oracle Cloud Always Free VM,
a spare PC/Raspberry Pi, or Fly.io/Render free tiers.
Note: the timer lives in memory; if the process restarts mid-window the auto-OFF is lost.
