#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB of *Human Personality and Its Survival of Bodily Death* (Frederic W. H. Myers;
Longmans, Green, and Co., London, New York and Bombay, 1903, in two volumes).

    python3 scripts/build_epub.py      # writes build/Human Personality and Its Survival of Bodily Death.epub

Sources, all made from free readings of the scans and settled on the scans themselves (docs/plan.md):
  proofreading/text-final.md      the text of both volumes, page by page (scripts/layout.py, notes.py, find_italics.py);
                                  its markup is described in scripts/layout.py
  proofreading/index.md           the index, an entry to a line (scripts/index_build.py)
  proofreading/about.html         the note on the text
  artwork/figure-N.jpg            the drawings, plates and the two tables of Louis V. (scripts/figures.py)

Page numbers: the `<!-- Page N -->` markers are pages of the scan PDFs, Volume II's with 1000 added. A page is
labelled with its volume, as the index cites it: i.185, ii.143; the preliminary pages i.vii, ii.vii. Volume I's printed
page is N - 47 from Chapter I (PDF 48, p. 1) and its roman page N - 1; Volume II's is N - 1021 and N - 1003.

The book's own system of reference is made live: each section (100, 101, … 1013) and each Appendix (207 A, 223 B)
is an anchor, and a reference to one ("see 223 A", "§ 512", "sections 233 to 236", the Syllabuses' entries) a link.
"""
import html
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
INDEX_MD = ROOT / "proofreading" / "index.md"
ABOUT = ROOT / "proofreading" / "about.html"
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
TITLE = "Human Personality and Its Survival of Bodily Death"
OUT = ROOT / "build" / f"{TITLE}.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "reader-edition/human-personality/1903"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.0", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/human-personality"
SCANS = ["https://archive.org/details/humanpersonality01myeruoft",
         "https://archive.org/details/humanpersonality02myeruoft"]

VOL1 = range(2, 748)          # i.i to i.700
VOL2 = range(1004, 1682)      # ii.i to ii.660, the last page of the index
INDEX_PAGES = range(1649, 1682)          # a blank, the half-title (p. 629), a blank, the index
CONTENTS_PAGES = [12, 1008]              # the printed Contents of each volume
FIGURES = ROOT / "artwork"


def roman(n):
    out = ""
    for v, s in ((50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out += s
            n -= v
    return out


def page_label(pdf):
    if pdf in VOL1:
        return "i." + (roman(pdf - 1) if pdf < 48 else str(pdf - 47))
    if pdf in VOL2:
        return "ii." + (roman(pdf - 1003) if pdf < 1022 else str(pdf - 1021))
    return None


def page_order(label):
    vol, p = label.split(".")
    return (len(vol), 0 if not p.isdigit() else 1, int(p) if p.isdigit() else len(p) * 100 + sum(map(ord, p)))


# Each figure's width as a share of the text's (the column is about 2,210 pixels of the scan)
FIGURE_WIDTH = {**{n: 92 for n in (1, 2, 3, 4, 5, 6, 10, 12, 15, 16, 20, 24)}, 7: 75, 8: 70, 9: 59, 11: 70,
                13: 73, 14: 48, 17: 77, 18: 64, 19: 9, 21: 62, 22: 64, 23: 58, 25: 60, 26: 62, 27: 60, 28: 62,
                29: 60, 30: 100, 31: 100, 32: 19}
DRAWN = "Two line drawings side by side: the original the agent looked at (left) and the percipient’s reproduction"
FIGURE_ALT = {
    1: f"{DRAWN} (right), No. 1.", 2: f"{DRAWN} (right), No. 2.", 3: f"{DRAWN} (right), No. 3.",
    4: f"{DRAWN} (right), No. 4.", 5: f"{DRAWN} (right), No. 5.",
    6: "Line drawing, No. 6: the original, a scene at the bottom of the sea with shells and a fish.",
    7: "Line drawing, No. 6: Miss Edwards’s reproduction, a snail-like shape and a fish.",
    8: f"{DRAWN} (right), No. 8.",
    9: "Line drawing, No. 9: the original, a set of linked rings.",
    10: "Line drawing, No. 9: Miss Relph’s reproduction, a row of rings.",
    11: f"{DRAWN} (right), No. 10.", 12: f"{DRAWN} (right), No. 11.",
    13: "Line drawing, No. 12: the original.", 14: "Line drawing, No. 12: Miss Relph’s reproduction.",
    15: "Line drawing, No. 15: the original, a face like a mask.",
    16: "Line drawing, No. 15: Miss Edwards’s reproduction, a mask such as is worn at a pantomime.",
    17: "Line drawing, No. 16: the original.", 18: "Line drawing, No. 16: the reproduction.",
    19: "A small drawing: a triangle with lines from each corner to its centre, like a tetrahedron seen from above.",
    20: "Two originals, a square and a cross, and the reproduction, a square with a cross drawn through it.",
    21: "Line drawings marked O. (original) and R. (reproduction): 1 O. a cow, 1 R. a pig with a curling tail; "
        "2 O. a triangle, 2 R. a cat with a long tail.",
    22: "Line drawings marked O. and R.: 3 a hand (an open hand; a hand pointing), 4 an ear, 5 a ring, 6 a plant "
        "in a pot.",
    23: "Line drawings marked O. and R.: 1 a nose and a foot, 2 a foot and a boot, 3 a tea-caddy and a barrel, "
        "4 two bottles, 5 a clock on the wall and a clock on a mantelpiece.",
    24: "Line drawings, O. 6 and R. 6: a chair, and an armchair.",
    25: "Two drawings in heavy shading of a dark rounded shape with upright fingers, like a man’s hand.",
    26: "Plate I: drawings marked O. (original) and R. (reproduction) divided by dotted lines: crossed lines, "
        "a cloud-like sketch, ovals and rings.",
    27: "Plate II: drawings marked O. and R.: a zigzag border, crossed lines, a coil, a crossed box, and a field of "
        "zigzags.",
    28: "Plate III: drawings marked O. and R.: a flower and leaf, small flower shapes, a Maltese cross, and a wavy "
        "column.",
    29: "Plate IV: drawings marked O. and R.: spirals, a sheaf of lines like a comet, and the words “In 1899.”",
    30: "A table of Louis V.’s six states at Rochefort in 1885, set across the page: for each date, his attacks and "
        "history, and thick rules marking the states (I.–VI.) in which he was found.",
    31: "The table of Louis V.’s six states continued, set across the page, with the same columns.",
    32: "A small drawing: a square in a heavy outline.",
}


# ---------------------------------------------------------------------------------------------------------------
# Typesetting
# ---------------------------------------------------------------------------------------------------------------

PB_OPEN, PB_CLOSE = "\x03", "\x04"
NOTE_LINE = layout.NOTE_LINE
ANCHORS = {}          # "s223", "s223A", "syl223" -> the file it is in


def pb(label):
    return (f'<span class="pb" id="p{label}" epub:type="pagebreak" role="doc-pagebreak" '
            f'aria-label="Page {label}" title="Page {label}"></span>')


def small_caps(s):
    """Words the book sets in capitals as small capitals; a numeral (XI, LXX) and S.P.R. stay as they are."""
    def sc(m):
        w = m.group(0)
        if re.fullmatch(r"[IVXLC]+", w):
            return w
        return f'<span class="sc">{w[0] + w[1:].lower()}</span>'
    return re.sub(r"(?<![\w&;.])[A-ZÀ-Ý][A-ZÀ-Ý’]*[A-ZÀ-Ý](?![\w’.])", sc, s)


REF_WORD = r"(?:§§?|[Ss]ections?|[Ss]ee(?: also)?|[Cc]f\.|[Cc]p\.)"
NUM = r"\d{3,4}(?! ?[A-H]\b)(?!\d)"
APP = r"\d{3,4} ?[A-H](?![\w’])"


def xrefs(s, here=""):
    """Link the book's references to its sections and Appendices, where such a section or Appendix exists: an
    Appendix (223 A) anywhere but after p./pp./vol.; a section's bare number only after §, section(s), see or cf.,
    and the numbers listed with it (sections 233 to 236, see 231 and 232)."""
    def target(n, letter=""):
        key = f"s{n}{letter}"
        f = ANCHORS.get(key)
        return None if f is None else (f"#{key}" if f == here else f"{f}#{key}")

    def app(m):
        before = s[max(0, m.start() - 6):m.start()]
        if re.search(r"(?:pp?|vol|No|Fig)\. ?$|page $", before):
            return m.group(0)
        n, letter = re.match(r"(\d+) ?([A-H])", m.group(0)).groups()
        t = target(n, letter)
        return f'<a class="xref" href="{t}">{m.group(0)}</a>' if t else m.group(0)

    def listed(m):
        def one(k):
            n = k.group(0)
            t = target(n)
            return f'<a class="xref" href="{t}">{n}</a>' if t else n
        return m.group(1) + re.sub(r"(?<!\d)\d{3,4}(?!\d)(?! ?[A-H]\b)", one, m.group(2))

    # the Appendices first, each marked so the section numbers pass them over
    s = re.sub(APP + r"(?: and [A-H](?![\w’]))?", lambda m: re.sub(APP, app, m.group(0)) if " and " not in m.group(0)
               else _and_letters(m.group(0), app), s)
    s = re.sub(rf"({REF_WORD} )((?:{NUM}|<a [^>]*>[^<]*</a>)(?:(?:, | and | to | or |[-–])(?:{NUM}|<a [^>]*>[^<]*</a>))*)",
               listed, s)
    return s


def _and_letters(t, app):
    """223 A and B: both letters linked, the second to 223 B."""
    m = re.match(r"(\d+) ?([A-H]) and ([A-H])", t)
    first = re.sub(APP, app, f"{m.group(1)} {m.group(2)}")
    key = f"s{m.group(1)}{m.group(3)}"
    second = f'<a class="xref" href="{ANCHORS[key]}#{key}">{m.group(3)}</a>' if key in ANCHORS else m.group(3)
    return f"{first} and {second}"


def typeset(s, refs=None, here=None):
    """Escape, then italics (*...*), capitals, the book's references, page markers and note references ([^n])."""
    if s.count("*") % 2:
        sys.exit(f"unbalanced italics: {s[:120]!r}")
    s = html.escape(s, quote=False)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = small_caps(s)
    if here is not None:
        s = xrefs(s, here)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    s = re.sub(PB_OPEN + r"([^" + PB_CLOSE + r"]+)" + PB_CLOSE, lambda m: pb(m.group(1)), s)
    s = re.sub(r"\[\^(\d+)\]", (lambda m: refs(int(m.group(1)))) if refs else (lambda m: ""), s)
    return s


def raw_html(s, refs, here):
    """A table set by hand: its markup kept, its page markers and note references set."""
    s = re.sub(PB_OPEN + r"([^" + PB_CLOSE + r"]+)" + PB_CLOSE, lambda m: pb(m.group(1)), s)
    s = re.sub(r"\*([^*<>]+)\*", r"<i>\1</i>", s)
    while True:                                # italics the slant found inside italics set by hand
        t = re.sub(r"<i>([^<]*)<i>([^<]*)</i>([^<]*)</i>", r"<i>\1\2\3</i>", s)
        if t == s:
            break
        s = t
    return re.sub(r"\[\^(\d+)\]", lambda m: refs(int(m.group(1))), s)


def unmarked(s):
    return re.sub(r"\[\^\d+\]|" + PB_OPEN + "[^" + PB_CLOSE + "]*" + PB_CLOSE, "", s)


def plain(s):
    return unmarked(s).replace("*", "")


# ---------------------------------------------------------------------------------------------------------------
# The text: sections and their blocks
# ---------------------------------------------------------------------------------------------------------------

class Section:
    def __init__(self, kind, first, number=None, title="", file="", volume=None):
        self.kind, self.first, self.number, self.title, self.file, self.volume = kind, first, number, title, file, volume
        self.marks = ""
        self.blocks = []          # [kind, text] or [kind, [lines]]


ALL_NOTES = {}    # n: (text, page label)
USED = []
FRONT_FILES = {"Preface": "preface.xhtml", "Editorial Note": "editorial-note.xhtml", "Glossary": "glossary.xhtml",
               "Explanation of Plan of Arrangement and System of References": "plan.xhtml",
               "Syllabuses": "syllabus1.xhtml", "Syllabuses of Volume II": "syllabus2.xhtml"}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def load_pages():
    t = TEXT.read_text(encoding="utf-8")
    pages = {int(n): [x for x in b.split("\n") if x.strip()]
             for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S)}
    for p in [*VOL1, *VOL2]:
        if (8 <= p <= layout.LAST and p not in CONTENTS_PAGES) and p not in INDEX_PAGES:
            pages.setdefault(p, [])
    return pages


