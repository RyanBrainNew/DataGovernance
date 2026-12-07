"""芋道首页验收：无演示卡片、有体检入口，管理员与普通账号一致。"""

from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
OUT = Path(__file__).resolve().parents[1] / "source"
BASE = "http://localhost:5173"
API = "http://127.0.0.1:48080"
DEMO_TEXTS = ["商城中心", "ERP 系统", "CRM 系统", "IoT 物联网", "AI 大模型", "ruoyi-vue-pro"]


def login(username: str, password: str) -> dict:
    response = httpx.post(
        f"{API}/admin-api/system/auth/login",
        headers={"tenant-id": "1"},
        json={"username": username, "password": password},
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()
    assert data["code"] == 0, data
    return data["data"]


def boot_script(token: dict) -> str:
    return (
        "(() => {"
        "const set = (k, v) => localStorage.setItem(k, JSON.stringify({"
        "c: Date.now(), e: Date.now() + 86400000, v: JSON.stringify(v)}));"
        f"set('ACCESS_TOKEN', {token['accessToken']!r});"
        f"set('REFRESH_TOKEN', {token['refreshToken']!r});"
        "set('tenantId', 1);"
        "})()"
    )


def check_home(page, label: str, screenshot: Path, errors: list[str]) -> None:
    page.goto(f"{BASE}/index", wait_until="networkidle")
    page.get_by_text("体检工作区").wait_for()
    body = page.locator("body").inner_text()
    missing = [text for text in DEMO_TEXTS if text in body]
    if missing:
        errors.append(f"{label}: 仍有演示卡片 {missing}")
    if "体检项目" not in body:
        errors.append(f"{label}: 缺少体检项目入口")
    page.screenshot(path=str(screenshot), full_page=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    accounts = [
        ("admin", "admin123", "管理员", OUT / "home_after.png"),
        ("checkupagentuser", "Test1234", "普通账号", OUT / "home_after_normal.png"),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        for username, password, label, screenshot in accounts:
            token = login(username, password)
            context = browser.new_context(viewport={"width": 1600, "height": 1000})
            context.add_init_script(boot_script(token))
            page = context.new_page()
            page.set_default_timeout(30_000)
            page.on("pageerror", lambda exc, who=label: errors.append(f"{who} pageerror: {exc}"))
            page.on(
                "console",
                lambda msg, who=label: errors.append(f"{who} console: {msg.text}")
                if msg.type == "error"
                and "Permissions policy" not in msg.text
                and "Failed to load resource" not in msg.text
                else None,
            )
            check_home(page, label, screenshot, errors)

            if label == "管理员":
                page.locator(".entry-card").filter(has_text="体检项目").first.click()
                page.wait_for_url("**/checkup/project")
            context.close()
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("OK: admin and normal home pages are clean")


if __name__ == "__main__":
    main()
