import json
import os
import time

from playwright.sync_api import sync_playwright


BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source", "site")
SHOTS = os.path.join(BASE, "shots")
CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
ROUTES = [
    "/homePage",
    "/artificialIntelligence",
    "/healthyBrain",
    "/aiAgent",
    "/medicalWisdomManagement",
    "/strokeManagement",
    "/xiaoyuan",
    "/aboutUs",
]


def main():
    os.makedirs(SHOTS, exist_ok=True)
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME,
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        for route in ROUTES:
            url = "https://www.ebondhm.com" + route
            print("VISIT", url)
            try:
                page.goto(url, wait_until="networkidle", timeout=60000)
            except Exception as exc:
                print("  goto warn", exc)
            page.wait_for_timeout(2500)
            scroll_height = page.evaluate(
                """
                () => {
                  const el = document.querySelector('.admin-box');
                  if (!el) return 0;
                  return el.scrollHeight;
                }
                """
            )
            for pos in range(0, int(scroll_height or 0), 700):
                page.evaluate(
                    "(y) => { const el = document.querySelector('.admin-box'); if (el) el.scrollTop = y; }",
                    pos,
                )
                page.wait_for_timeout(250)
            page.evaluate(
                """
                () => {
                  const el = document.querySelector('.admin-box');
                  if (el) { el.scrollTop = 0; el.style.height = 'auto'; el.style.overflow = 'visible'; }
                  document.body.style.height = 'auto';
                  document.body.style.overflow = 'visible';
                }
                """
            )
            page.wait_for_timeout(1500)
            name = route.strip("/").replace("/", "_") or "root"
            shot = os.path.join(SHOTS, name + ".png")
            page.screenshot(path=shot, full_page=True)
            try:
                page.screenshot(path=os.path.join(SHOTS, name + "_viewport.png"), full_page=False)
            except Exception:
                pass
            text = page.inner_text("body")
            results[route] = {"url": url, "title": page.title(), "text": text}
            with open(os.path.join(SHOTS, name + ".txt"), "w", encoding="utf-8") as handle:
                handle.write(text)
            images = page.eval_on_selector_all(
                "img",
                "els => els.map(e => ({src: e.currentSrc || e.src, alt: e.alt, w: e.naturalWidth, h: e.naturalHeight}))",
            )
            results[route]["images"] = images
            print("  title", page.title(), "chars", len(text), "height", page.evaluate("document.body.scrollHeight"))
        browser.close()
    with open(os.path.join(BASE, "crawl.json"), "w", encoding="utf-8") as handle:
        json.dump(results, handle, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
