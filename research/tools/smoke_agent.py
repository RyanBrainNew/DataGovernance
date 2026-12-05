"""AI 接入助手原型冒烟：走完意图 → 创建 → 数据源 → 预览 → 资产。"""

from pathlib import Path

from playwright.sync_api import sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
ROOT = Path(__file__).resolve().parents[2] / "prototype"
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"
URL = (ROOT / "agent.html").as_uri()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1560, "height": 980})
        page.on(
            "console",
            lambda msg: errors.append(f"console {msg.type}: {msg.text}")
            if msg.type == "error"
            else None,
        )
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.goto(URL, wait_until="networkidle")
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "agent_empty.png"))

        page.locator('[data-action="quick"]').first.click()
        page.wait_for_selector(".intent-card")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "agent_intent.png"))

        page.locator('[data-action="create-project"]').click()
        page.wait_for_selector(".gate-card")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "agent_gate.png"))

        page.locator('[data-action="confirm-create"]').click()
        page.wait_for_selector('[data-action="register-sources"]')
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "agent_project.png"))

        page.locator('[data-action="register-sources"]').click()
        page.wait_for_selector('[data-action="preview-sources"]')
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "agent_sources.png"))

        page.locator('[data-action="preview-sources"]').click()
        page.wait_for_selector('[data-action="confirm-assets"]')
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "agent_preview.png"))

        page.locator('[data-action="confirm-assets"]').click()
        page.wait_for_selector('[data-action="scan"]')
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "agent_assets.png"))

        trace_count = page.locator(".trace-item").count()
        if trace_count != 7:
            errors.append(f"trace: 期望 7 次工具调用，实际 {trace_count}")
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("OK: agent prototype smoke passed")


if __name__ == "__main__":
    main()
