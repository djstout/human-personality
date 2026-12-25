<p align="center">
  <img src="artwork/cover.jpg" alt="Cover of the Anamnesis Edition: Human Personality and Its Survival of Bodily Death, by Frederic W. H. Myers, 1903" width="260">
</p>

<h1 align="center">Human Personality and Its Survival of Bodily Death</h1>

<p align="center">
  <em>By Frederic W. H. Myers · Longmans, Green, and Co., London, 1903, in two volumes</em><br>
  An Anamnesis Edition for phones, e-readers and print
</p>

<p align="center">
  <a href="https://github.com/djstout/human-personality/releases/latest/download/Human.Personality.and.Its.Survival.of.Bodily.Death.epub"><b>Anamnesis Edition EPUB</b></a> ·
  <a href="https://github.com/djstout/human-personality/releases/latest/download/Human.Personality.and.Its.Survival.of.Bodily.Death.pdf"><b>Anamnesis Edition PDF</b></a> ·
  <a href="https://github.com/djstout/human-personality/releases/latest/download/Human.Personality.and.Its.Survival.of.Bodily.Death.mobi"><b>Kindle MOBI</b></a><br>
  Original book (PDF): <a href="https://archive.org/download/humanpersonality01myeruoft/humanpersonality01myeruoft.pdf">Volume I</a> ·
  <a href="https://archive.org/download/humanpersonality02myeruoft/humanpersonality02myeruoft.pdf">Volume II</a> ·
  <a href="https://github.com/djstout/human-personality/releases">All releases</a>
</p>

---

*Human Personality and Its Survival of Bodily Death* is the founding work of psychical research. Frederic Myers, a
founder of the Society for Psychical Research, gathers twenty years of its evidence into one argument: that the
conscious self is only a part of a larger "subliminal self", which shows itself in genius, sleep and dreams,
hypnotism, automatic writing, telepathy and apparitions, and which may survive the death of the body. Myers died in
1901, and the book was seen through the press by Richard Hodgson and Alice Johnson. This Anamnesis Edition rebuilds the
complete first edition, both volumes with all their Appendices, from a scan, so you can read it comfortably on a phone
or e-reader, or print it.

## Downloads

### The Anamnesis Edition

