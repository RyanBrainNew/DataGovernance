"""芋道 AI 接入工作区端到端冒烟：会话 → 结构化建议 → 两阶段确认。"""

from datetime import datetime, timedelta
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
HOSPITAL = f"AI验收医院{datetime.now():%H%M%S}"


def login(username: str, password: str) -> dict:
    response = httpx.post(
        f"{API}/admin-api/system/auth/login",
        headers={"tenant-id": "1"},
        json={"username": username, "password": password},
        timeout=15,
    )
    response.raise_for_status()
    return response.json()["data"]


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


def create_active_project(headers: dict) -> str:
    today = datetime.now().date()
    body = {
        "hospital_name": HOSPITAL,
        "hospital_level": "三级乙等",
        "owner": "交付顾问",
        "start_date": str(today),
        "end_date": str(today + timedelta(days=12)),
        "data_mode": "file",
        "systems": ["HIS", "EMR"],
        "table_budget": 50,
        "notes": "AI 接入自动化验收",
    }
    created = httpx.post(
        f"{API}/admin-api/checkup/project/create",
        headers=headers,
        json=body,
        timeout=15,
    ).json()
    assert created["code"] == 0, created
    project_id = created["data"]["id"]
    activated = httpx.post(
        f"{API}/admin-api/checkup/project/activate",
        headers=headers,
        json={"id": project_id, "acknowledge_warnings": True},
        timeout=15,
    ).json()
    assert activated["code"] == 0, activated
    return project_id


def watch(page, errors: list[str]) -> None:
    page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
    page.on(
        "console",
        lambda msg: errors.append(f"console: {msg.text}")
        if msg.type == "error"
        and "Permissions policy" not in msg.text
        and "Failed to load resource" not in msg.text
        else None,
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    admin = login("admin", "admin123")
    admin_headers = {"Authorization": f"Bearer {admin['accessToken']}", "tenant-id": "1"}
    project_id = create_active_project(admin_headers)
    errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1600, "height": 1000})
        context.add_init_script(boot_script(admin))
        page = context.new_page()
        page.set_default_timeout(30_000)
        watch(page, errors)

        page.goto(f"{BASE}/checkup/agent?projectId={project_id}", wait_until="networkidle")
        page.get_by_text("接入对话").wait_for()
        page.get_by_role("button", name="示例：HIS CSV 目录").click()
        page.get_by_text("人工确认门禁").wait_for()
        page.get_by_text("待人工确认").wait_for()
        page.screenshot(path=str(OUT / "yudao_agent_preview.png"), full_page=True)

        page.get_by_role("button", name="确认并执行").click()
        page.get_by_text("已执行").wait_for()
        page.wait_for_timeout(600)
        page.screenshot(path=str(OUT / "yudao_agent_confirmed.png"), full_page=True)

        page.goto(f"{BASE}/checkup/project", wait_until="networkidle")
        row = page.locator(".el-table__body tr").filter(has_text=HOSPITAL).first
        row.wait_for()
        row.locator('button:has-text("详情")').click()
        drawer = page.locator(".el-drawer.open")
        drawer.wait_for()
        drawer.get_by_text("AI 状态").wait_for()
        drawer.get_by_text("12 个资产 · 116 个字段").wait_for()
        page.screenshot(path=str(OUT / "yudao_agent_project_ai_state.png"), full_page=True)

        for route in ("project", "source", "scan", "report"):
            page.goto(f"{BASE}/checkup/{route}", wait_until="networkidle")
            page.wait_for_timeout(500)
            if not page.locator("#app").inner_text().strip():
                errors.append(f"{route}: 页面空白")

        normal = login("checkupagentuser", "Test1234")
        normal_context = browser.new_context(viewport={"width": 1600, "height": 1000})
        normal_context.add_init_script(boot_script(normal))
        normal_page = normal_context.new_page()
        normal_page.set_default_timeout(30_000)
        watch(normal_page, errors)
        normal_page.goto(f"{BASE}/checkup/agent", wait_until="networkidle")
        normal_page.get_by_text("AI 接入工作区").wait_for()
        normal_page.screenshot(path=str(OUT / "yudao_agent_normal_user.png"), full_page=True)
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print(f"OK: project={project_id} hospital={HOSPITAL}")


if __name__ == "__main__":
    main()
