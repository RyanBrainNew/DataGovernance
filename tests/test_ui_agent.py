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
CSV_DIR = ROOT / "sample-data" / "csv"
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
    store = tmp_path_factory.mktemp("agent-ui")
    env = {
        **os.environ,
        "CHECKUP_DB_PATH": str(store / "agent.db"),
        "CHECKUP_DATA_DIR": str(store),
        "PYTHONPATH": str(ROOT),
    }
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


def test_agent_conversation_preview_and_confirm(server: str):
    project = httpx.post(
        f"{server}/api/projects",
        json={
            "hospital_name": "AI 接入测试医院",
            "hospital_level": "三级甲等",
            "owner": "王工",
            "start_date": "2026-12-08",
            "end_date": "2026-12-19",
            "data_mode": "file",
            "systems": ["HIS", "EMR", "LIS"],
            "table_budget": 60,
            "notes": "",
        },
    ).json()
    httpx.post(
        f"{server}/api/projects/{project['id']}/activate",
        json={"acknowledge_warnings": False},
    ).raise_for_status()

    with playwright.sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=str(CHROME), headless=True, args=["--no-sandbox"]
        )
        page = browser.new_page(viewport={"width": 1560, "height": 980})
        errors: list[str] = []
        page.on(
            "console",
            lambda message: errors.append(f"console {message.type}: {message.text}")
            if message.type == "error"
            else None,
        )
        page.on("pageerror", lambda error: errors.append(f"pageerror: {error}"))
        expect = playwright.expect

        page.goto(f"{server}/agent", wait_until="networkidle")
        expect(page.locator("#projectSelect")).to_contain_text("AI 接入测试医院")
        page.fill("#chatInput", f"接入 HIS 的 CSV 目录 {CSV_DIR}")
        page.click("#chatForm button[type=submit]")

        expect(page.locator("[data-commit]")).to_be_visible(timeout=15_000)
        expect(page.locator("#canvasStage")).to_have_text("待人工确认")
        assert httpx.get(f"{server}/api/projects/{project['id']}/assets").json()["total"] == 0
        page.screenshot(path=str(ROOT / "research" / "source" / "agent_ui_preview.png"), full_page=True)

        page.locator("[data-commit]").click()
        expect(page.locator("#canvasStage")).to_have_text("已写入", timeout=15_000)
        expect(page.locator("#traceList")).to_contain_text("commit_source_import")
        assert httpx.get(f"{server}/api/projects/{project['id']}/assets").json()["total"] == 12

        assert errors == [], errors
        browser.close()