def sections_from_text(pages, words):
    secs = []
    sec = None
    pending = []
    volume = "I"

    def mark():
        nonlocal pending
        s = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in pending)
        pending = []
        return s

    def new(s):
        nonlocal sec
        sec = s
        sec.marks = mark()
        secs.append(sec)

    def add_lines(kind, line):
        if sec.blocks and sec.blocks[-1][0] == kind:
            sec.blocks[-1][1].append(mark() + line)
        else:
            sec.blocks.append([kind, [mark() + line]])

    for pdf in sorted(pages):
        if pdf in CONTENTS_PAGES:
            continue
        pending.append(page_label(pdf))
        for line in pages[pdf]:
            if line.startswith("#"):
                line = line.replace("*", "")       # a heading is set in its own type, not the slant's italics
            m = re.match(r"# (.+)", line)
            if m:
                title = m.group(1)
                if title in ("Volume I", "Volume II"):
                    volume = title.split()[1]
                    continue
                if title == "Syllabuses of Volume II":
                    volume = "II"
                    new(Section("volume", pdf, "II", "Volume II", "volume2.xhtml", "II"))
                new(Section("front", pdf, None, title, FRONT_FILES[title], volume))
                continue
            m = re.match(r"## Chapter ([IVX]+): (.+)", line)
            if m:
                n = ROMAN.index(m.group(1)) + 1
                new(Section("chapter", pdf, m.group(1), m.group(2), f"ch{n:02d}.xhtml", volume))
                continue
            m = re.match(r"## Appendices to Chapter ([IVX]+)", line)
            if m:
                n = ROMAN.index(m.group(1)) + 1
                new(Section("appendices", pdf, m.group(1), f"Appendices to Chapter {m.group(1)}",
                            f"app{n:02d}.xhtml", volume))
                continue
            m = re.match(r"## Appendix ([A-C]): (.+)", line)
            if m:
                new(Section("appendix", pdf, m.group(1), m.group(2), f"appendix-{m.group(1).lower()}.xhtml", volume))
                continue
            m = re.match(r"### (.+)", line)
            if m:
                sec.blocks.append(["section", mark() + m.group(1)])
                continue
            m = re.match(r"\{figure (\d+)\}\s?(.*)", line)
            if m:
                sec.blocks.append(["figure", mark(), int(m.group(1)), m.group(2)])
                continue
            m = re.match(r"\[\^(\d+)\]: (.+)", line)
            if m:
                n = int(m.group(1))
                if n in ALL_NOTES:
                    sys.exit(f"note {n} twice")
                ALL_NOTES[n] = (m.group(2), page_label(pdf))
                continue
            if line == "{break}":
                sec.blocks.append(["break", mark()])
                continue
            m = re.match(r"\{(signature|epigraph)\} (.+)", line)
            if m:
                add_lines(m.group(1), m.group(2))
                continue
            m = re.match(r"\{center\} (.+)", line)
            if m:
                sec.blocks.append(["centre", mark() + m.group(1)])
                continue
            m = re.match(r"\{html\} (.+)", line)
            if m:
                sec.blocks.append(["html", mark() + m.group(1)])
                continue
            small = line.startswith("> ")
            if small:
                line = line[2:]
            if line.startswith("| ") or line == "|":
                add_lines("small-poem" if small else "poem", line[2:])
                continue
            if line.startswith("+ "):
                prev = next((b for b in reversed(sec.blocks) if b[0] in ("p", "small")), None)
                if prev is None or sec.blocks[-1] is not prev:
                    # a page's first line carries on what the page before ended with: a centred line, a verse
                    sec.blocks.append(["small" if small else "p", mark() + line[2:]])
                    continue
                rest = line[2:]
                joined = layout.join_lines(prev[1], rest, words)
                cut = len(joined) - len(rest)
                if joined.endswith(rest) and prev[1].endswith("-") and cut == len(prev[1]) - 1:
                    cut += re.match(r"[^\s]*", rest).end()
                prev[1] = joined[:cut] + mark() + joined[cut:]
                continue
            if re.match(r"[{#]", line) or re.match(r"\[\^\d", line):
                sys.exit(f"page {pdf}: markup not understood: {line[:60]!r}")
            prev = sec.blocks[-1] if sec.blocks else None
            if (prev and prev[0] in ("p", "small") and prev[0] != ("small" if small else "p")
                    and not re.search(r"[.?!:;”’)\]—*]$", prev[1].rstrip())
                    and not SECTION_NO.match(line) and not APPENDIX_NO.match(line)):
                # a sentence runs on where the reading took a line for the other size of type
                prev[1] = layout.join_lines(prev[1], mark() + line, words)
                continue
            sec.blocks.append(["small" if small else "p", mark() + line])
    if pending:
        sys.exit(f"page markers with nowhere to go: {pending}")
    return secs


