#!/usr/bin/env python3
"""Read the index line by line: each column of each index page (PDF 1652–1681) is straightened, cut into its
printed lines by the white between them, and each line read alone by Apple Vision, which reads a single line far
better than a page of two skewed columns.

    python3 scripts/index_lines.py          # writes proofreading/readings/index-lines/NNNN-C.tsv
    python3 scripts/index_lines.py 1652     # one page

Each row: the line's indent from the column's edge, its middle on the page (pixels, y), and Vision's reading. Needs
macOS (scripts/tools/vision_ocr.swift, compiled on first use) and the page images (scripts/crops.py).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crops  # noqa: E402
import index_draft  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "proofreading" / "readings" / "index-lines"
HELPER = ROOT / "scripts" / "tools" / "vision_ocr.swift"


def ink_rows(img):
    """The share of dark pixels in each row of a grey image."""
    w, h = img.size
    px = img.point(lambda v: 255 if v < 140 else 0).resize((1, h), Image.BOX)
    return [px.getpixel((0, y)) / 255 for y in range(h)]


def straighten(col):
    """The column turned by the angle (within ±1.5°) that makes its lines' rows sharpest."""
    best, at = -1, 0
    small = col.resize((col.width // 4, col.height // 4))
    for a10 in range(-15, 16):
        r = small.rotate(a10 / 10, resample=Image.BILINEAR, fillcolor=255)
        rows = r.point(lambda v: 255 if v < 140 else 0).resize((1, r.height), Image.BOX)
        vals = [rows.getpixel((0, y)) for y in range(r.height)]
        score = sum(v * v for v in vals)
        if score > best:
            best, at = score, a10 / 10
    return col.rotate(at, resample=Image.BICUBIC, fillcolor=255), at


def cut_lines(col):
    """The (top, bottom) of each printed line. The lines stand at an even pitch (about 48 rows): the pitch is found by
    autocorrelation of the rows' ink, the cuts laid at that pitch between the lines and each moved to the thinnest row
    near it, so that the grid follows the page. A blank between letters of the alphabet is passed over."""
    rows = ink_rows(col)
    h = len(rows)
    mean = sum(rows) / h
    d = [r - mean for r in rows]
    pitch = max(range(40, 60), key=lambda p: sum(d[i] * d[i + p] for i in range(h - p)))
    cuts = []
    y = next((i for i, v in enumerate(rows) if v > 0.08), h)
    # the first cut: the thinnest row just above the first line
    y = min(range(max(0, y - pitch // 2), y + 1), key=lambda r: rows[r])
    while y < h:
        cuts.append(y)
        guess = y + pitch
        if guess >= h:
            break
        y = min(range(max(y + 30, guess - 9), min(h, guess + 10)), key=lambda r: (rows[r], abs(r - guess)))
    cuts.append(h)
    return [[a, b] for a, b in zip(cuts, cuts[1:]) if max(rows[a:b] or [0]) > 0.02]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "vision_ocr"
        subprocess.run(["swiftc", "-O", str(HELPER), "-o", str(exe)], check=True)
        pages = [int(a) for a in sys.argv[1:]] or sorted(index_draft.INDEX_PAGES)
        for pdf in pages:
            page = crops.page_image(pdf).convert("L")
            W, H = page.size
            words = index_draft.hocr_words(pdf)
            g = index_draft.gutter(words)
            top = 1060 if pdf == 1652 else 0
            for c in (0, 1):
                x0, x1 = (0, g) if c == 0 else (g, W)
                col, angle = straighten(page.crop((x0, top, x1, H)))
                inked = [x for x in range(col.width)
                         if sum(1 for y in range(0, col.height, 4) if col.getpixel((x, y)) < 140) > 3]
                left = min(inked) if inked else 0
                files, spans = [], []
                for k, (a, b) in enumerate(cut_lines(col)):
                    im = ImageOps.expand(col.crop((0, a - 4, col.width, b + 4)), border=20, fill=255)
                    im = im.resize((im.width * 2, im.height * 2), Image.BICUBIC)
                    f = Path(tmp) / f"{pdf}-{c}-{k:03d}.png"
                    im.save(f)
                    files.append(str(f))
                    spans.append((a, b))
                res = subprocess.run([str(exe), *files], capture_output=True, text=True).stdout
                rows = []
                for block, (a, b) in zip(res.split("== ")[1:], spans):
                    obs = []
                    for ln in block.splitlines()[1:]:
                        box, t = ln.split("\t", 1)
                        fx0, fy0, fx1, fy1 = map(float, box.split())
                        if fy1 - fy0 > 0.45:                # the line itself, not a sliver of its neighbour
                            obs.append((fx0, t.strip()))
                    if not obs:                             # kept, so that another reading can fill it
                        rows.append(f"\t{top + (a + b) / 2:.0f}\t")
                        continue
                    obs.sort()
                    w2 = (col.width + 40) * 2
                    indent = obs[0][0] * w2 / 2 - 20 - left
                    rows.append(f"{indent:.0f}\t{top + (a + b) / 2:.0f}\t{' '.join(t for _, t in obs)}")
                (OUT / f"{pdf}-{c}.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
                print(f"PDF {pdf} column {c}: {len(rows)} lines (turned {angle}°)", flush=True)


if __name__ == "__main__":
    main()
