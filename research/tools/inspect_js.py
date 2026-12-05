import os
import re


BASE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source", "site", "assets"
)


def main():
    for name in os.listdir(BASE):
        if not name.endswith(".js"):
            continue
        text = open(os.path.join(BASE, name), encoding="utf-8", errors="ignore").read()
        print("\n=====", name, len(text))
        routes = sorted(set(re.findall(r'path:"([^"]+)"', text)))
        paths = sorted(set(re.findall(r'"(/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*)"', text)))
        chinese = sorted(set(re.findall(r"[\u4e00-\u9fff][\u4e00-\u9fff\w·（）()、，。：\- ]{2,40}", text)))
        print("ROUTES:", routes[:80])
        print("PATHS:", [p for p in paths if len(p) < 50][:120])
        print("CHINESE sample:", len(chinese))
        print("\n".join(chinese[:300]))


if __name__ == "__main__":
    main()