SECTION_NO = re.compile(r"^((?:\x03[^\x04]*\x04)*)(\d{3,4})\. ")
APPENDIX_NO = re.compile(r"^((?:\x03[^\x04]*\x04)*)(\d{3,4}) ?([A-H])\. ")


def section_of(s, n):
    """Whether n can be a section's number where it stands: a chapter's own (its hundreds), or any in a Syllabus.
    A question numbered in an Appendix's record (129. What is the English…?) is not."""
    if s.file.startswith("syllabus"):
        return 100 <= n < 1100
    return s.kind == "chapter" and n // 100 == ROMAN.index(s.number) + 1


def find_anchors(secs):
    """Each section's and Appendix's number where its text begins, and each Syllabus entry."""
    for s in secs:
        for b in s.blocks:
            if b[0] not in ("p", "small"):
                continue
            m = APPENDIX_NO.match(b[1])
            if m and s.kind in ("appendices", "appendix", "chapter"):
                ANCHORS.setdefault(f"s{m.group(2)}{m.group(3)}", s.file)
                continue
            m = SECTION_NO.match(b[1])
            if m and section_of(s, int(m.group(2))):
                key = ("syl" if s.file.startswith("syllabus") else "s") + m.group(2)
                ANCHORS.setdefault(key, s.file)


