import os
from pathlib import Path

from playwright.sync_api import sync_playwright


CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
ROOT = Path(__file__).resolve().parents[2] / "prototype"
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        for name, url in [
            ("brief_mobile", (ROOT / "index.html").as_uri()),
            ("overview_mobile", (ROOT / "app.html").as_uri() + "#/overview"),
            ("catalog_mobile", (ROOT / "app.html").as_uri() + "#/catalog"),
            ("datasets_mobile", (ROOT / "app.html").as_uri() + "#/datasets"),
            ("checkup_stage2_mobile", (ROOT / "checkup.html").as_uri()),
        ]:
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(400)
            overflow = page.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
            print(name, overflow)
            page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()
