from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright


CHROME = r"C:\Users\Administrator.SC-202402081735\AppData\Local\ms-playwright\chromium-1255\chrome-win64\chrome.exe"
ROOT = Path(__file__).resolve().parents[2] / "prototype"
OUT = Path(__file__).resolve().parents[1] / "source" / "prototype_shots"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.goto((ROOT / "checkup.html").as_uri(), wait_until="networkidle")
        page.locator('.stage-item[data-action="go-stage"][data-stage="5"]').click()
        page.wait_for_timeout(300)
        pdf_path = OUT / "checkup_report.pdf"
        page.pdf(path=str(pdf_path), format="A4", print_background=True)
        browser.close()

    doc = fitz.open(pdf_path)
    print("pages", len(doc))
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(1.8, 1.8), alpha=False)
    pix.save(OUT / "checkup_report_p1.png")
    print("saved", OUT / "checkup_report_p1.png")


if __name__ == "__main__":
    main()