# ---------------------------------------------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------------------------------------------

def page_doc(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


def header(h, kicker=None, marks=""):
    out = '<div class="chapter-header">'
    if kicker:
        out += f'<p class="chapter-kicker">{marks}{kicker}</p>'
    out += f'<h1 class="chapter-title">{"" if kicker else marks}{h}</h1>'
    return out + '<p class="chapter-fleuron" aria-hidden="true">❦</p></div>'


class Notes:
    """A section's notes, numbered through it (the book numbers them afresh on each page), each with its page."""

    def __init__(self, here):
        self.notes, self.used, self.here = ALL_NOTES, [], here

    def ref(self, n):
        if n not in self.notes:
            sys.exit(f"reference {n} but no such note")
        if n in self.used:
            sys.exit(f"note {n} referred to twice")
        self.used.append(n)
        k = len(self.used)
        return (f'<a class="fn-ref" id="fnref-{k}" href="#fn-{k}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{k}</sup></a>')

    def body(self, t):
        """A note's text; a new paragraph or a line of verse after each line separator."""
        out = []
        for k, p in enumerate(t.split(NOTE_LINE)):
            if p.startswith("| ") and len(p) < 72:
                out.append(f'<span class="note-line">{typeset(p[2:], self.ref, self.here)}</span>')
            elif k:
                out.append(f'<span class="note-prose">{typeset(p.removeprefix("| "), self.ref, self.here)}</span>')
            else:
                out.append(typeset(p, self.ref, self.here))
        return "".join(out)

    def html(self):
        if not self.used:
            return ""
        rows = []
        for k, n in enumerate(self.used, 1):
            t, label = self.notes[n]
            back = f'<a class="fn-back" href="#fnref-{k}" title="Back to the text">{k}</a> '
            rows.append(f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{k}"><p>'
                        f'{back}{self.body(t)} <span class="fn-page">(p. {label})</span></p></aside>')
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                '<h2 class="footnotes-heading">Notes</h2>' + "\n".join(rows) + "</section>")


