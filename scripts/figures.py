#!/usr/bin/env python3
"""Cut the figures from the scan: artwork/figure-ID.jpg, as baseline RGB JPEG (Kindle readers want baseline). The
book's figures are the drawings of the thought-transference experiments in the appendices to Chapter VI (Vol. I,
pp. 604–627, Plates I–IV among them) and the table of Louis V.'s six states (pp. 342–343), set across the page; the
edition numbers them for its own use only. A drawing has its paper whitened and its lines
darkened.

    python3 scripts/figures.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crops  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LONGEST = 1800          # pixels on the longer side, at most

# figure -> (kind, [(PDF page, box in the scan's pixels), ...], quarter turns clockwise, boxes to whiten), each box
# checked on the page; a box is trimmed to its ink
FIGURES = {
    # the thought-transference drawings of 630 B (Vol. I, pp. 604–611): each original and its reproduction
    "1": ("line", [(651, (120, 405, 2330, 1530))], 0, []),
    "2": ("line", [(651, (120, 2082, 2330, 3550))], 0, []),
    "3": ("line", [(652, (120, 450, 2330, 1735))], 0, []),
    "4": ("line", [(652, (120, 2390, 2330, 3555))], 0, []),
    "5": ("line", [(653, (120, 434, 2330, 1508))], 0, []),
    "6": ("line", [(653, (120, 1966, 2330, 2718))], 0, []),
    "7": ("line", [(653, (120, 2997, 2330, 3540))], 0, []),
    "8": ("line", [(654, (120, 442, 2330, 1624))], 0, []),
    "9": ("line", [(654, (120, 2311, 2330, 2774))], 0, []),
    "10": ("line", [(654, (120, 3105, 2330, 3550))], 0, []),
    "11": ("line", [(655, (120, 392, 2330, 1578))], 0, []),
    "12": ("line", [(655, (120, 2064, 2330, 3562))], 0, []),
    "13": ("line", [(656, (120, 451, 2330, 1800))], 0, []),
    "14": ("line", [(656, (120, 2510, 2330, 3710))], 0, []),
    "15": ("line", [(657, (120, 574, 2330, 1672))], 0, []),
    "16": ("line", [(657, (120, 2387, 2330, 3528))], 0, []),
    "17": ("line", [(658, (120, 564, 2330, 1846))], 0, []),
    "18": ("line", [(658, (120, 2330, 2400, 3800))], 0, []),
    # Sir Oliver Lodge's experiments (p. 612): the tetrahedron, and the two originals and their reproduction
    "19": ("line", [(659, (120, 1632, 1400, 1958))], 0, []),
    "20": ("line", [(659, (120, 2622, 2330, 2915))], 0, []),
    # Mr. Rawson's experiments (pp. 615–618), the figures lettered as printed
    "21": ("line", [(662, (120, 622, 2330, 3900))], 0, []),
    "22": ("line", [(663, (120, 240, 2330, 3300))], 0, []),
    "23": ("line", [(664, (120, 240, 2330, 3900))], 0, []),
    "24": ("line", [(665, (120, 240, 2330, 1112))], 0, []),
    # Mr. Kirk's experiment (p. 620): Miss G.'s drawings of her impressions
    "25": ("line", [(667, (120, 350, 2330, 1010))], 0, []),
    # Plates I–IV of M. Glardon's experiments (pp. 624–627)
    "26": ("line", [(671, (120, 300, 2330, 3900))], 0, []),
    "27": ("line", [(672, (120, 240, 2330, 3920))], 0, []),
    "28": ("line", [(673, (120, 290, 2330, 3920))], 0, []),
    "29": ("line", [(674, (120, 240, 2330, 3920))], 0, []),
    # Mr. Despard's diagram (p. 633)
    "32": ("line", [(680, (1790, 1300, 2260, 1780))], 0, []),
    # the table of Louis V.'s six states (pp. 342–343), printed across the page, set upright
    "30": ("table", [(389, (150, 250, 2385, 3990))], 1, []),
    "31": ("table", [(390, (85, 240, 2300, 3990))], 1, []),
}


def trim(im, kind):
    """The box cut to its ink, with a margin."""
    ink = im.point(lambda v: 255 if v < (150 if kind in ("line", "table") else 200) else 0)
    bb = ink.getbbox()
    if not bb:
        return im
    m = 12
    return im.crop((max(0, bb[0] - m), max(0, bb[1] - m), min(im.width, bb[2] + m), min(im.height, bb[3] + m)))


def flat(im, paper):
    """The image divided by its paper, so that a shadow reads as white."""
    a, b = im.tobytes(), paper.tobytes()
    return Image.frombytes("L", im.size, bytes(min(255, x * 255 // max(y, 1)) for x, y in zip(a, b)))


def cut(kind, pdf, box, erase):
    page = crops.page_image(pdf).convert("L")
    for q, (x0, y0, x1, y1) in erase:
        if q == pdf:
            page.paste(255, (x0, y0, x1, y1))
    return trim(page.crop(box), kind)


def main():
    out_dir = ROOT / "artwork"
    out_dir.mkdir(exist_ok=True)
    for fid, (kind, boxes, turns, erase) in FIGURES.items():
        parts = [cut(kind, pdf, box, erase) for pdf, box in boxes]
        if len(parts) == 1:
            im = parts[0]
        else:       # side by side, their feet on one line, as printed
            gap = 80
            w = sum(p.width for p in parts) + gap * (len(parts) - 1)
            h = max(p.height for p in parts)
            im = Image.new("L", (w, h), 255)
            x = 0
            for p in parts:
                im.paste(p, (x, h - p.height))
                x += p.width + gap
        if turns:
            im = im.rotate(-90 * turns, expand=True)
        if kind == "table":      # the gutter's shadow lifted: each pixel against the paper around it
            paper = im.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(25))
            im = flat(im, paper)
            im = im.point(lambda v: 255 if v > 185 else int(v * 0.6))
        elif kind == "line":
            im = ImageOps.autocontrast(im, cutoff=(2, 8))
            im = im.point(lambda v: 255 if v > 160 else int(v * 0.7))     # the paper and its stains white
        else:       # the halftone's screen softened, so that it neither beats when shrunk nor swells the file
            im = ImageOps.autocontrast(im.filter(ImageFilter.GaussianBlur(1.2)), cutoff=(0.5, 0.5))
        if max(im.size) > LONGEST:
            f = LONGEST / max(im.size)
            im = im.resize((round(im.width * f), round(im.height * f)), Image.LANCZOS)
        out = out_dir / f"figure-{fid}.jpg"
        im.convert("RGB").save(out, "JPEG", quality=88, progressive=False, optimize=True, subsampling=0)
        print(out.relative_to(ROOT), im.size, f"{out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
