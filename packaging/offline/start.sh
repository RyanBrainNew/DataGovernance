#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ ! -d "$ROOT/app" ]; then
  ROOT="$(cd "$(dirname "$0")/.." && pwd)"
fi
cd "$ROOT"
PORT="${PORT:-8000}"

if command -v python3 >/dev/null 2>&1; then
  PYTHON=python3
elif command -v python >/dev/null 2>&1; then
  PYTHON=python
else
  echo "未找到 Python 3.12+，请先安装 Python"
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  "$PYTHON" -m venv .venv
fi

if [ "${SKIP_INSTALL:-0}" != "1" ]; then
  if [ ! -d "wheelhouse" ]; then
    echo "缺少 wheelhouse 目录，请先在联网机器运行 build_wheelhouse.sh"
    exit 1
  fi
  REQUIREMENTS="requirements-acceptance.txt"
  [ -f "$REQUIREMENTS" ] || REQUIREMENTS="requirements.txt"
  .venv/bin/python -m pip install --no-index --find-links wheelhouse -r "$REQUIREMENTS"
fi

mkdir -p data
if [ ! -f data/.secret_key ]; then
  "$PYTHON" - <<'PY'
import base64, os, pathlib
path = pathlib.Path("data/.secret_key")
path.write_text(base64.b64encode(os.urandom(32)).decode("ascii"), encoding="ascii")
PY
fi

export CHECKUP_SECRET_KEY="$(cat data/.secret_key)"
export CHECKUP_DB_PATH="$ROOT/data/checkup.db"
export CHECKUP_DATA_DIR="$ROOT/data"
export CHECKUP_PUBLIC_BASE_URL="http://127.0.0.1:${PORT}"

if [ -z "${CHECKUP_CHROME_PATH:-}" ]; then
  for candidate in /usr/bin/chromium /usr/bin/chromium-browser /usr/bin/google-chrome; do
    if [ -x "$candidate" ]; then
      export CHECKUP_CHROME_PATH="$candidate"
      break
    fi
  done
fi

echo "澄源体检服务: http://127.0.0.1:${PORT}"
echo "API 文档:     http://127.0.0.1:${PORT}/api/docs"
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT"
