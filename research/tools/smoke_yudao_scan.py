"""芋道「扫描与问题」页面冒烟：选择项目、执行扫描、查看问题。"""

from __future__ import annotations

from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"
BASE = "http://localhost:5173"
API = "http://127.0.0.1:48080"
PROJECT = "HDR规则验收医院"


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
        page.set_default_timeout(30_000)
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
        page.goto(f"{BASE}/checkup/scan", wait_until="networkidle")
        page.wait_for_timeout(1200)
        page.locator(".el-select").first.click()
        page.keyboard.type("HDR")
        page.wait_for_timeout(800)
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        page.get_by_role("button", name="执行扫描").click()
        page.wait_for_timeout(4000)
        rows = page.locator(".el-table__body tr").count()
        body = page.locator("body").inner_text()
        if "问题清单" not in body or rows == 0:
            print("ROWS", rows)
            print("BODY", ascii(body[:1200]))
            raise SystemExit("扫描页面未加载问题")
        page.get_by_role("button", name="处理").first.click()
        dialog = page.locator(".el-dialog:visible")
        dialog.wait_for(state="visible")
        dialog.locator(".el-select").first.click()
        page.wait_for_timeout(500)
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        dialog.locator(".el-form-item").filter(has_text="责任人").locator("input").fill("病案室-李")
        dialog.locator(".el-form-item").filter(has_text="备注").locator("textarea").fill(
            "浏览器联调确认"
        )
        dialog.get_by_role("button", name="保存").click()
        page.wait_for_timeout(2000)
        if "问题已更新" not in page.locator("body").inner_text():
            raise SystemExit("问题状态更新未成功")
        page.screenshot(path=str(OUT / "yudao_scan.png"), full_page=True)
        page.get_by_role("button", name="详情").first.click()
        page.wait_for_timeout(1500)
        if "状态历史" not in page.locator("body").inner_text():
            raise SystemExit("问题详情缺少状态历史")
        page.screenshot(path=str(OUT / "yudao_finding_detail.png"), full_page=True)
        print("scan rows", rows)
        print("console errors", errors)
        if errors:
            raise SystemExit("页面存在控制台错误")
        browser.close()


if __name__ == "__main__":
    main()
