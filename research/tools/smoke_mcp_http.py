"""启动本机 MCP HTTP 服务并验证两阶段接入工具可发现。"""

from __future__ import annotations

import asyncio
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client


ROOT = Path(__file__).resolve().parents[2]
PORT = 18766


def wait_for_port(port: int, timeout: float = 15.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.4)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.2)
    raise RuntimeError(f"MCP HTTP 端口未启动：{port}")


async def verify_tools() -> list[str]:
    async with streamable_http_client(f"http://127.0.0.1:{PORT}/mcp") as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            return sorted(tool.name for tool in tools.tools)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="checkup-mcp-http-") as temp:
        env = {
            **os.environ,
            "CHECKUP_DB_PATH": str(Path(temp) / "mcp.db"),
            "CHECKUP_DATA_DIR": temp,
            "PYTHONPATH": str(ROOT),
        }
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "app.mcp_server",
                "--http",
                "--port",
                str(PORT),
            ],
            cwd=ROOT,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            wait_for_port(PORT)
            tools = asyncio.run(verify_tools())
            required = {"prepare_source_import", "commit_source_import", "get_agent_confirmation"}
            missing = required - set(tools)
            if missing:
                raise RuntimeError(f"缺少 MCP 工具：{sorted(missing)}")
            print(f"PASS MCP HTTP · {len(tools)} tools · 127.0.0.1:{PORT}")
        finally:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
