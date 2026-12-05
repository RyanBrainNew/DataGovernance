from pathlib import Path

from playwright.sync_api import sync_playwright


CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
ROOT = Path(__file__).resolve().parents[2] / "prototype"
URL = (ROOT / "app.html").as_uri() + "#/overview"


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("console", lambda msg: errors.append(f"console {msg.type}: {msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.goto(URL, wait_until="networkidle")

        page.locator('[data-route="sources"]').first.click()
        page.wait_for_timeout(250)
        assert page.locator("h1").inner_text() == "数据接入"

        page.locator('[data-action="open-source-wizard"]').click()
        page.wait_for_timeout(200)
        page.locator('[data-action="wizard-next"]').click()
        page.wait_for_timeout(150)
        page.locator('[data-action="test-connection"]').click()
        page.wait_for_timeout(150)
        page.locator('[data-action="wizard-next"]').click()
        page.wait_for_timeout(150)
        page.locator('[data-action="wizard-finish"]').click()
        page.wait_for_timeout(200)
        assert "已创建接入任务" in page.locator(".toast").inner_text()

        page.locator('[data-route="catalog"]').first.click()
        page.wait_for_timeout(250)
        page.locator('[data-action="open-asset"]').first.click()
        page.wait_for_timeout(250)
        assert page.locator(".drawer").is_visible()
        page.locator('[data-action="asset-tab"][data-value="sample"]').click()
        page.wait_for_timeout(150)
        assert "演示样例已脱敏" in page.locator(".drawer-body").inner_text()
        page.keyboard.press("Escape")

        page.locator('[data-route="standards"]').first.click()
        page.wait_for_timeout(250)
        page.locator('[data-action="confirm-mapping"]').first.click()
        page.wait_for_timeout(250)
        assert "已确认" in page.locator(".toast").inner_text()

        page.locator('[data-route="compliance"]').first.click()
        page.wait_for_timeout(250)
        toggle = page.locator('[data-action="toggle-mask"][data-field="date"]')
        before = toggle.get_attribute("aria-checked")
        toggle.click()
        page.wait_for_timeout(200)
        after = page.locator('[data-action="toggle-mask"][data-field="date"]').get_attribute("aria-checked")
        assert before != after

        page.locator('[data-route="datasets"]').first.click()
        page.wait_for_timeout(250)
        page.locator('[data-action="dataset-step"][data-step="4"]').click()
        page.wait_for_timeout(200)
        assert "质量与合规门禁" in page.locator("#datasetStep").inner_text()
        page.locator('[data-action="open-publish"]').first.click()
        page.wait_for_timeout(200)
        page.locator('[data-action="confirm-publish"]').click()
        page.wait_for_timeout(300)
        assert "已发布" in page.locator(".dataset-summary").inner_text()

        page.locator('[data-route="specialty"]').first.click()
        page.wait_for_timeout(250)
        page.locator('[data-action="run-cohort"]').click()
        page.wait_for_timeout(1900)
        assert "AI 抽取完成" in page.locator(".toast").inner_text()

        page.keyboard.press("Control+k")
        page.wait_for_timeout(200)
        page.locator('[data-input="command-query"]').fill("病程")
        page.wait_for_timeout(200)
        page.locator('[data-action="command-asset"]').first.click()
        page.wait_for_timeout(300)
        assert page.locator(".drawer-title").inner_text() == "病程记录"
        page.keyboard.press("Escape")

        page.locator('[data-action="open-hospital"]').click()
        page.wait_for_timeout(200)
        page.locator('[data-action="select-hospital"]').nth(1).click()
        page.wait_for_timeout(250)
        assert "清河区人民医院" in page.locator(".hospital-name").inner_text()

        page.locator('[data-action="show-help"]').click()
        page.wait_for_timeout(200)
        assert page.locator(".modal-title").inner_text() == "这是一个方向原型"
        page.keyboard.press("Escape")

        page.locator('[data-route="overview"]').first.click()
        page.wait_for_timeout(250)
        page.locator('[data-action="open-new-task"]').click()
        page.wait_for_timeout(200)
        page.locator('[data-action="create-task"]').click()
        page.wait_for_timeout(250)
        assert "治理任务已创建" in page.locator(".toast").inner_text()

        print("interaction checks passed")
        print("errors", errors)
        browser.close()


if __name__ == "__main__":
    main()
