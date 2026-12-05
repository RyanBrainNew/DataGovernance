#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DEST="${1:-$(cd "$(dirname "$0")" && pwd)/wheelhouse}"
mkdir -p "$DEST"

for version in 3.12 3.13 3.14; do
  abi="cp${version/./}"
  python3 -m pip download \
    -r "$ROOT/requirements-acceptance.txt" \
    -d "$DEST" \
    --only-binary=:all: \
    --python-version "$version" \
    --implementation cp \
    --abi "$abi" \
    --platform manylinux2014_x86_64
done

echo "wheelhouse: $DEST"
