"""芋道数据接入页端到端冒烟：BFF 建项目、接目录、预览、确认，再打开页面检查。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
API = "http://127.0.0.1:48080"
BASE = "http://localhost:5173"
CHROME = (
    Path(r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright")
    / "chromium-1255"
    / "chrome-win64"
    / "chrome.exe"
)
HOSPITAL = f"数据接入验收医院{datetime.now():%H%M%S}"


def login(client: httpx.Client) -> tuple[dict[str, str], dict]:
    response = client.post(
        f"{API}/admin-api/system/auth/login",
        headers={"tenant-id": "1"},
        json={"username": "admin", "password": "admin123"},
    )
    response.raise_for_status()
    token = response.json()["data"]
    return (
        {
            "Authorization": f"Bearer {token['accessToken']}",
            "tenant-id": "1",
        },
        token,
    )


def prepare_data(client: httpx.Client, headers: dict[str, str]) -> tuple[str, str]:
    project = client.post(
        f"{API}/admin-api/checkup/project/create",
        headers=headers,
        json={
            "hospital_name": HOSPITAL,
            "hospital_level": "三级甲等",
            "owner": "赵工",
            "start_date": "2026-12-08",
            "end_date": "2026-12-19",
            "data_mode": "file",
            "systems": ["HIS", "EMR", "LIS", "HDR", "YB"],
            "table_budget": 80,
            "notes": "数据接入冒烟",
        },
    )
    project.raise_for_status()
    project_id = project.json()["data"]["id"]
    client.post(
        f"{API}/admin-api/checkup/project/activate",
        headers=headers,
        json={"id": project_id, "acknowledge_warnings": False},
    ).raise_for_status()

    source = client.post(
        f"{API}/admin-api/checkup/source/create",
        headers=headers,
        json={
            "project_id": project_id,
            "name": "合成 CSV 目录",
            "system": "HIS",
            "source_type": "directory",
            "path": str((ROOT / "sample-data" / "csv").resolve()),
            "owner": "赵工",
        },
    )
    source.raise_for_status()
    source_id = source.json()["data"]["id"]
    preview = client.post(
        f"{API}/admin-api/checkup/source/preview",
        headers=headers,
        json={"project_id": project_id, "source_id": source_id, "limit": 20},
    )
    preview.raise_for_status()
    preview_data = preview.json()["data"]
    assets = [
        {
            "relative_path": item["relative_path"],
            "sheet_name": item["sheet_name"],
            "technical_name": item["asset_suggestion"]["technical_name"],
            "business_name": item["asset_suggestion"]["business_name"],
            "domain": item["asset_suggestion"]["domain"],
            "row_count": item["row_count"],
            "fields": [
                {
                    "name": field["name"],
                    "business_name": field["name"],
                    "data_type": field["data_type"],
                    "nullable": field["nullable"],
                    "position": index,
                    "sensitivity_level": field["sensitivity_level"],
                    "null_rate": field["null_rate"],
                    "sample_masked": field["sample_masked"],
                }
                for index, field in enumerate(item["fields"])
            ],
        }
        for item in preview_data["items"]
    ]
    confirmed = client.post(
        f"{API}/admin-api/checkup/source/confirm",
        headers=headers,
        json={
            "project_id": project_id,
            "source_id": source_id,
            "preview_token": preview_data["preview_token"],
            "assets": assets,
        },
    )
    confirmed.raise_for_status()
    return project_id, source_id


def main() -> None:
    if not CHROME.exists():
        raise SystemExit(f"未找到 Chromium：{CHROME}")
    with httpx.Client(timeout=30) as client:
        headers, token = login(client)
        project_id, source_id = prepare_data(client, headers)

    boot = (
        "(() => {"
        "const set=(k,v)=>localStorage.setItem(k,JSON.stringify({"
        "c:Date.now(),e:Date.now()+86400000,v:JSON.stringify(v)}));"
        f"set('ACCESS_TOKEN',{headers['Authorization'].removeprefix('Bearer ')!r});"
        f"set('REFRESH_TOKEN',{token['refreshToken']!r});"
        "set('tenantId',1);"
        "})()"
    )
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(CHROME), headless=True, args=["--no-sandbox"])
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
        page.wait_for_timeout(1000)
        page.goto(f"{BASE}/checkup/source", wait_until="networkidle")
        page.wait_for_timeout(1500)

        project_select = page.locator(".el-form-item").filter(has_text="体检项目").locator(".el-select")
        project_select.click()
        page.locator(".el-select-dropdown__item").filter(has_text=HOSPITAL).first.click()
        page.wait_for_timeout(1200)
        if page.get_by_text("合成 CSV 目录").count() == 0:
            raise SystemExit("数据源列表没有显示合成 CSV 目录")
        if page.get_by_text("资产地图").count() == 0:
            raise SystemExit("资产地图未显示")

        page.locator('button:has-text("预览")').first.click()
        drawer = page.locator(".el-drawer.open")
        drawer.wait_for(state="visible")
        page.wait_for_timeout(1000)
        if drawer.get_by_text("确认并生成资产").count() == 0:
            raise SystemExit("预览抽屉没有确认按钮")
        drawer.locator(".el-drawer__close-btn").click()
        page.wait_for_timeout(400)
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print(f"OK: yudao source smoke passed ({project_id} / {source_id})")


if __name__ == "__main__":
    main()
