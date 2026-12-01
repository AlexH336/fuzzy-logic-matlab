#!/usr/bin/env python3
"""Count image links and pipe tables in each generated report and check that
every linked image exists relative to the .md file. Exits non-zero on failure."""
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "odovzdanie"
MINIMUM = {1: (12, 4), 2: (6, 2), 3: (14, 5)}  # (images, tables) without GUI shots


def check(n):
    md = OUT / f"Zadanie_{n}_Hantak.md"
    if not md.is_file():
        print(f"Zadanie {n}: chýba {md}")
        return False
    text = md.read_text(encoding="utf-8")
    links = re.findall(r"^!\[[^\]]*\]\(([^)]+)\)$", text, flags=re.M)
    tables = len(re.findall(r"^\|(?:\s*:?-{3,}:?\s*\|)+\s*$", text, flags=re.M))
    broken = [p for p in links if not (md.parent / p).is_file()]
    need_img, need_tab = MINIMUM[n]
    ok = len(links) >= need_img and tables >= need_tab and not broken
    print(f"Zadanie {n}: {len(links)} obrázkov (min {need_img}), {tables} tabuliek (min {need_tab}), "
          f"{len(broken)} neplatných odkazov -> {'OK' if ok else 'CHYBA'}")
    for p in broken:
        print("  chýba:", p)
    return ok


if __name__ == "__main__":
    results = [check(n) for n in (1, 2, 3)]
    sys.exit(0 if all(results) else 1)