| File | Description |
|---|---|
| [**EPUB**](https://github.com/djstout/human-personality/releases/latest/download/Human.Personality.and.Its.Survival.of.Bodily.Death.epub) | For a phone, tablet or e-reader: Apple Books, KOReader, Kobo, Moon+ Reader, ReadEra, Thorium and others. This is the edition at its best: the Contents, the section references, the notes and the index are links. |
| [**PDF**](https://github.com/djstout/human-personality/releases/latest/download/Human.Personality.and.Its.Survival.of.Bodily.Death.pdf) | For a computer, or for printing: 1,999 pages at 6 × 9 inches, with every link working. |
| [**MOBI**](https://github.com/djstout/human-personality/releases/latest/download/Human.Personality.and.Its.Survival.of.Bodily.Death.mobi) | For a Kindle: its web browser downloads this file straight to the Kindle (a Kindle's browser will not download an EPUB). It reads like the EPUB, with the same links and notes. |

### The original book

| File | Description |
|---|---|
| [**Volume I**](https://archive.org/download/humanpersonality01myeruoft/humanpersonality01myeruoft.pdf) · [**Volume II**](https://archive.org/download/humanpersonality02myeruoft/humanpersonality02myeruoft.pdf) | The book as scanned, page by page. Use it to check anything in this edition. |

They come from the Internet Archive's copies of the
[first](https://archive.org/details/humanpersonality01myeruoft) and
[second](https://archive.org/details/humanpersonality02myeruoft) volumes, from the University of Toronto.

## Why this edition

The book is in the public domain, but the only free e-book of it, on Project Gutenberg, is the one-volume abridgment
of 1907, which leaves out most of the evidence: the Appendices, which fill more than half of each volume. The full work
is not on Standard Ebooks, Wikisource or Faded Page. There are only scans and their raw OCR.

## What the edition adds

- **Both volumes as one book, with the 1903 page numbers.** Each original page is marked with its volume and page
  (i.185, ii.143), as the index cites them, so "go to page" in your reader uses the printed numbers.
- **The section references, linked.** Myers numbers his argument in sections (100 to 1013) and refers to them
  throughout: "see 223 A", "§ 512". Every one of the book's 849 such references is a link, and every entry of the
  Syllabuses links to its section and back.
- **The Appendices**, set as printed in a smaller type after each chapter, with their tables as tables.
- **The notes**, each linked to its mark and back.
- **The index, linked.** Every one of its 4,622 page references is a link to that page.
- **The italics.** None of the readings keeps them. They were recovered by measuring the slant of every word on the
  scan.
- **The figures**: the drawings, diagrams and automatic writings of the book, from the scan.
- **A layout that adapts.** Your reader's font, size and day, sepia and dark modes are respected.

## How accurate is it?

No paid OCR was used. The text was read from the scan by free readings: the Internet Archive's OCR of this copy and
of two other scanned copies of the same edition (from the Countway Library and the Royal College of Physicians of
Edinburgh), and Apple Vision's reading of all three. Where they differ, the reading most of them share was taken, and
every place where that did not settle it was checked on the scan.

- The corrections live in [`scripts/proofreading.py`](scripts/proofreading.py), each checked against the scan; the
  index's are in [`scripts/index_build.py`](scripts/index_build.py). The book's own misprints are listed in
  [`proofreading/book-errors.md`](proofreading/book-errors.md) with the words as printed.
- Paragraphs, headings, Appendices, verse and notes were laid out from the position and size of every printed line.
- The index was read a line at a time and checked on the scan wherever the readings differed; every page reference
  in it was checked against the words of its page by [`scripts/index_check.py`](scripts/index_check.py), and the
  doubtful ones on the scan.

A misreading that all the readings share can still slip through. Before you quote the book, check the scan: every
page is marked.

### Found a mistake?

[Open an issue](https://github.com/djstout/human-personality/issues) with the page number, what the edition says, and
what the scan says. Corrections confirmed against the scan go into the next release.

## Building it yourself

Everything is built from the readings of the scan in `proofreading/readings/` and `original/`, which are never
edited. All corrections live in the scripts and the lists in `proofreading/`, so every change to the text can be
traced.

You'll need Python 3 and Pillow. The PDF needs [WeasyPrint](https://weasyprint.org), and checking needs
[EPUBCheck](https://www.w3.org/publishing/epubcheck/). Remaking the readings of the scan needs macOS (for Apple
Vision), OpenJPEG, and the page images and OCR of the three copies from the Internet Archive (see `scripts/read_scan.py`,
`scripts/read_witnesses.py` and `docs/plan.md`). Their readings and the settled text are already in `proofreading/`, so
the steps from `layout.py` on need none of them.

```sh
python3 scripts/reconcile.py     # the readings compared and settled
python3 scripts/layout.py        # the text laid out from the settled readings and the line geometry
python3 scripts/notes.py         # the footnotes, tied to their marks
python3 scripts/read_slant.py    # the slant of every word on the scan (needs the page images)
python3 scripts/find_italics.py  # the italics, from that slant
python3 scripts/index_lines.py   # the index, read a line at a time (needs the page images)
python3 scripts/index_build.py   # the index, an entry to a line, with its corrections
python3 scripts/index_check.py   # each index reference checked against its page
python3 scripts/build_epub.py    # the EPUB
python3 scripts/check_epub.py    # XML errors, broken links and leftovers
python3 scripts/build_pdf.py     # the PDF (brew install weasyprint)
epubcheck "build/Human Personality and Its Survival of Bodily Death.epub"   # the official validator
```

### What's where

```
original/        the scans, their OCR (the Internet Archive's hOCR) and page numbers
artwork/         the cover and the book's figures
scripts/
  read_scan.py         the Apple Vision reading of every page
  read_witnesses.py    Apple Vision's reading of the two other copies
  reconcile.py         the readings compared and settled, word by word (settled.py: the places decided by eye)
  proofreading.py      every correction, checked against the scan
  text.py              the settled text with those corrections, which the other scripts read
  layout.py            paragraphs, headings, Appendices and notes, from the position of each line
  notes.py             the footnotes
  read_slant.py        measures how much every word on the scan leans
  find_italics.py      turns that into the italics
  figures.py           the figures, cropped from the scan
  index_lines.py       the index's lines, read one at a time
  index_build.py       the index, an entry to a line, with the corrections read on the scan
  index_check.py       checks each index reference against the words of its page
  build_epub.py        turns all that into the EPUB
  build_pdf.py         typesets the EPUB as a PDF
  check_epub.py        checks a build and counts known problems
  make_release.py      builds, checks and publishes a GitHub release
  tools/               the Apple Vision helpers the scripts compile
proofreading/    the readings, the settled text, the italics, the index, the book's own mistakes, and the note on
                 the text
docs/            the plan
build/           the EPUB (the PDF is attached to releases instead)
```

## Copyright and sources

**This edition is in the public domain.** The book was published in 1903, so it is in the public domain in the United
States. Myers died in 1901, and his editors Richard Hodgson and Alice Johnson in 1905 and 1940, so it is in the public
domain too in the UK, the EU and other countries that count seventy years from the author's death.

The scans come from the [Internet Archive](https://archive.org/details/humanpersonality01myeruoft).
