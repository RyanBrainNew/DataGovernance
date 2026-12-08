"""芋道登录页验收：只保留账号密码，管理员与普通账号均可登录。"""

import argparse
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
OUT = Path(__file__).resolve().parents[1] / "source"
BASE = "http://localhost:5173"
REMOVED_TEXTS = ["手机登录", "二维码登录", "注册", "忘记密码", "其他登录方式", "萌新必读"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--full",
        action="store_true",
        help="同时验证管理员与普通账号真实登录（需要本地芋道后端）",
    )
    args = parser.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    accounts = [
        ("admin", "admin123", "管理员"),
        ("checkupagentuser", "Test1234", "普通账号"),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        for username, password, label in accounts:
            context = browser.new_context(viewport={"width": 1600, "height": 1000})
            page = context.new_page()
            page.set_default_timeout(30_000)
            page.on(
                "pageerror",
                lambda exc, who=label: errors.append(f"{who} pageerror: {exc}")
                if args.full or "Network Error" not in str(exc)
                else None,
            )
            if not args.full:
                page.route(
                    "**/admin-api/system/tenant/get-by-website",
                    lambda route: route.fulfill(
                        status=200,
                        content_type="application/json",
                        body='{"code":0,"data":null}',
                    ),
                )
            try:
                page.goto(f"{BASE}/login", wait_until="domcontentloaded")
                page.locator(".login-form").wait_for()

                body = page.locator("body").inner_text()
                found = [text for text in REMOVED_TEXTS if text in body]
                if found:
                    errors.append(f"{label}: 登录页仍有 {found}")
                inputs = page.locator('.login-form input:not([type="checkbox"])')
                if inputs.count() != 2:
                    errors.append(f"{label}: 账号密码输入框数量不是 2")

                if label == "管理员":
                    page.wait_for_timeout(4000)
                    page.screenshot(path=str(OUT / "login_after.png"), full_page=True)

                if not args.full:
                    context.close()
                    continue

                inputs.nth(0).fill(username)
                inputs.nth(1).fill(password)
                page.locator(".login-form button").filter(has_text="登录").first.click()
                page.wait_for_function(
                    "document.body.innerText.includes('体检工作台')",
                    timeout=30_000,
                )
                if not page.url.rstrip("/").endswith("/index"):
                    errors.append(f"{label}: 登录后地址不是 /index，而是 {page.url}")
            except PlaywrightTimeout as exc:
                errors.append(f"{label}: 登录流程超时 {exc}")
                page.screenshot(path=str(OUT / f"login_smoke_failure_{label}.png"), full_page=True)
                print(f"{label} URL: {page.url}")
                print(f"{label} BODY: {page.locator('body').inner_text()[:500]!r}")
            context.close()
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    mode = "full login" if args.full else "static page"
    print(f"OK: login page clean ({mode})")


if __name__ == "__main__":
    main()
