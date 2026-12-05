"""芋道 + 体检微服务端到端冒烟：登录、列表、新建、详情、启动。"""

from pathlib import Path
from datetime import datetime

import httpx
from playwright.sync_api import sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"
BASE = "http://localhost:5173"
API = "http://127.0.0.1:48080"
HOSPITAL = f"PG联调医院{datetime.now():%H%M%S}"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    login = httpx.post(
        f"{API}/admin-api/system/auth/login",
        headers={"tenant-id": "1"},
        json={"username": "admin", "password": "admin123"},
        timeout=15,
    )
    login.raise_for_status()
    token = login.json()["data"]
    boot = (
        "(() => {"
        "const set = (k, v) => localStorage.setItem(k, JSON.stringify({"
        "c: Date.now(), e: Date.now() + 86400000, v: JSON.stringify(v)}));"
        f"set('ACCESS_TOKEN', {token['accessToken']!r});"
        f"set('REFRESH_TOKEN', {token['refreshToken']!r});"
        "set('tenantId', 1);"
        "})()"
    )
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1600, "height": 1000})
        page.set_default_timeout(20_000)
        page.add_init_script(boot)
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.on(
            "console",
            lambda msg: errors.append(f"console: {msg.text}")
            if msg.type == "error"
            and "Permissions policy" not in msg.text
            and "Failed to load resource" not in msg.text
            else None,
        )
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.goto(f"{BASE}/checkup/project", wait_until="networkidle")
        page.wait_for_timeout(1500)
        if page.locator(".el-table__body tr").count() == 0:
            print("URL", page.url)
            print("BODY", ascii(page.locator("body").inner_text()[:800]))
            raise SystemExit("体检项目列表为空")

        page.get_by_role("button", name="新建体检项目").click()
        dialog = page.locator(".el-dialog")
        dialog.wait_for(state="visible")

        def item(label: str):
            return dialog.locator(".el-form-item").filter(has_text=label).first

        item("医院名称").locator("input").fill(HOSPITAL)
        item("负责人").locator("input").fill("赵工")
        item("开始日期").locator("input").fill("2026-12-08")
        item("结束日期").locator("input").fill("2026-12-19")
        item("核心表数量").locator("input").fill("75")
        page.wait_for_timeout(300)
        dialog.locator(".el-dialog__footer button").first.click()
        page.wait_for_timeout(2000)
        row = page.locator(".el-table__body tr").filter(has_text=HOSPITAL).first
        row.wait_for(state="visible")

        row.locator('button:has-text("详情")').click()
        page.wait_for_timeout(1000)
        drawer = page.locator(".el-drawer.open")
        drawer.wait_for(state="visible")
        if drawer.get_by_text("创建项目").count() == 0:
            errors.append("detail: 审计记录未显示创建项目")
        page.screenshot(path=str(OUT / "yudao_detail.png"))
        drawer.locator(".el-drawer__close-btn").click()
        page.wait_for_timeout(500)

        row.locator('button:has-text("启动")').click()
        page.wait_for_timeout(600)
        page.locator(".el-message-box__btns button").last.click()
        page.wait_for_timeout(1800)
        row = page.locator(".el-table__body tr").filter(has_text=HOSPITAL).first
        if row.get_by_text("进行中").count() == 0:
            errors.append("activate: 行状态未变成进行中")

        page.screenshot(path=str(OUT / "yudao_after_activate.png"), full_page=True)
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("OK: yudao end-to-end smoke passed")


if __name__ == "__main__":
    main()
