"""数据治理体检平台品牌与登录冒烟：页面无“芋道”，管理员与普通账号均可进入 /index。"""

import argparse
import os
from pathlib import Path

import httpx
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
OUT = Path(__file__).resolve().parents[1] / "source"
BRAND = "数据治理体检平台"
FORBIDDEN = "芋道"
ACCOUNTS = [
    ("admin", "admin123", "管理员"),
    ("checkupagentuser", "Test1234", "普通账号"),
]


def assert_clean(label: str, page, errors: list[str]) -> None:
    title = page.title()
    body = page.locator("body").inner_text()
    html = page.content()
    if FORBIDDEN in title:
        errors.append(f"{label}: 标题仍包含“{FORBIDDEN}”: {title}")
    if FORBIDDEN in body:
        errors.append(f"{label}: 页面文本仍包含“{FORBIDDEN}”")
    if FORBIDDEN in html:
        errors.append(f"{label}: DOM 仍包含“{FORBIDDEN}”")
    if BRAND not in title:
        errors.append(f"{label}: 标题未使用“{BRAND}”: {title}")
    if BRAND not in body:
        errors.append(f"{label}: 页面文本未展示“{BRAND}”")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default=os.environ.get("CHECKUP_WEB_BASE", "http://127.0.0.1:5173"))
    parser.add_argument("--api", default=os.environ.get("CHECKUP_API_BASE", "http://127.0.0.1:48080"))
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []

    response = httpx.get(f"{args.base}/login?redirect=/index", timeout=20)
    if response.status_code != 200:
        errors.append(f"GET /login 返回 {response.status_code}")
    if FORBIDDEN in response.text:
        errors.append("GET /login HTML 仍包含“芋道”")
    if BRAND not in response.text:
        errors.append("GET /login HTML 未包含“数据治理体检平台”")

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        for username, password, label in ACCOUNTS:
            context = browser.new_context(viewport={"width": 1600, "height": 1000})
            page = context.new_page()
            page.set_default_timeout(30_000)
            page.on(
                "pageerror",
                lambda exc, who=label: errors.append(f"{who} pageerror: {exc}"),
            )
            try:
                page.goto(f"{args.base}/login?redirect=/index", wait_until="domcontentloaded")
                page.locator(".login-form").wait_for()
                page.wait_for_timeout(800)
                assert_clean(f"{label} 登录页", page, errors)

                description = page.locator('meta[name="description"]').get_attribute("content") or ""
                keywords = page.locator('meta[name="keywords"]').get_attribute("content") or ""
                for name, value in (("description", description), ("keywords", keywords)):
                    if FORBIDDEN in value:
                        errors.append(f"{label}: meta {name} 仍包含“{FORBIDDEN}”")
                if page.locator('img[alt*="芋道"]').count():
                    errors.append(f"{label}: 存在 alt 含“芋道”的图片")

                if label == "管理员":
                    page.screenshot(path=str(OUT / "login_branding_after.png"), full_page=True)

                inputs = page.locator('.login-form input:not([type="checkbox"])')
                if inputs.count() != 2:
                    errors.append(f"{label}: 账号密码输入框数量不是 2")
                    context.close()
                    continue
                inputs.nth(0).fill(username)
                inputs.nth(1).fill(password)
                page.locator(".login-form button").filter(has_text="登录").first.click()
                page.wait_for_function(
                    "location.pathname.endsWith('/index') && document.body.innerText.includes('体检工作台')",
                    timeout=30_000,
                )
                page.wait_for_timeout(1500)
                assert_clean(f"{label} /index", page, errors)
                page.screenshot(
                    path=str(OUT / f"index_branding_after_{'admin' if label == '管理员' else 'normal'}.png"),
                    full_page=True,
                )
            except PlaywrightTimeout as exc:
                errors.append(f"{label}: 流程超时 {exc}")
                page.screenshot(path=str(OUT / f"login_branding_failure_{label}.png"), full_page=True)
            except Exception as exc:
                errors.append(f"{label}: {exc}")
            finally:
                context.close()
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("OK: /login 与 /index 无“芋道”，管理员与普通账号均登录成功")


if __name__ == "__main__":
    main()
