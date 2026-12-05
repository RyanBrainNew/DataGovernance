"""项目工作区 UI 冒烟：真实浏览器走一遍创建 → 详情 → 启动 → 列表。"""

from pathlib import Path

from playwright.sync_api import sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"
BASE = "http://127.0.0.1:8765"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on(
            "console",
            lambda msg: errors.append(f"console {msg.type}: {msg.text}")
            if msg.type == "error"
            else None,
        )
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.on("dialog", lambda dialog: dialog.accept())

        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "workspace_empty.png"), full_page=True)

        page.click('[data-testid="new-project"]')
        page.wait_for_timeout(250)
        page.fill("#hospitalName", "鲁中医科大学附属医院")
        page.select_option("#hospitalLevel", "三级甲等")
        page.fill("#owner", "王工")
        page.fill("#startDate", "2026-12-08")
        page.fill("#endDate", "2026-12-19")
        page.fill("#tableBudget", "80")
        page.wait_for_timeout(150)
        page.screenshot(path=str(OUT / "workspace_form.png"), full_page=False)
        page.click('[data-testid="submit-project"]')
        page.wait_for_selector('[data-testid="detail-title"]')
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "workspace_detail.png"), full_page=True)

        page.click('[data-testid="activate-project"]')
        page.wait_for_timeout(700)
        page.screenshot(path=str(OUT / "workspace_active.png"), full_page=True)
        if "进行中" not in page.inner_text('[data-testid="status-badge"]'):
            errors.append("status-badge: 启动后未显示进行中")

        page.reload(wait_until="networkidle")
        page.wait_for_selector('[data-testid="detail-title"]')
        if "鲁中医科大学附属医院" not in page.inner_text('[data-testid="detail-title"]'):
            errors.append("reload: 重启页面后项目详情丢失")

        page.click("a.ws-back")
        page.wait_for_selector('[data-testid="project-row"]')
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "workspace_list.png"), full_page=True)
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("OK: workspace UI smoke passed")


if __name__ == "__main__":
    main()