def numbered(text, sec, refs):
    """A paragraph that opens a section or an Appendix: its number bold, and an anchor. A Syllabus entry's number
    links to its section, a section's to its Syllabus entry."""
    m = APPENDIX_NO.match(text)
    if m and sec.kind in ("appendices", "appendix", "chapter") and ANCHORS.get(f"s{m.group(2)}{m.group(3)}") == sec.file:
        key = f"s{m.group(2)}{m.group(3)}"
        sec_t = ANCHORS.get(f"s{m.group(2)}")
        num = f"{m.group(2)} {m.group(3)}."
        num = f'<a class="secno-link" href="{sec_t}#s{m.group(2)}">{num}</a>' if sec_t else num
        return key, typeset(m.group(1), refs) + f'<b class="secno">{num}</b> ' + \
            typeset(text[m.end():], refs, sec.file)
    m = SECTION_NO.match(text)
    if m and section_of(sec, int(m.group(2))):
        n = m.group(2)
        if sec.file.startswith("syllabus"):
            key, other = f"syl{n}", f"s{n}"
        else:
            key, other = f"s{n}", f"syl{n}"
        if ANCHORS.get(key) == sec.file:
            t = ANCHORS.get(other)
            num = f'<a class="secno-link" href="{t}#{other}">{n}.</a>' if t else f"{n}."
            return key, typeset(m.group(1), refs) + f'<b class="secno">{num}</b> ' + \
                typeset(text[m.end():], refs, sec.file)
    return None, None


GLOSS_HEAD = re.compile(r"^((?:\x03[^\x04]*\x04)*)(∗?\*[^*]+\*)(\.—|,| \(| and )")


def body_html(sec, notes):
    out = []
    opening = True
    for b in sec.blocks:
        kind = b[0]
        if kind == "section":
            out.append(f'<h2 class="section-heading">{typeset(b[1], notes.ref)}</h2>')
        elif kind in ("p", "small"):
            key, done = numbered(b[1], sec, notes.ref)
            cls = "small-print" if kind == "small" else ("first" if opening else "")
            if key:
                out.append(f'<p id="{key}" class="{(cls + " numbered").strip()}">{done}</p>')
                continue
            body = typeset(b[1], notes.ref, sec.file)
            if sec.file == "glossary.xhtml" and GLOSS_HEAD.match(b[1]):
                cls = (cls + " glossary-entry").strip()
            if re.fullmatch(r"(?:\x03[^\x04]*\x04)*(?:∗ ){5}∗(?:\[\^\d+\])?", b[1]):
                cls = (cls + " stars").strip()
            out.append(f'<p class="{cls}">{body}</p>' if cls else f"<p>{body}</p>")
        elif kind == "centre":
            out.append(f'<p class="centre">{typeset(b[1], notes.ref, sec.file)}</p>')
        elif kind == "figure":
            n, cap = b[2], b[3]
            klass = "figure book-table-figure" if n in (30, 31) else "figure line-drawing"
            capt = f'<p class="figure-caption">{typeset(cap, notes.ref)}</p>' if cap else ""
            out.append(f'<div class="{klass}" id="figure-{n}">{typeset(b[1])}<p class="figure-img"><img '
                       f'src="images/figure-{n}.jpg" style="width: {FIGURE_WIDTH[n]}%" '
                       f'alt="{html.escape(FIGURE_ALT[n])}"/></p>{capt}</div>')
        elif kind == "html":
            out.append(f'<div class="table-wrap">{raw_html(b[1], notes.ref, sec.file)}</div>')
        elif kind in ("poem", "small-poem"):
            lines = []
            for l in b[1]:
                if l == "" or l.endswith(PB_CLOSE) and not l.rstrip(PB_CLOSE).split(PB_CLOSE)[-1:]:
                    continue
                lines.append(f'<p class="line">{typeset(l, notes.ref, sec.file)}</p>')
            extra = " small-print" if kind == "small-poem" else ""
            out.append(f'<div class="poem{extra}">' + "".join(lines) + "</div>")
        elif kind == "epigraph":
            ls = []
            for l in b[1]:
                cls = "epigraph-attr" if re.match(r"(?:\x03[^\x04]*\x04)*—", l) else ""
                ls.append(f'<p class="{cls}">{typeset(l, notes.ref)}</p>' if cls else f"<p>{typeset(l, notes.ref)}</p>")
            out.append('<div class="epigraph">' + "".join(ls) + "</div>")
        elif kind == "break":
            out.append(f'<p class="scene-break">{typeset(b[1])}*   *   *</p>')
        elif kind == "signature":
            out.append('<div class="signature">' + "".join(f"<p>{typeset(l, notes.ref)}</p>" for l in b[1]) + "</div>")
        opening = kind in ("section", "break", "figure", "html", "epigraph")
    return out


def doc_title(sec):
    if sec.kind == "chapter":
        return f"Chapter {sec.number}: {plain(sec.title)}"
    if sec.kind == "appendix":
        return f"Appendix {sec.number}: {plain(sec.title)}"
    return sec.title


