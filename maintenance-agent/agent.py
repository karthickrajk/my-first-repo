#!/usr/bin/env python3
"""Free Telegram -> maintenance-mode agent (stdlib only, no paid services).

Reads messages via the Telegram Bot API (long polling). If a message says
maintenance is starting, it calls your API to turn maintenance ON and schedules
an automatic OFF after MAINT_MINUTES (default 60). If a message says maintenance
is finished, it turns it OFF immediately.
"""
import json, os, re, threading, time, urllib.request

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ON_URL = os.environ["MAINT_ON_URL"]        # e.g. https://api.example.com/maintenance/on
OFF_URL = os.environ["MAINT_OFF_URL"]      # e.g. https://api.example.com/maintenance/off
API_METHOD = os.environ.get("MAINT_HTTP_METHOD", "POST")
API_AUTH = os.environ.get("MAINT_API_AUTH", "")  # full header value, e.g. "Bearer abc123"
MINUTES = int(os.environ.get("MAINT_MINUTES", "60"))
ALLOWED_CHATS = {c for c in os.environ.get("ALLOWED_CHAT_IDS", "").split(",") if c.strip()}
DRY_RUN = os.environ.get("DRY_RUN") == "1"

# Order matters: "finished" is checked first so "maintenance completed" isn't read as a start.
END_RE = re.compile(r"maintenance.{0,30}(complete|completed|done|finished|over|ended|back to normal)|"
                    r"(end|stop|cancel|finish)\w*.{0,15}maintenance", re.I)
START_RE = re.compile(r"maintenance|under repair|scheduled downtime|going down for|down for upgrade", re.I)

_timer = None
_lock = threading.Lock()


def call_api(url):
    print(f"[api] {API_METHOD} {url}")
    if DRY_RUN:
        return
    req = urllib.request.Request(url, method=API_METHOD, data=b"{}" if API_METHOD != "GET" else None)
    req.add_header("Content-Type", "application/json")
    if API_AUTH:
        req.add_header("Authorization", API_AUTH)
    with urllib.request.urlopen(req, timeout=20) as r:
        print("[api] status", r.status)


def maintenance_off(reason):
    global _timer
    with _lock:
        if _timer:
            _timer.cancel()
            _timer = None
    print(f"[agent] OFF ({reason})")
    call_api(OFF_URL)


def maintenance_on():
    global _timer
    with _lock:
        if _timer:
            _timer.cancel()  # restart the 1-hour window on a new notice
        call_api(ON_URL)
        _timer = threading.Timer(MINUTES * 60, maintenance_off, args=("auto-expiry",))
        _timer.daemon = True
        _timer.start()
    print(f"[agent] ON for {MINUTES} min")


def handle(text):
    if END_RE.search(text):
        maintenance_off("end message")
    elif START_RE.search(text):
        maintenance_on()


def tg(method, **params):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = json.dumps(params).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def main():
    offset = None
    print("[agent] running; waiting for messages")
    while True:
        try:
            res = tg("getUpdates", offset=offset, timeout=50,
                     allowed_updates=["message", "channel_post"])
            for u in res.get("result", []):
                offset = u["update_id"] + 1
                m = u.get("message") or u.get("channel_post") or {}
                if ALLOWED_CHATS and str(m.get("chat", {}).get("id")) not in ALLOWED_CHATS:
                    continue
                text = m.get("text") or m.get("caption") or ""
                if text:
                    print("[msg]", text[:80])
                    handle(text)
        except Exception as e:
            print("[error]", e)
            time.sleep(5)


if __name__ == "__main__":
    main()
