"""芋道「执行报告」页面冒烟：生成、列表与 PDF 下载。"""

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
        context = browser.new_context(viewport={"width": 1600, "height": 1000}, accept_downloads=True)
        page = context.new_page()
        page.set_default_timeout(60_000)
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
        page.goto(f"{BASE}/checkup/report", wait_until="networkidle")
        page.wait_for_timeout(1200)
        page.locator(".el-select").first.click()
        page.keyboard.type("HDR")
        page.wait_for_timeout(800)
        page.keyboard.press("Enter")
        page.wait_for_timeout(1500)
        page.get_by_role("button", name="生成执行报告").click()
        page.wait_for_timeout(5000)
        body = page.locator("body").inner_text()
        if "执行报告" not in body or "RPT-" not in body:
            print("BODY", ascii(body[:1200]))
            raise SystemExit("报告页面未生成报告")
        with page.expect_download() as download_info:
            page.get_by_role("button", name="下载 PDF").first.click()
        download = download_info.value
        target = OUT / "yudao_report_download.pdf"
        download.save_as(str(target))
        if target.read_bytes()[:4] != b"%PDF":
            raise SystemExit("下载文件不是 PDF")
        page.get_by_role("button", name="客户交付").first.click()
        dialog = page.locator(".el-dialog:visible")
        dialog.wait_for(state="visible")
        page.wait_for_timeout(1000)
        link_value = dialog.locator("input").last.input_value()
        if "客户只读交付" not in dialog.inner_text() or "/read/" not in link_value:
            print("DIALOG", ascii(dialog.inner_text()[:800]))
            print("LINK", link_value)
            raise SystemExit("客户交付弹窗未显示只读链接")
        page.screenshot(path=str(OUT / "yudao_report_delivery.png"), full_page=True)
        dialog.get_by_role("button", name="关闭", exact=True).click()
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "yudao_report.png"), full_page=True)
        print("downloaded", download.suggested_filename, target.stat().st_size)
        print("console errors", errors)
        if errors:
            raise SystemExit("页面存在控制台错误")
        browser.close()


if __name__ == "__main__":
    main()
