import json

from playwright.sync_api import sync_playwright


CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto("https://www.ebondhm.com/artificialIntelligence", wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(2500)
        info = page.evaluate(
            """
            () => {
              const out = [];
              document.querySelectorAll('*').forEach(el => {
                if (el.scrollHeight > el.clientHeight + 100 && el.clientHeight > 300) {
                  const s = getComputedStyle(el);
                  out.push({tag: el.tagName, cls: el.className, id: el.id,
                            sh: el.scrollHeight, ch: el.clientHeight,
                            overflow: s.overflowY, position: s.position});
                }
              });
              return out;
            }
            """
        )
        print(json.dumps(info, ensure_ascii=False, indent=2))
        browser.close()


if __name__ == "__main__":
    main()
