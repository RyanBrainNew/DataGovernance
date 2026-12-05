import os
from pathlib import Path

from playwright.sync_api import sync_playwright


CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
ROOT = Path(__file__).resolve().parents[2] / "prototype"
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("console", lambda msg: errors.append(f"console {msg.type}: {msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))

        page.goto((ROOT / "index.html").as_uri(), wait_until="networkidle")
        page.screenshot(path=str(OUT / "brief_full.png"), full_page=True)
        print("brief height", page.evaluate("document.body.scrollHeight"))

        page.goto((ROOT / "app.html").as_uri() + "#/overview", wait_until="networkidle")
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "overview.png"), full_page=True)

        routes = ["sources", "catalog", "quality", "standards", "compliance", "datasets", "specialty"]
        for route in routes:
            page.evaluate("route => { location.hash = '#/' + route; }", route)
            page.wait_for_timeout(350)
            page.screenshot(path=str(OUT / f"{route}.png"), full_page=True)
            print(route, "title", page.title(), "height", page.evaluate("document.body.scrollHeight"))

        page.evaluate("location.hash = '#/catalog'")
        page.wait_for_timeout(300)
        page.locator('[data-action="open-asset"]').first.click()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "catalog_drawer.png"), full_page=False)
        page.locator('[data-action="asset-tab"][data-value="sample"]').click()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "catalog_drawer_sample.png"), full_page=False)
        page.keyboard.press("Escape")

        page.evaluate("location.hash = '#/sources'")
        page.wait_for_timeout(300)
        page.locator('[data-action="open-source-wizard"]').click()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "source_wizard.png"), full_page=False)
        page.locator('[data-action="wizard-next"]').click()
        page.wait_for_timeout(200)
        page.locator('[data-action="test-connection"]').click()
        page.wait_for_timeout(200)
        page.locator('[data-action="wizard-next"]').click()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "source_wizard_probe.png"), full_page=False)
        page.keyboard.press("Escape")

        page.evaluate("location.hash = '#/datasets'")
        page.wait_for_timeout(300)
        page.locator('[data-action="dataset-step"][data-step="4"]').click()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "dataset_gate.png"), full_page=True)
        page.locator('[data-action="open-publish"]').first.click()
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "publish_modal.png"), full_page=False)
        page.keyboard.press("Escape")

        page.keyboard.press("Control+k")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "command.png"), full_page=False)
        page.keyboard.press("Escape")

        print("ERRORS")
        for error in errors:
            print(error)
        print("error count", len(errors))
        browser.close()


if __name__ == "__main__":
    main()
