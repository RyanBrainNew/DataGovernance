import os

import fitz


BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "source")


def main():
    for fn in ["yibang_company.pdf", "high_quality_dataset.pdf"]:
        path = os.path.join(BASE, fn)
        doc = fitz.open(path)
        print("=====", fn, "pages", len(doc))
        texts = []
        for index, page in enumerate(doc):
            text = page.get_text("text")
            texts.append(f"\n\n----- PAGE {index + 1} -----\n{text}")
            print(f"--- p{index + 1} chars={len(text)} images={len(page.get_images(full=True))}")
        out = os.path.join(BASE, fn.replace(".pdf", ".txt"))
        with open(out, "w", encoding="utf-8") as handle:
            handle.write("".join(texts))


if __name__ == "__main__":
    main()
