# telegram_monitor.py — Telegram-мониторинг ПК
# pip install requests psutil pillow pyinstaller

import os
import time
import requests
import psutil
from PIL import ImageGrab
from threading import Thread

# ============================================================
# НАСТРОЙКИ (впиши свои)
# ============================================================

TELEGRAM_TOKEN = "9238014982:AAE5CTqKZYcsYu_A2OM8qY9XFDkkuBVgEYI" 
TELEGRAM_CHAT_ID = "8793127792"

AUTO_INTERVAL = 30        # интервал авто-скриншотов (сек)
AUTO_ENABLED = False      # авто-скриншоты выключены по умолчанию

# ============================================================
# ЛОГИКА
# ============================================================

API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
last_update_id = 0


def send_message(text: str):
    try:
        requests.post(f"{API}/sendMessage", data={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
        }, timeout=10)
    except Exception as e:
        print(f"Ошибка sendMessage: {e}")


def send_photo(path: str):
    try:
        with open(path, "rb") as f:
            requests.post(f"{API}/sendPhoto", data={
                "chat_id": TELEGRAM_CHAT_ID,
            }, files={"photo": f}, timeout=20)
    except Exception as e:
        print(f"Ошибка sendPhoto: {e}")


def take_screenshot() -> str:
    path = "screen.png"
    ImageGrab.grab().save(path)
    return path


def get_stats() -> str:
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    return (
        f"<b>Статистика ПК</b>\n"
        f"CPU: {cpu}%\n"
        f"RAM: {mem.percent}% ({mem.used // (1024**2)} МБ / {mem.total // (1024**2)} МБ)"
    )


def get_processes() -> str:
    procs = []
    for p in psutil.process_iter(['name', 'cpu_percent']):
        try:
            procs.append((p.info['name'], p.info['cpu_percent'] or 0))
        except Exception:
            pass
    procs.sort(key=lambda x: x[1], reverse=True)
    lines = [f"<b>Топ процессов:</b>"]
    for name, cpu in procs[:20]:
        lines.append(f"{name} — {cpu:.1f}%")
    return "\n".join(lines)


def get_ip() -> str:
    try:
        r = requests.get("https://api.ipify.org", timeout=10)
        return f"IP: {r.text}"
    except Exception as e:
        return f"Не удалось получить IP: {e}"


# ---------- Обработка команд ----------

def handle_command(text: str):
    global AUTO_ENABLED

    if text == "/start":
        send_message("Бот запущен. Команды: /screen, /proc, /stat, /ip, /auto_on, /auto_off")

    elif text == "/screen":
        send_message("Делаю скриншот...")
        path = take_screenshot()
        send_photo(path)

    elif text == "/stat":
        send_message(get_stats())

    elif text == "/proc":
        send_message(get_processes())

    elif text == "/ip":
        send_message(get_ip())

    elif text == "/auto_on":
        AUTO_ENABLED = True
        send_message(f"Авто-скриншоты включены (каждые {AUTO_INTERVAL} сек)")

    elif text == "/auto_off":
        AUTO_ENABLED = False
        send_message("Авто-скриншоты выключены")

    elif text == "/help":
        send_message(
            "/screen — скриншот\n"
            "/proc — процессы\n"
            "/stat — CPU/RAM\n"
            "/ip — IP-адрес\n"
            "/auto_on — авто-скриншоты\n"
            "/auto_off — стоп авто"
        )


# ---------- Слушатель Telegram ----------

def telegram_listener():
    global last_update_id
    while True:
        try:
            r = requests.get(f"{API}/getUpdates", params={
                "offset": last_update_id + 1,
                "timeout": 30,
            }, timeout=40).json()

            for upd in r.get("result", []):
                last_update_id = upd["update_id"]
                msg = upd.get("message", {})
                text = msg.get("text", "")
                chat_id = str(msg.get("chat", {}).get("id", ""))
                if chat_id == str(TELEGRAM_CHAT_ID):
                    handle_command(text)
        except Exception as e:
            print(f"Ошибка getUpdates: {e}")
            time.sleep(3)


# ---------- Авто-скриншоты ----------

def auto_loop():
    while True:
        if AUTO_ENABLED:
            try:
                path = take_screenshot()
                send_photo(path)
            except Exception as e:
                print(f"Ошибка авто-скриншота: {e}")
            time.sleep(AUTO_INTERVAL)
        else:
            time.sleep(1)


def main():
    print("Бот мониторинга запущен...")
    send_message("🖥 Бот мониторинга ПК запущен")

    Thread(target=telegram_listener, daemon=True).start()
    Thread(target=auto_loop, daemon=True).start()

    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
