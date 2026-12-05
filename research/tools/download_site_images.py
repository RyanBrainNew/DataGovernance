import json
import os
import urllib.request


BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source", "site")
OUT = os.path.join(BASE, "images")


def main():
    os.makedirs(OUT, exist_ok=True)
    data = json.load(open(os.path.join(BASE, "crawl.json"), encoding="utf-8"))
    seen = set()
    for route, info in data.items():
        for image in info.get("images", []):
            src = image["src"]
            if not src or src in seen or image["w"] < 200:
                continue
            seen.add(src)
            name = src.split("/")[-1]
            path = os.path.join(OUT, name)
            if os.path.exists(path):
                continue
            try:
                req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as response:
                    content = response.read()
                with open(path, "wb") as handle:
                    handle.write(content)
                print(len(content), name)
            except Exception as exc:
                print("ERR", name, exc)


if __name__ == "__main__":
    main()
