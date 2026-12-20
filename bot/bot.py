"""
Telegram-бот для приёма email-адресов и записи их в Google Sheet (лист "Задача 2").

Запуск:
    set TELEGRAM_BOT_TOKEN=123:abc
    set SHEET_WEBHOOK_URL=https://script.google.com/macros/s/.../exec
    python bot.py

Без SHEET_WEBHOOK_URL бот пишет в локальный файл emails.csv (режим отладки).
Требуется только стандартная библиотека + requests (или urllib).
"""
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
WEBHOOK = os.environ.get("SHEET_WEBHOOK_URL", "")
CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails.csv")

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
API = f"https://api.telegram.org/bot{TOKEN}"


def tg(method: str, **params):
    url = f"{API}/{method}?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def send(chat_id: int, text: str):
    try:
        tg("sendMessage", chat_id=chat_id, text=text)
    except Exception as e:  # noqa: BLE001
        print("send error:", e, file=sys.stderr)


def store(email: str, user: str, chat_id: int) -> str:
    row = {"date": datetime.now().isoformat(timespec="seconds"), "email": email, "user": user, "chat_id": chat_id}
    if WEBHOOK:
        data = json.dumps(row).encode("utf-8")
        req = urllib.request.Request(WEBHOOK, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            r.read()
        return "sheet"
    new = not os.path.exists(CSV_PATH)
    with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    return "csv"


def handle(update: dict) -> str | None:
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return None
    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    if not text:
        send(chat_id, "Пришлите email, я запишу его в таблицу.")
        return None
    if text.startswith("/"):
        if text.startswith("/start"):
            send(chat_id, "Привет! Отправьте любой email – он попадёт в Google Sheet на лист «Задача 2».")
        return None
    if not EMAIL_RE.match(text):
        send(chat_id, "Это не похоже на email. Пример: name@example.com")
        return None
    user = msg.get("from", {}).get("username") or msg.get("from", {}).get("first_name") or "unknown"
    where = store(text, user, chat_id)
    send(chat_id, f"Записал: {text} ✅" if where == "sheet" else f"Записал локально: {text} (режим отладки)")
    return text


def poll_forever():
    offset = 0
    print("bot started, polling…")
    while True:
        try:
            data = tg("getUpdates", offset=offset, timeout=30)
        except Exception as e:  # noqa: BLE001
            print("poll error:", e, file=sys.stderr)
            time.sleep(3)
            continue
        for upd in data.get("result", []):
            offset = upd["update_id"] + 1
            try:
                handle(upd)
            except Exception as e:  # noqa: BLE001
                print("handle error:", e, file=sys.stderr)


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("TELEGRAM_BOT_TOKEN не задан")
    if "--once" in sys.argv:  # отладочный режим: обработать один update из stdin
        print(handle(json.loads(sys.stdin.read())))
    else:
        poll_forever()
