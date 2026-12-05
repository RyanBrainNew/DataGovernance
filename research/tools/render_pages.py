import os
import sys

import fitz


BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source")
OUT = os.path.join(BASE, "pages")


def main():
    os.makedirs(OUT, exist_ok=True)
    fn = sys.argv[1] if len(sys.argv) > 1 else "high_quality_dataset.pdf"
    pages = [int(value) for value in sys.argv[2:]] if len(sys.argv) > 2 else None
    doc = fitz.open(os.path.join(BASE, fn))
    for index, page in enumerate(doc):
        page_no = index + 1
        if pages and page_no not in pages:
            continue
        pix = page.get_pixmap(matrix=fitz.Matrix(2.2, 2.2), alpha=False)
        out = os.path.join(OUT, f"{fn.replace('.pdf', '')}_p{page_no:02d}.png")
        pix.save(out)
        print(out, pix.width, pix.height)


if __name__ == "__main__":
    main()