def section_doc(sec, secs):
    notes = Notes(sec.file)
    kicker = {"chapter": f"Volume {sec.volume} · Chapter {sec.number}",
              "appendix": f"Volume {sec.volume} · Appendix {sec.number}"}.get(sec.kind)
    if sec.kind == "volume":
        body = [f'<p class="centre">{typeset(sec.marks)}In Two Volumes</p>',
                '<ul class="toc-list">' + "".join(
                    f'<li><a href="{s.file}">{toc_name(s)}</a></li>' for s in secs
                    if s.volume == "II" and s.kind != "volume") + "</ul>"]
        return page_doc("Volume II", header("Volume II") + "\n".join(body))
    head = header(typeset(sec.title, notes.ref), kicker, typeset(sec.marks))
    body = body_html(sec, notes)
    foot = notes.html()
    USED.extend(notes.used)
    return page_doc(doc_title(sec), head + "\n".join(body) + foot)


def toc_name(s):
    if s.kind == "chapter":
        return f"{s.number}. {typeset(unmarked(s.title))}"
    if s.kind == "appendix":
        return f"Appendix {s.number}. {typeset(unmarked(s.title))}"
    return html.escape(s.title)


def index_doc(page_file):
    """The index as printed, each page number linked to its page in the volume the entry names."""
    linked = 0
    rows, letters, letter = [], [], None
    src = re.sub(r"<!--(?! Page \d+ -->).*?-->", "", INDEX_MD.read_text(encoding="utf-8"), flags=re.S)
    entries = []          # [page markers before it, sub-entry?, text]
    marks = "".join(PB_OPEN + page_label(p) + PB_CLOSE for p in range(INDEX_PAGES[0], 1652))
    for line in src.splitlines():
        m = re.match(r"<!-- Page (\d+) -->", line)
        if m:
            marks += PB_OPEN + page_label(int(m.group(1))) + PB_CLOSE
            continue
        if not line.strip():
            continue
        if line.startswith("+ "):
            entries[-1][2] += " " + marks + line[2:]
        elif line.startswith("-- "):
            entries.append([marks, 2, line[3:]])
        elif line.startswith("- "):
            entries.append([marks, 1, line[2:]])
        else:
            entries.append([marks, 0, line])
        marks = ""
    head_vol = None
    def initial(line):
        return re.sub(r"^[‘“’”\s*]+", "", line)[:1].upper().replace("Æ", "A")

    for k, (marks, sub, line) in enumerate(entries):
        c = initial(line)
        ahead = [initial(l) for m_, sb, l in entries[k:k + 12] if not sb and not l.startswith("—")][:5]
        if not sub and not line.startswith("—") and c != letter and "A" <= c <= "Z" and \
                (letter is None or c > letter) and (ahead.count(c) >= 3 or c == chr(ord(letter) + 1)):     # a letter begins: not one stray entry
            letter = c
            letters.append(c)
            rows.append(f'<h2 class="idx-letter" id="idx-{c}">{c}</h2>')
        vol = None
        body = re.sub(r"(?<=\d)-(?=\d)", "–", typeset(line.replace("*", "")))
        body = re.sub(r"\b(see(?: also| under)?|note|notes|and note|seq\.)(?=[\s,;.)]|$)", r"<i>\1</i>", body)

        def link(m):
            nonlocal vol, linked
            if m.group("vol"):
                vol = m.group("vol")
                return m.group(0)
            n = m.group("n")
            if re.search(r"notes?</i> [\d,–\s]*$", m.string[:m.start()]):
                return n                                 # a footnote's number, not a page
            label = f"{vol}.{n}"
            if vol is None or label not in page_file:
                return m.group(0)
            linked += 1
            return f'<a class="idx-link" href="{page_file[label]}#p{label}">{n}</a>'

        body = re.sub(r"(?P<vol>(?<![\w.])ii?(?=\. \d))|(?<![\w.;&#–])(?P<n>\d{1,3})(?![\w.]\d)(?!\w)", link, body)
        cls = ("idx-entry", "idx-sub", "idx-sub idx-subsub")[sub]
        rows.append(f'<p class="{cls}">{typeset(marks)}{body}</p>')
    out = [header("Index"),
           '<p class="readers-note first">The book’s index, by Miss E. M. Samson, which gives each page with its volume '
           '(i. or ii.). Tap a page number to go to that page.</p>',
           '<p class="az-bar">' + " ".join(f'<a href="#idx-{c}">{c}</a>' for c in letters) + "</p>", *rows]
    return page_doc("Index", "\n".join(out)), linked


