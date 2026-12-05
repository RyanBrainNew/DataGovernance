import os

from playwright.sync_api import sync_playwright


CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source")


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto("https://m.bidcenter.com.cn/enterprise/ybbjznkjyxgs/", wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(3000)
        for index in range(6):
            page.mouse.wheel(0, 900)
            page.wait_for_timeout(600)
        text = page.inner_text("body")
        print(text)
        open(os.path.join(BASE, "bidcenter_full.txt"), "w", encoding="utf-8").write(text)
        page.screenshot(path=os.path.join(BASE, "bidcenter_full.png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()
