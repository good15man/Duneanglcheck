import os
import requests
from playwright.sync_api import sync_playwright

# --- НАСТРОЙКИ ---
BASE_URL = "https://cinematica.kg"
KEYWORDS = ["мстители", "avengers"]

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

CARD_STATE = "card_notified.txt"
TICKETS_STATE = "tickets_notified.txt"

def send_telegram(text: str):
    domain = "https://api." + "telegram.org"
    api_url = f"{domain}/bot{BOT_TOKEN}/sendMessage"
    requests.post(api_url, json={"chat_id": CHAT_ID, "text": text})

def find_movie_url(page):
    page.goto(BASE_URL, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(4000)

    # 1. Ищем на главной ("Сегодня в кино")
    links = page.locator('a[href*="/movies/"]').all()
    for link in links:
        text = link.inner_text().lower()
        if any(word in text for word in KEYWORDS):
            href = link.get_attribute("href")
            if href:
                return href if href.startswith("http") else BASE_URL + href

    # 2. Нажимаем на вкладку "Скоро на экранах" и ищем там
    soon_tab = page.locator("text=Скоро на экранах").first
    if soon_tab.count() > 0:
        soon_tab.click()
        page.wait_for_timeout(3000)
        links = page.locator('a[href*="/movies/"]').all()
        for link in links:
            text = link.inner_text().lower()
            if any(word in text for word in KEYWORDS):
                href = link.get_attribute("href")
                if href:
                    return href if href.startswith("http") else BASE_URL + href

    return None

def check_site():
    if os.path.exists(TICKETS_STATE):
        print("Билеты уже в продаже, уведомление отправлено.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        try:
            movie_url = find_movie_url(page)

            if not movie_url:
                print("Карточка Мстителей пока не появилась на сайте.")
                return

            print(f"Найдена страница фильма: {movie_url}")

            # Этап 1: сообщаем о появлении самой страницы (один раз)
            if not os.path.exists(CARD_STATE):
                send_telegram(f"👀 Появилась карточка Мстителей на сайте!\n{movie_url}")
                with open(CARD_STATE, "w") as f:
                    f.write(movie_url)

            # Этап 2: заходим внутрь и проверяем, открыты ли продажи
            page.goto(movie_url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(4000)
            main_content = page.locator("main, #root").inner_text().lower()

            if "репертуар сеансов" in main_content:
                print("ПРОДАЖИ ОТКРЫТЫ!")
                send_telegram(f"🔥 Мстители в продаже!\nБери билеты: {movie_url}")
                with open(TICKETS_STATE, "w") as f:
                    f.write("sent")
            else:
                print("Карточка есть, но репертуар сеансов пока закрыт.")

        except Exception as e:
            print(f"Ошибка: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    check_site()