def title_page():
    marks = "".join(pb(page_label(p)) for p in range(2, 8))
    return page_doc(TITLE, f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">{marks}1903 · Anamnesis Edition</p>
  <h1 class="book-title">Human Personality</h1>
  <p class="book-subtitle">and Its Survival of Bodily Death</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">Frederic W. H. Myers</p>
  <div class="epigraph title-epigraph">
  <p><i>Cessas in vota precesque,</i></p>
  <p><i>Tros, ait, Aenea, cessas? Neque enim ante dehiscent</i></p>
  <p><i>Attonitæ magna ora domus.</i>—<span class="sc">Virgil</span>.</p>
  <p class="title-gap"><i>“Nay!” quoth the Sibyl, “Trojan! wilt thou spare</i></p>
  <p><i>The impassioned effort and the conquering prayer?</i></p>
  <p><i>Nay! not save thus those doors shall open roll,—</i></p>
  <p><i>That Power within them burst upon the soul.”</i></p>
  </div>
  <p class="colophon-small">In Two Volumes</p>
  <p class="colophon-small">Longmans, Green, and Co. · 39 Paternoster Row, London · New York and Bombay · 1903</p>
  <p class="dedication">Dedicated to Henry Sidgwick and Edmund Gurney</p>
  <p class="colophon-small">Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


# the printed Contents of each volume: (title in the Contents, page)
CONTENTS_I = [("Preface", "vii"), ("Editorial Note", "x"), ("Glossary", "xiii"),
              ("Explanation of Plan of Arrangement and System of References", "xxiii"), ("Syllabuses", "xxiv")]
CONTENTS_II = [("Syllabuses of Volume II", "vii")]


def contents_page(secs, has_index, page_file):
    rows = []
    for vol in ("I", "II"):
        marks = pb(page_label(CONTENTS_PAGES[0 if vol == "I" else 1]))
        rows.append(f'<p class="toc-volume">{marks}Volume {vol}</p><ul class="toc-list">')
        for s in secs:
            if s.volume != vol or s.kind == "volume":
                continue
            pg = f' <span class="toc-pg">p. {page_label(s.first)}</span>' if s.first else ""
            rows.append(f'<li><a href="{s.file}">{toc_name(s)}</a>{pg}</li>')
        if vol == "II" and has_index:
            rows.append('<li><a href="index.xhtml">Index</a> <span class="toc-pg">p. ii.631</span></li>')
        rows.append("</ul>")
    rows.append('<h2 class="toc-group">Anamnesis Edition</h2><ul class="toc-list">'
                '<li><a href="about.xhtml">About This Edition</a></li></ul>')
    return page_doc("Contents", header("Contents") + "\n".join(rows))


def nav_doc(secs, page_targets, has_index):
    toc = ['<li><a href="title.xhtml">Title Page</a></li>', '<li><a href="contents.xhtml">Contents</a></li>']
    for vol in ("I", "II"):
        items = "".join(f'<li><a href="{s.file}">{html.escape(plain(re.sub(r"<[^>]+>", "", toc_name(s))))}</a></li>'
                        for s in secs if s.volume == vol and s.kind != "volume")
        if vol == "II" and has_index:
            items += '<li><a href="index.xhtml">Index</a></li>'
        first = "preface.xhtml" if vol == "I" else "volume2.xhtml"
        toc.append(f'<li><a href="{first}">Volume {vol}</a><ol>{items}</ol></li>')
    toc.append('<li><a href="about.xhtml">About This Edition</a></li>')
    plist = "\n".join(f'<li><a href="{f}#p{l}">{l}</a></li>' for l, f in page_targets)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><meta charset="UTF-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>Contents</h1><ol>
{chr(10).join(toc)}
</ol></nav>
<nav epub:type="page-list" id="page-list" hidden="hidden"><h1>Pages</h1><ol>
{plist}
</ol></nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden"><h1>Landmarks</h1><ol>
<li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>
<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>
<li><a epub:type="bodymatter" href="ch01.xhtml">Chapter I</a></li>
{'<li><a epub:type="index" href="index.xhtml">Index</a></li>' if has_index else ""}
</ol></nav>
</body>
</html>
"""


def edition_credit():
    return (f'<h2 class="section-heading">This Edition</h2>'
            f'<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>'
            f'<p>The latest version, the scans it was made from and the scripts that build it are at '
            f'<a href="{REPO}">{REPO.removeprefix("https://")}</a>, where you can also report a mistake.</p>')


def about_page():
    body = ABOUT.read_text(encoding="utf-8") if ABOUT.exists() else ""
    return page_doc("About This Edition", header("About This Edition") + body + edition_credit())


def opf(files, images):
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
             '<item id="css" href="style.css" media-type="text/css"/>']
    for f in files:
        items.append(f'<item id="x-{Path(f).stem}" href="{f}" media-type="application/xhtml+xml"/>')
    for img in images:
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        items.append(f'<item id="img-{Path(img).stem}" href="images/{img}" media-type="image/jpeg"{props}/>')
    spine = "\n".join(f'<itemref idref="x-{Path(f).stem}"/>' for f in files)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>{TITLE}</dc:title>
<dc:creator id="author">Frederic W. H. Myers</dc:creator>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>1903</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>Frederic Myers's founding synthesis of psychical research, published two years after his death: the subliminal self traced through disintegrations of personality, genius, sleep, hypnotism, sensory and motor automatism, phantasms of the dead, trance and possession, toward the question of survival. The full first edition (Longmans, Green, and Co., 1903) in both volumes, with all the Appendices of cases that the 1907 abridgment dropped. Rebuilt from scans, keeping the page numbers of both volumes, the drawings and tables, and the index, with the footnotes linked and the book's numbered sections and Appendices cross-linked.</dc:description>
<dc:source>{SCANS[0]}</dc:source>
<dc:source>{SCANS[1]}</dc:source>
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessMode">visual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityFeature">alternativeText</meta>
<meta property="schema:accessibilityFeature">table</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, linked notes and cross-references, the printed page numbers of both volumes, tables set as text, and a text description of each drawing.</meta>
<meta property="pageBreakSource">Human Personality and Its Survival of Bodily Death, Longmans, Green, and Co., London, 1903, 2 vols.</meta>
</metadata>
<manifest>
{chr(10).join(items)}
</manifest>
<spine>
{spine}
</spine>
</package>
"""


def check_structure(secs):
    bad = []
    chs = [s.number for s in secs if s.kind == "chapter"]
    if chs != ROMAN:
        bad.append(f"chapters {chs}")
    apps = [s.number for s in secs if s.kind == "appendices"]
    if apps != ["II", "IV", "V", "VI", "VII", "VIII", "IX"]:
        bad.append(f"appendices to chapters {apps}")
    if [s.number for s in secs if s.kind == "appendix"] != ["A", "B", "C"]:
        bad.append("not Appendices A, B and C")
    first = {s.number: page_label(s.first) for s in secs if s.kind == "chapter"}
    for n, p in {"I": "i.1", "II": "i.34", "III": "i.70", "IV": "i.121", "V": "i.153", "VI": "i.220",
                 "VII": "ii.1"}.items():
        if first.get(n) != p:
            bad.append(f"Chapter {n} begins {first.get(n)}, the Contents say {p}")
    if bad:
        sys.exit("the text is not the book's structure:\n  " + "\n  ".join(bad))


def with_dimensions(doc):
    def add(m):
        tag = m.group(0)
        src = re.search(r'src="images/([^"]+)"', tag)
        if " width=" in tag or not src:
            return tag
        name = src.group(1)
        with Image.open(COVER if name == "cover.jpg" else FIGURES / name) as im:
            w, h = im.size
        return tag.replace("<img ", f'<img width="{w}" height="{h}" ', 1)
    return re.sub(r"<img [^>]*>", add, doc)


def main():
    raw = page_text.load()
    words = layout.unbroken_words(raw)
    secs = sections_from_text(load_pages(), words)
    check_structure(secs)
    find_anchors(secs)
    has_index = INDEX_MD.exists()

    docs = {}
    if COVER.exists():
        with Image.open(COVER) as im:
            cw, ch = im.size
        docs["cover.xhtml"] = page_doc("Cover", f'<div class="cover"><img src="images/cover.jpg" alt="Cover" '
                                       f'width="{cw}" height="{ch}"/></div>')
    docs["title.xhtml"] = title_page()
    docs["contents.xhtml"] = ""
    for s in secs:
        docs[s.file] = section_doc(s, secs)
    nnotes = len(USED)
    if sorted(USED) != sorted(ALL_NOTES):
        sys.exit(f"notes without a reference: {sorted(set(ALL_NOTES) - set(USED))}")
    page_file = {}
    for f, x in docs.items():
        for l in re.findall(r'<span class="pb" id="p([^"]+)"', x):
            page_file[l] = f
    for p in CONTENTS_PAGES:
        page_file[page_label(p)] = "contents.xhtml"
    if has_index:
        idx_marks = {page_label(p): "index.xhtml" for p in INDEX_PAGES}
        docs["index.xhtml"], nlinks = index_doc({**page_file, **idx_marks})
    else:
        nlinks = 0
    docs["contents.xhtml"] = contents_page(secs, has_index, page_file)
    docs["about.xhtml"] = about_page()

    page_targets = []
    for f, x in docs.items():
        page_targets += [(l, f) for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    page_targets.sort(key=lambda t: page_order(t[0]))
    labels = [l for l, _ in page_targets]
    if len(set(labels)) != len(labels):
        sys.exit(f"page markers in the book twice: {sorted({l for l in labels if labels.count(l) > 1})}")
    expected = [page_label(p) for p in [*VOL1, *VOL2] if has_index or p not in INDEX_PAGES]
    lost = [l for l in expected if l not in set(labels)]
    if lost:
        sys.exit(f"pages with no marker: {lost}")
    extra = [l for l in labels if l not in set(expected)]
    if extra:
        sys.exit(f"page markers for no page: {extra}")
    xlinks = sum(x.count('class="xref"') for x in docs.values())

    files = list(docs)
    images = (["cover.jpg"] if COVER.exists() else []) + [f"figure-{n}.jpg" for n in sorted(FIGURE_ALT)]
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    docs = {f: with_dimensions(d) for f, d in docs.items()}
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/package.opf", opf(files, images), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav_doc(secs, page_targets, has_index), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.read_text(encoding="utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for f, d in docs.items():
            z.writestr(f"OEBPS/{f}", d, compress_type=zipfile.ZIP_DEFLATED)
        for img in images:
            src = COVER if img == "cover.jpg" else FIGURES / img
            if not src.exists():
                sys.exit(f"no {src.relative_to(ROOT)}")
            z.write(src, f"OEBPS/images/{img}", compress_type=zipfile.ZIP_STORED)
    tmp.replace(OUT)
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB): {len(secs)} sections, "
          f"{nnotes} notes, {len(page_targets)} page markers, {len(ANCHORS)} anchors, {xlinks} cross-references, "
          f"{nlinks} index links")


if __name__ == "__main__":
    main()
