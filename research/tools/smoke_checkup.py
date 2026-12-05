from pathlib import Path

from playwright.sync_api import sync_playwright


CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
ROOT = Path(__file__).resolve().parents[2] / "prototype"
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"
URL = (ROOT / "checkup.html").as_uri()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("console", lambda msg: errors.append(f"console {msg.type}: {msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "checkup_stage2.png"), full_page=True)

        page.locator('[data-action="open-source"]').first.click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "checkup_source_drawer.png"), full_page=False)
        page.keyboard.press("Escape")

        page.locator('[data-action="open-data-library"]').first.click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "checkup_library.png"), full_page=False)
        page.locator('[data-input="library-search"]').fill("检验")
        page.wait_for_timeout(200)
        page.locator('[data-action="library-source"]').first.click()
        page.wait_for_timeout(250)
        page.keyboard.press("Escape")

        page.locator('[data-action="open-sample-pack"]').first.click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "checkup_sample_pack.png"), full_page=False)
        page.keyboard.press("Escape")

        page.locator('.stage-item[data-action="go-stage"][data-stage="3"]').click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "checkup_scan_before.png"), full_page=True)
        page.locator('[data-action="start-scan"]').click()
        page.wait_for_timeout(3600)
        page.screenshot(path=str(OUT / "checkup_scan_done.png"), full_page=True)

        page.locator('.stage-item[data-action="go-stage"][data-stage="4"]').click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "checkup_findings.png"), full_page=True)
        page.locator('[data-action="open-finding"]').first.click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "checkup_finding_drawer.png"), full_page=False)
        page.keyboard.press("Escape")

        page.locator('.stage-item[data-action="go-stage"][data-stage="5"]').click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "checkup_report.png"), full_page=True)
        page.locator('[data-action="sign-report"]').click()
        page.wait_for_timeout(250)
        assert "已确认" in page.locator(".report-meta").last.inner_text()

        print("checkup checks passed")
        print("errors", errors)
        browser.close()


if __name__ == "__main__":
    main()
