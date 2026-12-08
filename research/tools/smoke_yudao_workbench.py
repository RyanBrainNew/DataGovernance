"""芋道「体检工作台」全流程冒烟：管理员与普通账号各走一遍。"""

from __future__ import annotations

import time
from pathlib import Path

import httpx
from playwright.sync_api import Page, sync_playwright


CHROME = (
    r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright"
    r"\chromium-1255\chrome-win64\chrome.exe"
)
OUT = Path(__file__).resolve().parents[1] / "source"
BASE = "http://localhost:5173"
API = "http://127.0.0.1:48080"
SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample-data" / "csv"


def login(username: str, password: str) -> dict:
    response = httpx.post(
        f"{API}/admin-api/system/auth/login",
        headers={"tenant-id": "1"},
        json={"username": username, "password": password},
        timeout=20,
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


def fill_form_item(dialog, label: str, value: str) -> None:
    dialog.locator(f'.el-form-item:has-text("{label}") input').first.fill(value)


def choose_option(page: Page, dialog, label: str, option: str) -> None:
    dialog.locator(f'.el-form-item:has-text("{label}") .el-select').first.click()
    page.locator(".el-select-dropdown__item:visible").filter(has_text=option).first.click()


def confirm_message_box(page: Page) -> None:
    box = page.locator(".el-message-box:visible")
    box.wait_for(state="visible")
    box.get_by_role("button", name="确定").click()
    box.wait_for(state="hidden")


def wait_action(page: Page, name: str, timeout: int = 90_000) -> None:
    page.get_by_role("button", name=name).first.wait_for(timeout=timeout)


def run_account(page: Page, label: str, suffix: str, stamp: str) -> None:
    page.goto(f"{BASE}/index", wait_until="domcontentloaded")
    page.get_by_text("体检工作台", exact=True).wait_for()
    page.get_by_text("当前体检包").wait_for()
    page.wait_for_timeout(800)

    page.get_by_role("button", name="新建体检项目").click()
    dialog = page.locator(".el-dialog:visible")
    dialog.wait_for(state="visible")
    fill_form_item(dialog, "医院名称", f"工作台验收医院{stamp}")
    fill_form_item(dialog, "负责人", f"验收{label}")
    for field, value in (("开始日期", "2026-12-08"), ("结束日期", "2026-12-19")):
        input_box = dialog.locator(f'.el-form-item:has-text("{field}") input').first
        input_box.click()
        input_box.fill(value)
        page.keyboard.press("Enter")
    fill_form_item(dialog, "核心表数量", "80")
    dialog.get_by_role("button", name="创建项目").click()
    dialog.wait_for(state="hidden")

    wait_action(page, "启动项目")
    page.get_by_text(f"工作台验收医院{stamp}").first.wait_for()
    page.screenshot(path=str(OUT / f"workbench_step1_project_{suffix}.png"), full_page=True)

    page.get_by_role("button", name="启动项目").click()
    confirm_message_box(page)
    wait_action(page, "编辑项目")

    page.get_by_role("button", name="登记数据源").click()
    dialog = page.locator(".el-dialog:visible")
    dialog.wait_for(state="visible")
    fill_form_item(dialog, "数据源名称", "工作台 HIS 脱敏导出")
    choose_option(page, dialog, "所属系统", "HIS")
    fill_form_item(dialog, "路径", str(SAMPLE_DIR))
    dialog.get_by_role("button", name="登记并预览").click()
    dialog.wait_for(state="hidden")

    drawer = page.locator(".el-drawer:visible")
    drawer.get_by_text("确认并生成资产").wait_for(timeout=90_000)
    drawer.locator(".el-table__row").first.wait_for(timeout=90_000)
    page.screenshot(path=str(OUT / f"workbench_step2_preview_{suffix}.png"), full_page=True)
    drawer.get_by_role("button", name="确认并生成资产").click()
    confirm_message_box(page)
    drawer.wait_for(state="hidden", timeout=60_000)
    wait_action(page, "新增数据源")
    page.wait_for_timeout(800)
    page.screenshot(path=str(OUT / f"workbench_step2_access_{suffix}.png"), full_page=True)

    page.get_by_role("button", name="执行扫描").click()
    wait_action(page, "重新扫描", timeout=120_000)
    page.wait_for_timeout(800)
    page.screenshot(path=str(OUT / f"workbench_step3_scan_{suffix}.png"), full_page=True)

    page.get_by_role("button", name="生成报告").click()
    wait_action(page, "重新生成", timeout=120_000)
    wait_action(page, "下载 PDF")
    page.wait_for_timeout(600)
    page.screenshot(path=str(OUT / f"workbench_step4_report_{suffix}.png"), full_page=True)

    with page.expect_download(timeout=60_000) as download_info:
        page.get_by_role("button", name="下载 PDF").click()
    download = download_info.value
    pdf_path = OUT / f"workbench_report_download_{suffix}.pdf"
    download.save_as(str(pdf_path))
    assert pdf_path.read_bytes()[:4] == b"%PDF", "下载文件不是 PDF"
    page.screenshot(path=str(OUT / f"workbench_report_download_{suffix}.png"), full_page=True)

    page.get_by_role("button", name="创建交付链接").click()
    wait_action(page, "确认交付")
    page.wait_for_timeout(600)
    page.screenshot(path=str(OUT / f"workbench_step5_delivery_pending_{suffix}.png"), full_page=True)

    page.get_by_role("button", name="确认交付").first.click()
    dialog = page.locator(".el-dialog:visible")
    dialog.wait_for(state="visible")
    fill_form_item(dialog, "客户姓名", "张主任")
    fill_form_item(dialog, "客户职务", "信息中心主任")
    dialog.locator('.el-form-item:has-text("备注") textarea').fill("工作台验收确认")
    dialog.get_by_role("button", name="确认交付").click()
    dialog.wait_for(state="hidden", timeout=30_000)
    wait_action(page, "查看交付")
    page.wait_for_timeout(900)
    body = page.locator("body").inner_text()
    assert "张主任" in body and "客户已确认" in body, body[-1200:]
    page.screenshot(path=str(OUT / f"workbench_delivery_confirmed_{suffix}.png"), full_page=True)
    page.screenshot(path=str(OUT / f"workbench_full_{suffix}.png"), full_page=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%H%M%S")
    errors: list[str] = []
    accounts = [
        ("admin", "admin123", "管理员", "admin"),
        ("checkupagentuser", "Test1234", "普通账号", "normal"),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        for username, password, label, suffix in accounts:
            token = login(username, password)
            context = browser.new_context(
                viewport={"width": 1680, "height": 1200}, accept_downloads=True
            )
            context.add_init_script(boot_script(token))
            page = context.new_page()
            page.set_default_timeout(45_000)
            page.on(
                "pageerror",
                lambda exc, who=label: errors.append(f"{who} pageerror: {exc}"),
            )
            page.on(
                "console",
                lambda msg, who=label: errors.append(f"{who} console: {msg.text}")
                if msg.type == "error"
                and "Permissions policy" not in msg.text
                and "Failed to load resource" not in msg.text
                else None,
            )
            run_account(page, label, suffix, stamp + suffix)
            context.close()
        browser.close()

    if errors:
        print("ERRORS:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("OK: admin and normal workbench flows passed")


if __name__ == "__main__":
    main()
