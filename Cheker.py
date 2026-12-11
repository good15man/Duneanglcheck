import os
import requests
from playwright.sync_api import sync_playwright

# --- НАСТРОЙКИ ---
URL = "https://cinematica.kg" + "/movies/3356"
MESSAGE_TEXT = "дюна на англ в продаже"

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
STATE_FILE = "notified.txt"

def send_telegram(text: str):
    domain = "https://api." + "telegram.org"
    api_url = f"{domain}/bot{BOT_TOKEN}/sendMessage"
    requests.post(api_url, json={"chat_id": CHAT_ID, "text": text})

def check_site():
    if os.path.exists(STATE_FILE):
        print("Уведомление уже было отправлено.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        try:
            print(f"Проверяю {URL}...")
            page.goto(URL, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(4000)

            main_content = page.locator("main, #root").inner_text().lower()

            if "репертуар сеансов" in main_content:
                print("Продажи открыты! Отправляю сообщение...")
                send_telegram(f"{MESSAGE_TEXT}\n{URL}")
                with open(STATE_FILE, "w") as f:
                    f.write("sent")
            else:
                print("Пока пусто")
        except Exception as e:
            print(f"Ошибка: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    check_site()
