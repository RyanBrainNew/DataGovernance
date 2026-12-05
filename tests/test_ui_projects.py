from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest


ROOT = Path(__file__).resolve().parents[1]
CHROME = (
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "ms-playwright"
    / "chromium-1255"
    / "chrome-win64"
    / "chrome.exe"
)

playwright = pytest.importorskip("playwright.sync_api")


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    if not CHROME.exists():
        pytest.skip(f"未找到 Chromium：{CHROME}")
    port = free_port()
    db_path = tmp_path_factory.mktemp("ui") / "ui.db"
    env = {**os.environ, "CHECKUP_DB_PATH": str(db_path), "PYTHONPATH": str(ROOT)}
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                if httpx.get(f"{base}/api/health", timeout=0.5).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.1)
        else:
            raise RuntimeError("测试服务未能启动")
        yield base
    finally:
        process.terminate()
        process.wait(timeout=10)


def test_project_workspace_flow(server: str):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(CHROME), headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        errors: list[str] = []
        page.on(
            "console",
            lambda message: errors.append(f"console {message.type}: {message.text}")
            if message.type == "error"
            else None,
        )
        page.on("pageerror", lambda error: errors.append(f"pageerror: {error}"))
        page.on("dialog", lambda dialog: dialog.accept())

        page.goto(server, wait_until="networkidle")
        expect = playwright.expect
        expect(page.get_by_test_id("empty-state")).to_be_visible()

        page.get_by_test_id("new-project").click()
        page.fill("#hospitalName", "鲁中医科大学附属医院")
        page.select_option("#hospitalLevel", "三级甲等")
        page.fill("#owner", "王工")
        page.fill("#startDate", "2026-12-08")
        page.fill("#endDate", "2026-12-19")
        page.fill("#tableBudget", "80")
        expect(page.locator("#systemCount")).to_contain_text("5")
        page.get_by_test_id("submit-project").click()

        expect(page.get_by_test_id("detail-title")).to_have_text("鲁中医科大学附属医院")
        expect(page.get_by_test_id("status-badge")).to_have_text("待启动")
        expect(page.get_by_test_id("audit-list")).to_contain_text("创建项目")

        page.get_by_test_id("activate-project").click()
        expect(page.get_by_test_id("status-badge")).to_have_text("进行中")
        expect(page.get_by_test_id("audit-list")).to_contain_text("启动项目")

        page.reload(wait_until="networkidle")
        expect(page.get_by_test_id("detail-title")).to_have_text("鲁中医科大学附属医院")
        expect(page.get_by_test_id("status-badge")).to_have_text("进行中")

        page.click("a.ws-back")
        expect(page.get_by_test_id("project-row")).to_have_count(1)
        expect(page.get_by_test_id("project-row")).to_contain_text("鲁中医科大学附属医院")

        assert errors == [], errors
        browser.close()


def test_scope_warning_requires_acknowledgement(server: str):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(executable_path=str(CHROME), headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("dialog", lambda dialog: dialog.accept())
        expect = playwright.expect

        page.goto(server, wait_until="networkidle")
        page.get_by_test_id("new-project").click()
        page.fill("#hospitalName", "范围超限测试医院")
        page.select_option("#hospitalLevel", "二级甲等")
        page.fill("#owner", "李工")
        page.fill("#tableBudget", "140")
        page.locator('.ws-system-option:has(input[value="YB"])').click()
        expect(page.locator("#scopePreview")).to_contain_text("超过标准范围")

        page.get_by_test_id("submit-project").click()
        expect(page.get_by_test_id("scope-warnings")).to_be_visible()
        page.get_by_test_id("activate-project").click()

        expect(page.get_by_test_id("confirm-activate")).to_be_visible()
        page.get_by_test_id("confirm-activate").click()
        expect(page.locator("#activateError")).to_contain_text("请先勾选确认")

        page.get_by_test_id("ack-warnings").check()
        page.get_by_test_id("confirm-activate").click()
        expect(page.get_by_test_id("status-badge")).to_have_text("进行中")
        expect(page.get_by_test_id("audit-list")).to_contain_text("确认 2 条范围提示")
        browser.close()
