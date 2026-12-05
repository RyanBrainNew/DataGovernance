import html
import os
import re
import sys


BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source")


def main():
    name = sys.argv[1]
    path = os.path.join(BASE, name)
    page = open(path, encoding="utf-8", errors="ignore").read()
    raw = page
    raw = re.sub(r"<script.*?</script>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<style.*?</style>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<svg.*?</svg>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<(br|/p|/div|/li|/h[1-6]|/tr)[^>]*>", "\n", raw, flags=re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(raw)
    text = re.sub(r"\n{2,}", "\n", text)
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    out = os.path.join(BASE, name.rsplit(".", 1)[0] + ".txt")
    open(out, "w", encoding="utf-8").write(text)
    print(text[:12000])


if __name__ == "__main__":
    main()
