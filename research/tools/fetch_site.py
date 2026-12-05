import os
import re
import urllib.request


BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source", "site")
ROOT = "https://www.ebondhm.com"
ASSETS = [
    "/assets/index-D33NUyAK.js",
    "/assets/vendor-CccfS338.js",
    "/assets/artificialIntelligence-C5Nwzuyz.js",
    "/assets/common-Bah77Y8x.js",
    "/assets/common-ChV_12o6.css",
    "/assets/artificialIntelligence-BPUs--vl.css",
    "/assets/index-Dtt3x5Bc.css",
]


def fetch(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        data = response.read()
    with open(path, "wb") as handle:
        handle.write(data)
    print(len(data), path)


def main():
    fetch(ROOT + "/", os.path.join(BASE, "index.html"))
    for asset in ASSETS:
        try:
            fetch(ROOT + asset, os.path.join(BASE, asset.lstrip("/")))
        except Exception as exc:
            print("ERR", asset, exc)


if __name__ == "__main__":
    main()
