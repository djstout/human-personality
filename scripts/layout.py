"""Lay out the settled text: headings, paragraphs, small type, verse and each page's notes.

Every line of proofreading/reconciled.md (with the corrections of scripts/proofreading.py, via scripts/text.py) has the
box and type size of the printed line it came from (proofreading/geometry.tsv, written by scripts/reconcile.py).

The book sets its body at a line pitch of about 62 pixels, its quotations, verse and notes in a smaller type at about
50–55. The readings' type size is noisy (a body line can read anywhere from 43 to 52), so the pitch decides, with the
size only to break ties. So, page by page:

  headings    from STRUCTURE (below): every heading, subtitle, epigraph and signature, each checked on the scan
  notes       the run of small type at the foot of the page, from the first of its lines that begins with a figure
  small       small type within the text: a quotation, or verse (a run whose lines are set in and mostly stop short)
  paragraphs  begin where a line is set in from the left edge (fitted per page: the scan is skewed), or after a line
              that ends a sentence well short of the right edge
  marks       the printer's gathering marks at the foot of a page (B, C2…) are dropped

Some passages the readings could not follow (the numbered verses of the Gita, the list of essays in Appendix XII) are
set by hand from the scan in proofreading/hand.md and stand in for those lines.

Lines are joined into paragraphs; a word broken at a line end is joined, keeping the hyphen only if the book never
prints the word unbroken. A paragraph that runs on from the page before starts with "+ ".

Output: proofreading/text.md (one block to a line, `<!-- Page N -->` between pages):

  # Foreword by the Author                    a piece of the front matter
  ## Chapter I: The Rational and …            a chapter (## Appendix I: … an appendix)
  {subtitle} Creature-Feeling                 the line set under a chapter's title
  {epigraph} text                             an epigraph, one line to a block
  ### 1. The Element of Awefulness            a section heading within a chapter
  text…                                       a paragraph ("+ text…" continues the paragraph before)
  > text…                                     a quotation in small type ("> + " continues one)
  | line                                      a line of verse (consecutive lines are one stanza)
  {verse 7} text                              a numbered verse of the Gita, set with a hanging figure
  {break}                                     a section break (* * *)
  {signature} J. W. H.                        a signature or date line, set to the right
  [n] text…                                   a note at the foot of the page, n its mark as read
  [+] text…                                   the end of a note carried on from the page before
"""
import csv
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEOMETRY = ROOT / "proofreading" / "geometry.tsv"
HAND = ROOT / "proofreading" / "hand.md"
OUT = ROOT / "proofreading" / "text.md"



def measure(p):
    """The page's pitches: the book sets its body at a line pitch of about 76 pixels (the hOCR's, of a 500 ppi scan),
    its quotations, cases, notes and the passages of SMALL_TEXT in a smaller type at about 65; a note stands below a
    space of about 130. The readings' type size is no guide here (it reads one size for every line)."""
    if p in SMALL_TEXT:
        return {"small": 0, "tie": 0, "tie_size": 0, "note_gap": 95, "continued_gap": 110}
    return {"small": 70, "tie": 71, "tie_size": 0, "note_gap": 95, "continued_gap": 110}

VERSE_INDENT = 250     # pixels in from the fitted left edge: verse, or a line set like it (a signature)
SHORT = 180            # pixels short of the right edge: a paragraph's last line
INDENT = 45            # pixels in from the fitted left edge: a paragraph's first line (the indent is about 90)
FIRST, LAST = 8, 1648  # the Preface to the last page of Appendices to Chapter IX (Volume II's pages are PDF page + 1000)
SKIP = {12, 13, 1008, 1009}   # the Contents of each volume

# Passages set wholly in the smaller type which are text, not quotations: the Editorial Note, the Glossary and the
# Syllabuses. PDF page -> the first line of the page that is in it.
SMALL_TEXT = {11: 8, **{q: 0 for q in range(14, 24)}, **{q: 0 for q in range(25, 48)}, **{q: 0 for q in range(1010, 1022)}}


def chapter(n, title):
    return f"## Chapter {n}: {title}"


def epigraph(*lines):
    return [f"{{epigraph}} {l}" for l in lines]


# The book's structure, each line checked on the scan: (PDF page, first line, how many lines, what they become).
# Headings are set in the text's own wording, in title case (the book sets them in capitals).
STRUCTURE = [
    (8, 0, 1, ["# Preface"]),
    (11, 7, 1, ["{signature} F. W. H. Myers."]),
    (11, 8, 1, ["# Editorial Note"]),
    (11, 29, 2, ["{signature} Richard Hodgson.", "{signature} Alice Johnson."]),
    (14, 0, 1, ["# Glossary"]),
    (24, 0, 2, ["# Explanation of Plan of Arrangement and System of References"]),
    (25, 0, 3, ["# Syllabuses", "### Chapter I: Introduction"]),
    (27, 18, 2, ["### Chapter II: Disintegrations of Personality"]),
    (30, 7, 2, ["### Chapter III: Genius"]),
    (32, 42, 2, ["### Chapter IV: Sleep"]),
    (35, 0, 3, ["### Chapter V: Hypnotism"]),
    (41, 3, 2, ["### Chapter VI: Sensory Automatism"]),
    (48, 0, 4, ["# Volume I", chapter("I", "Introduction"),
                *epigraph("Maior agit deus, atque opera in maiora remittit.", "—Virgil.")]),
    (81, 0, 4, [chapter("II", "Disintegrations of Personality"),
                *epigraph("θάνατός ἐστιν ὁκόσα ἐγερθέντες ὁρέομεν, ὁκόσα δὲ εὕδοντες, ὕπνος.", "—Heraclitus.")]),
    (117, 0, 6, [chapter("III", "Genius"),
                 *epigraph("Igneus est ollis vigor et cœlestis origo", "Seminibus, quantum non noxia corpora tardant",
                           "Terrenique hebetant artus moribundaque membra.", "—Virgil.")]),
    (168, 0, 8, [chapter("IV", "Sleep"),
                 *epigraph("ὀλβίᾳ δ’ ἅπαντες αἴσᾳ λυσίπονον μετανίσσονται τελευτάν.",
                           "καὶ σῶμα μὲν πάντων ἕπεται θανάτῳ περισθενεῖ,",
                           "ζωὸν δ’ ἔτι λείπεται αἰῶνος εἴδωλον· τὸ γάρ ἐστι μόνον",
                           "ἐκ θεῶν· εὕδει δὲ πρασσόντων μελέων, ἀτὰρ εὑδόντεσσιν ἐν πολλοῖς ὀνείροις",
                           "δείκνυσι τερπνῶν ἐφέρποισαν χαλεπῶν τε κρίσιν.", "—Pindar.")]),
    (200, 0, 5, [chapter("V", "Hypnotism"),
                 *epigraph("εἵλετο δὲ ῥάβδον τῇ τ’ ἀνδρῶν ὄμματα θέλγει,",
                           "ὧν ἐθέλει, τοὺς δ’ αὖτε καὶ ὑπνώοντας ἐγείρει.", "—Homer.")]),
    (267, 0, 3, [chapter("VI", "Sensory Automatism"), *epigraph("Βλέπομεν γὰρ ἄρτι δι’ ἐσόπτρου ἐν αἰνίγματι.")]),
    (345, 0, 3, ["## Appendices to Chapter II"]),
    (416, 0, 3, ["## Appendices to Chapter IV"]),
    (484, 0, 3, ["## Appendices to Chapter V"]),
    (612, 0, 3, ["## Appendices to Chapter VI"]),
    (1010, 0, 3, ["# Syllabuses of Volume II", "### Chapter VII: Phantasms of the Dead"]),
    (1015, 42, 2, ["### Chapter IX: Trance, Possession, and Ecstasy"]),
    (1020, 27, 2, ["### Chapter X: Epilogue"]),
    (1022, 0, 7, ["# Volume II", chapter("VII", "Phantasms of the Dead"),
                  *epigraph("οὐκέτι πρόσω", "ἀβάταν ἅλα κιόνων ὑπὲρ Ἡρακλέος περᾶν εὐμαρές.",
                            ". . . θυμέ, τίνα πρὸς ἀλλοδαπὰν", "ἄκραν ἐμὸν πλόον παραμείβεαι;", "—Pindar.")]),
    (1102, 0, 5, [chapter("VIII", "Motor Automatism"),
                  *epigraph("Μηκέτι μόνον συμπνεῖν τῷ περιέχοντι ἀέρι, ἀλλ’ ἤδη καὶ συμφρονεῖν",
                            "τῷ περιέχοντι πάντα νοερῷ.", "—Marcus Aurelius.")]),
    (1210, 0, 4, [chapter("IX", "Trance, Possession, and Ecstasy"), *epigraph("Vicit iter durum pietas.", "—Virgil.")]),
    (1299, 0, 5, [chapter("X", "Epilogue"),
                  *epigraph("Ἐδόκει τίς μοι γυνὴ προσελθοῦσα καλὴ καὶ εὐειδής, λευκὰ ἱμάτια ἔχουσα,",
                            "καλέσαι με καὶ εἰπεῖν, Ὦ Σώκρατες, Ἤματί κεν τριτάτῳ Φθίην ἐρίβωλον",
                            "ἵκοιο.—Πλάτωνος Κρίτων.")]),
    (1305, 8, 4, ["### Provisional Sketch of a Religious Synthesis",
                  *epigraph("ὄλβιος ὅστις ἰδὼν ἐκεῖνα", "ὑπὸ χθόνα· οἶδεν μὲν βίου κεῖνος",
                            "δὲ διόσδοτον ἀρχάν.", "—Pindar.")]),
    (1313, 0, 1, []),
    (1313, 11, 2, ["## Appendix A: The Function of a Society for Psychical Research"]),
    *[(q, 0, 1, []) for q in range(1314, 1336) if q not in (1322, 1332)],          # the running heads of Chapter X's
    (1322, 0, 3, []), (1332, 0, 3, []),                                              # appendices, which reconcile.py keeps
    (1328, 31, 2, ["## Appendix B: The Decline of Dogmatism"]),
    (1330, 25, 2, ["## Appendix C: Prayer and Supplication"]),
    (1336, 0, 3, ["## Appendices to Chapter VII"]),
    (1421, 0, 3, ["## Appendices to Chapter VIII"]),
    (1521, 0, 3, ["## Appendices to Chapter IX"]),
]
# the figures (scripts/figures.py), each where it stood, with its printed legend: a figure that interrupts a
# paragraph is set after it
FIGURE_PLACES = [
    (389, 0, 224, ["{figure 30} Table of Louis V.’s six states at Rochefort, 1885 (pp. 342–343, set across the page). The thick rules mark the states in which he was found at each date."]),
    (390, 0, 105, ["{figure 31} Table of Louis V.’s six states (continued). Columns as above: Date, Attacks, History, then the states I.–VI."]),
    (651, 0, 5, ["{figure 1} No. 1. Original Drawing (left) and Reproduction (right). Mr. Guthrie and Miss Edwards. No contact.", "{figure 2} No. 2. Original Drawing (left) and Reproduction (right). Mr. Guthrie and Miss Edwards. No contact."]),
    (652, 0, 8, ["{figure 3} No. 3. Original Drawing (left) and Reproduction (right). Mr. Guthrie and Miss Edwards. No contact.", "{figure 4} No. 4. Original Drawing (left) and Reproduction (right). Mr. Guthrie and Miss Edwards. No contact."]),
    (653, 0, 9, ["{figure 5} No. 5. Original Drawing (left) and Reproduction (right). Mr. Guthrie and Miss Edwards. No contact.", "{figure 6} No. 6. Original Drawing. Mr. Guthrie and Miss Edwards. No contact.",
                 "{figure 7} No. 6. Reproduction. Miss Edwards almost directly said, “Are you thinking of the bottom of the sea, with shells and fishes?” and then, “Is it a snail or a fish?”—then drew as above."]),
    (654, 0, 8, ["{figure 8} No. 8. Original Drawing (left) and Reproduction (right). Mr. Gurney and Miss Relph. No contact.",
                 "{figure 9} No. 9. Original Drawing. Mr. Birchall and Miss Relph. No contact.",
                 "{figure 10} No. 9. Reproduction. Miss Relph said she seemed to see a lot of rings, as if they were moving, and she could not get them steadily before her eyes."]),
    (655, 0, 5, ["{figure 11} No. 10. Original Drawing (left) and Reproduction (right). Mr. Birchall and Miss Relph. No contact.",
                 "{figure 12} No. 11. Original Drawing (left) and Reproduction (right). Mr. Birchall and Miss Edwards. No contact."]),
    (656, 0, 4, ["{figure 13} No. 12. Original Drawing. Mr. Steel and Miss Relph. No contact.",
                 "{figure 14} No. 12. Reproduction."]),
    (657, 0, 4, ["{figure 15} No. 15. Original Drawing. Mr. Hughes and Miss Edwards. No contact.",
                 "{figure 16} No. 15. Reproduction. Miss Edwards said, “It is like a mask at a pantomime,” and immediately drew as above."]),
    (658, 0, 3, ["{figure 17} No. 16. Original Drawing. Mr. Hughes and Miss Edwards. No contact.",
                 "{figure 18} No. 16. Reproduction."]),
    (659, 21, 0, ["{figure 19}"]),
    (659, 31, 2, ["{figure 20} Originals (left) and Reproduction (right)."]),
    (662, 6, 4, ["{figure 21} The originals are marked O., the reproductions R."]),
    (663, 0, 1, ["{figure 22}"]),
    (664, 0, 4, ["{figure 23}"]),
    (665, 0, 1, ["{figure 24}"]),
    (667, 2, 0, ["{figure 25}"]),
    (680, 17, 0, ["{figure 32}"]),
    (671, 0, 1, ["{figure 26} Plate I"]),
    (672, 0, 4, ["{figure 27} Plate II"]),
    (673, 0, 1, ["{figure 28} Plate III"]),
    (674, 0, 1, ["{figure 29} Plate IV"]),
]
STRUCTURE += FIGURE_PLACES
LINE_STARTS = {}
HAND_LINES = {1013: [(0, 0)], 127: [(15, 61)], 373: [(11, 38)], 424: [(21, 37)], 575: [(0, 113)], 584: [(20, 57)],
              595: [(5, 53)], 597: [(11, 77)], 598: [(5, 42)], 1442: [(9, 27)], 676: [(32, 48)], 677: [(0, 67)], 678: [(0, 35)]}   # the tables, set by hand
NOTES_AT = {  # the notes' first line, where the space above them is too narrow to find
            512: '1 Cf. Bérillon',
            203: '1 Long ago Solon',
            207: '1 See Nasse',
            244: '1 See Dr. Backman',
            573: '1 It will be seen from the synopsis',
            1083: '1 Certain appearances',
            1094: '1 This case is given',
            1109: '1 See, for instance',
            1158: '1 Her father, however',
            1186: '1 Information received',
            1254: '1 See 948 A.',
            1266: '1 The references in this passage',
            1310: '1 Enn. vi.',
            1368: '1 “Till soon,”',
            1444: '1 See Dr. Legué',
            1546: '1 See Proceedings S.P.R., vol. x. p. 29',
            1596: '1 Journal du Magnétisme',
            551: None, 1480: None, 112: '1 Revue de l’Hypnotisme'}
NOTE_RUN_ON = []
# a note's later paragraph whose first line the search takes for a note of its own: (page, as read)
NOTE_GOES_ON = [(442, "0 ‘My father")]
STANZA_BEFORE = []
VERSE_SET_IN = []
VERSE_AT = {}
BESIDE_FIGURE = {}
CARRY_ON = []
NEW_PARAGRAPH = [(659, "The percipient said"), (296, "638. The evidence")]
PROSE_LINES = []
# the printer's marks at the foot of a page: the gathering's letter (B, 2C), with VOL. I or VOL. II on its first leaf;
# a chapter's first page also has its page number there
GATHERING_MARK = re.compile(r"(?:VOL[.,]\s*I{1,2}\b.{0,12}|[A-Z]{1,2}\s?2?|2\s?[A-Z]|\d{1,3}(?:\s+[A-Z])?)")
MARK = r"(?:[*°®•†‡§¶]|\d{1,2})"
# note lines whose superior figure the readings took for a quotation mark or dropped: (page, as read) -> as printed
NOTE_MARKS = {}
MARGIN = ROOT / "proofreading" / "margin-notes.md"      # (the book has none)
NOTE_OPEN, NOTE_CLOSE = "⟦", "⟧"
MARGIN_AT = {}


def margin_notes():
    return {}


NOTE_START = re.compile(rf"^{MARK}(?!\s*[A-Z]{{3,}}[ ,‘’])(?:\s+(?=\S)|(?=[A-ZÀ-Ý“‘(”’]))")   # not an address ("46 GREEN STREET")


def page_sizes():
    """{PDF page: (width, height)} of the hOCR's pages."""
    import reconcile
    out = {}
    for vol, path in reconcile.HOCR.items():
        for n, page in enumerate(path.read_text(encoding="utf-8").split('<div class="ocr_page"')[1:]):
            w, h = re.search(r"bbox \d+ \d+ (\d+) (\d+)", page).groups()
            out[vol + n] = (int(w), int(h))
    return out


def unmerge(g, pages):
    """The hOCR now and then boxes two or three lines as one, which hides a paragraph's indent and its short last
    line: each such line takes the box of the line of Vision's reading most like it (Vision boxes every line), or
    failing one, its share of the merged box."""
    import difflib
    import reconcile
    sizes = None
    byp = {}
    for (p, i), x in g.items():
        byp.setdefault(p, {})[i] = x
    for p, d in byp.items():
        ks = sorted(d)
        runs, j = [], 0
        while j < len(ks):
            k = j
            while k + 1 < len(ks) and ks[k + 1] == ks[k] + 1 and d[ks[k + 1]][:4] == d[ks[j]][:4]:
                k += 1
            if k > j:
                runs.append(ks[j:k + 1])
            j = k + 1
        if not runs:
            continue
        sizes = sizes or page_sizes()
        W, H = sizes[p]
        rows = reconcile.vision_rows(p)
        lines = pages[p].splitlines()
        for run in runs:
            x0, y0, x1, y1, size = d[run[0]]
            for n, i in enumerate(run):
                def like(r):
                    return difflib.SequenceMatcher(None, lines[i], r[1]).ratio()
                cands = [r for r in rows if y0 / H - 0.01 <= r[0][1] <= y1 / H + 0.01]
                best = max(cands, key=like, default=None)
                if best and like(best) > 0.7:
                    b = best[0]
                    g[p, i] = (round(b[0] * W), round(b[1] * H), round(b[2] * W), round(b[3] * H), size)
                else:
                    h = (y1 - y0) / len(run)
                    g[p, i] = (x0, round(y0 + n * h), x1, round(y0 + (n + 1) * h), size)
    return g


def geometry(pages=None):
    g = {}
    with GEOMETRY.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            g[int(r["pdf"]), int(r["line"])] = (int(r["x0"]), int(r["y0"]), int(r["x1"]), int(r["y1"]), float(r["size"]))
    pages = pages or text.load()
    return by_vision(unmerge(g, pages), pages)


def whole_rows(rows):
    """Vision now and then reads a printed line as two or three pieces side by side: each such row is put together."""
    rows = sorted(rows, key=lambda r: r[0][0])
    out = []
    for b, t in rows:
        h = b[3] - b[1]
        for k, (c, u) in enumerate(out):
            if abs((c[1] + c[3]) / 2 - (b[1] + b[3]) / 2) < 0.4 * h and b[0] >= c[2] - 0.01:
                out[k] = ((c[0], min(c[1], b[1]), b[2], max(c[3], b[3])), u + " " + t)
                break
        else:
            out.append((b, t))
    return out


def by_vision(g, pages):
    """The hOCR's boxes of this scan lose a line's first words in the shadow of the gutter, which makes a full line
    look set in: each line takes the left and right of Vision's line of the same words nearby, where there is one (Vision boxes
    every line, and keeps the shadowed words)."""
    import difflib
    import reconcile
    sizes = page_sizes()
    byp = {}
    for (p, i), x in g.items():
        byp.setdefault(p, []).append(i)
    for p, ids in byp.items():
        if p not in pages or p not in sizes:
            continue
        W, H = sizes[p]
        rows = whole_rows(reconcile.vision_rows(p))
        lines = pages[p].splitlines()
        for i in ids:
            if i >= len(lines) or not lines[i].strip():
                continue
            x0, y0, x1, y1, size = g[p, i]
            near = [r for r in rows if abs(r[0][1] * H - y0) < 120]
            sm = difflib.SequenceMatcher(None, "", lines[i], autojunk=False)
            best, score = None, 0.75
            for b, t in near:
                sm.set_seq1(t)
                if sm.real_quick_ratio() > score and sm.quick_ratio() > score:
                    r = sm.ratio()
                    if r > score:
                        best, score = b, r
            if best:
                g[p, i] = (round(best[0] * W), y0, round(best[2] * W), y1, size)     # the hOCR's pitch is the steadier
    return g


def hand_pages():
    """{(PDF page, first line): [blocks]} from proofreading/hand.md, each passage under "<!-- Page P:A -->" (lines
    beginning with % are comments; a line's "⏎" is a line break within a note)."""
    if not HAND.exists():
        return {}
    out, cur = {}, None
    for line in HAND.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"<!-- Page (\d+):(\d+) -->", line.strip())
        if m:
            cur = out.setdefault((int(m.group(1)), int(m.group(2))), [])
        elif line.strip() and cur is not None and not line.startswith("%"):
            cur.append(line.replace("⏎", NOTE_LINE))
    return out


def left_edge(rows):
    """The left edge of the text as a line x = a + b*y, fitted to the lines that are not set in."""
    pts = [(y, x) for x, y in rows]
    for _ in range(3):
        if len(pts) < 3:
            break
        ys, xs = zip(*pts)
        my, mx = statistics.mean(ys), statistics.mean(xs)
        vy = sum((y - my) ** 2 for y in ys) or 1
        b = sum((y - my) * (x - mx) for y, x in pts) / vy
        a = mx - b * my
        res = [x - (a + b * y) for y, x in pts]
        keep = [(y, x) for (y, x), r in zip(pts, res) if r < 20]
        if len(keep) == len(pts):
            break
        pts = keep
    ys, xs = zip(*pts) if pts else ((0,), (0,))
    my, mx = statistics.mean(ys), statistics.mean(xs)
    vy = sum((y - my) ** 2 for y in ys) or 1
    b = sum((y - my) * (x - mx) for y, x in pts) / vy
    return lambda y: mx + b * (y - my)


def gaps(rows):
    """For each row, the pitch to the row before and after (None where a row has no box or the boxes are merged).
    A run of merged boxes takes the pitch above and below the run."""
    ys = [x[1] if x else None for _, _, x in rows]
    before = [ys[j] - ys[j - 1] if j and ys[j] is not None and ys[j - 1] is not None and ys[j] > ys[j - 1] else None
              for j in range(len(ys))]
    return before, before[1:] + [None]


def small_flags(rows, m, skip=()):
    """For each row, whether it is set in the smaller type. A line in the smaller type stands closer to its neighbour
    (about 53 pixels against 62); but a short line's box often starts lower than the type (no capital or ascender),
    so one close pitch proves nothing: it takes a run of three such lines, or two that also read small."""
    before, after = gaps(rows)
    cand = [j not in skip and (any(d is not None and d <= m['small'] for d in (b, a))
                               or (b is None and a is None and x is not None and x[4] < m['tie_size']))   # merged boxes
            for j, ((_, _, x), b, a) in enumerate(zip(rows, before, after))]
    flags = [False] * len(rows)
    j = 0
    while j < len(rows):
        if not cand[j]:
            j += 1
            continue
        k = j + 1
        while k < len(rows) and cand[k] and (before[k] is None or before[k] < m['note_gap']):   # a space ends a run
            k += 1
        sizes = [rows[i][2][4] for i in range(j, k) if rows[i][2]]
        inner = [before[i] for i in range(j + 1, k) if before[i] is not None]
        close = not inner or sum(inner) / len(inner) <= m['small']     # pitches that only alternate are noise
        quoted = rows[j][1][:1] in "‘“" and j > 0 and rows[j - 1][1].rstrip().endswith(":")    # an introduced quotation
        if close and k - j >= 2:      # (the readings' type size is no guide in this book: two close lines suffice)
            for i in range(j, k):
                flags[i] = True
        j = k
    return flags


def box(x, l):
    """A line's box, or None where the readings boxed a speck instead (far narrower than the line's letters)."""
    return None if x and len(l.strip()) > 3 and x[2] - x[0] < 10 * len(l.strip()) else x


def same_row(p, lines, g):
    """The readings now and then give one printed line as two, its halves side by side: each such pair is joined into
    the first line, which takes both boxes, and the second is left empty (so the page's line numbers stand)."""
    for i in range(len(lines) - 1):
        a, b = g.get((p, i)), g.get((p, i + 1))
        if not (a and b and lines[i].strip() and lines[i + 1].strip()):
            continue
        overlap = min(a[3], b[3]) - max(a[1], b[1])
        if overlap < 0.5 * min(a[3] - a[1], b[3] - b[1]):
            continue
        if b[0] >= a[2] - 25:
            lines[i] = lines[i].rstrip() + " " + lines[i + 1].strip()
        elif b[2] <= a[0] + 25:
            lines[i] = lines[i + 1].rstrip() + " " + lines[i].strip()
        else:
            continue
        g[p, i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), a[4])
        lines[i + 1] = ""
        del g[p, i + 1]
    return lines


NOTED = {}      # page -> the last line of the notes at its foot, as classify finds them


def carried(p, row, edge):
    """Whether a line can carry on a note from the page before: that page has notes, and the line is not set in as
    a paragraph's first line (Myers sets his cases in small type below a space, as a carried-on note stands)."""
    i, l, x = row
    if p - 1 not in NOTED:
        return False
    if re.match(r"[a-z]", l.strip()):
        return True
    return not re.search(r"[.?!][”’)\]]*\s*$", NOTED[p - 1]) and not (x and x[0] - edge(x[1]) > INDENT)


def classify(p, lines, g, taken):
    """{line: (kind, text, geometry, indent, ends)} for a page's lines not in `taken` (headings and hand-set lines,
    laid out elsewhere); kinds: body, small, verse, note. The gathering mark at the page's foot is left out."""
    rows = [(i, l, box(g.get((p, i)), l)) for i, l in enumerate(lines) if i not in taken and l.strip()]
    while rows and (GATHERING_MARK.fullmatch(rows[-1][1].strip()) or len(rows[-1][1].strip()) <= 4):
        rows.pop()
    m = measure(p)
    boxed = [r[2] for r in rows if r[2]]
    widest = max((x[2] - x[0] for x in boxed), default=0)
    edge = left_edge([(x[0], x[1]) for x in boxed if x[2] - x[0] >= 0.85 * widest] or [(x[0], x[1]) for x in boxed])
    # verse (and lines set like it: a centred attribution): set in well beyond a paragraph's indent
    beside = {j for j, (i, _, x) in enumerate(rows) if p in BESIDE_FIGURE and BESIDE_FIGURE[p][0] <= i <= BESIDE_FIGURE[p][1]}
    verse = {j for j, (i, _, x) in enumerate(rows) if x and x[0] - edge(x[1]) > VERSE_INDENT
             or p in VERSE_AT and VERSE_AT[p][0] <= i <= VERSE_AT[p][1]} - beside
    verse -= {j for j, (i, l, x) in enumerate(rows) if any(p == q and l.strip().startswith(w) for q, w in PROSE_LINES)}
    flags = small_flags(rows, m, verse)
    body = [(x[0], x[1]) for j, ((i, l, x), s) in enumerate(zip(rows, flags)) if x and not s and j not in verse]
    edge = left_edge(body or [(r[2][0], r[2][1]) for r in rows if r[2]])
    widths = sorted(x[2] for j, ((i, l, x), s) in enumerate(zip(rows, flags)) if x and not s and j not in verse)
    right = widths[len(widths) * 3 // 4] if widths else max((r[2][2] for r in rows if r[2]), default=0)
    # the notes: the foot of the page below a space (wider than any pitch within the text), every line of it in the
    # smaller type and at least one beginning a note; lines above its first figure carry on a note from the page before
    before, _ = gaps(rows)
    smallish = [f or j in verse or (x is not None and x[4] < m['tie_size']) or NOTE_START.match(l) is not None
                or (before[j] is not None and before[j] <= m['small'] + 3)     # a note's line read in the body's size
                for j, (f, (_, l, x)) in enumerate(zip(flags, rows))]
    if rows and rows[-1][2] and right - rows[-1][2][2] > SHORT and len(rows) > 1 and smallish[-2]:
        smallish[-1] = True          # the last line of a note, short, whose box stands off from the line above
    notes_from = len(rows)
    for j in range(len(rows) - 1, -1, -1):
        if not smallish[j]:
            break
        if NOTE_START.match(rows[j][1]) and (before[j] is None or before[j] >= m['note_gap']):
            notes_from = j
        elif carried(p, rows[j], edge) and before[j] is not None and before[j] >= m['continued_gap'] and \
                (flags[j] or j in verse) and j and \
                rows[j - 1][0] == rows[j][0] - 1 and not rows[j - 1][1].rstrip().endswith(":") and \
                any(NOTE_START.match(rows[k][1]) for k in range(j + 1, len(rows))):     # (after a colon: a quotation)
            notes_from = j
    if notes_from == len(rows):
        # a note's line read in the body's size stops the search from the foot: take the first figure below a space
        # whose lines below stand at the notes' pitch
        for j, (i, l, x) in enumerate(rows):
            if NOTE_START.match(l) and before[j] is not None and before[j] >= m['note_gap']:
                inner = [b for b in before[j + 1:] if b is not None and b > 20]
                if not inner or statistics.median(inner) <= 56:
                    notes_from = j
                    break
    if notes_from == len(rows):
        # a note carried on from the page before, with no figure: small type to the foot, below a wide space
        for j in range(1, len(rows)):
            if carried(p, rows[j], edge) and before[j] is not None and before[j] >= m['continued_gap'] and \
                    all(smallish[j:]) and flags[j]:
                notes_from = j
                break
    if p in NOTES_AT:       # None: the page has no notes
        notes_from = len(rows) if NOTES_AT[p] is None else \
            next(j for j, r in enumerate(rows) if r[1].lstrip().startswith(NOTES_AT[p]))
    for j in range(notes_from, len(rows)):
        flags[j] = True
    if notes_from < len(rows):
        NOTED[p] = rows[-1][1]
    out, prev_line, prev_short = {}, "", False
    for j, (i, l, x) in enumerate(rows):
        kind = "note" if j >= notes_from else "verse" if j in verse else "small" if flags[j] else "body"
        ind = (x[0] - edge(x[1])) if x and j not in beside else 0
        short = bool(x) and right - x[2] > SHORT
        ends = short and re.search(r"[.?!:’”)\]]\W*$", l) is not None
        # a line set in after a full line that breaks off mid-sentence is not a new paragraph
        if kind != "note" and prev_line and not prev_short and re.search(r"[A-Za-zà-ž,;-]$", prev_line):
            ind = 0
        prev_line, prev_short = l, short
        out[i] = (kind, l, x, ind, ends)
    return out


def unbroken_words(pages):
    """The words the book prints whole, and the compounds it prints with a hyphen within a line."""
    whole = {w.lower() for x in pages.values() for w in re.findall(r"(?<![-\w’])[A-Za-zÀ-žāēīōū]+(?![-\w’])", x)}
    compounds = {c.lower() for x in pages.values() for c in re.findall(r"[A-Za-zÀ-žāēīōū]+-[A-Za-zÀ-žāēīōū]+", x)}
    return whole, compounds


_DICT = None
SUFFIXES = ("s", "es", "ed", "d", "ing", "ly", "al", "ally", "ness", "ity", "ities", "ism", "ist", "ists", "ion", "ions",
            "ive", "ively", "ies", "ied", "er", "ers", "ment", "ments", "ical", "ically", "ize", "izes", "ized", "ization",
            "able", "ability", "ibility", "ous", "ously")


LOOKUPS = ROOT / "proofreading" / "dictionary.tsv"   # every answer the word list gave, so a build needs no word list
_SEEN = None


def in_dictionary(w):
    """The system's word list, with the common endings. Each answer is kept in proofreading/dictionary.tsv, which
    is all a machine without the word list (the CI) has to go on."""
    global _DICT, _SEEN
    w = w.lower()
    if _SEEN is None:
        _SEEN = {}
        if LOOKUPS.exists():
            for line in LOOKUPS.read_text(encoding="utf-8").splitlines()[1:]:
                k, v = line.split("\t")
                _SEEN[k] = v == "yes"
    if w in _SEEN:
        return _SEEN[w]
    words = Path("/usr/share/dict/words")
    if not words.exists():
        sys.exit(f"{w!r} is not in {LOOKUPS.name}, and there is no word list here: run the scripts on macOS and "
                 "commit what they write")
    if _DICT is None:
        _DICT = {x.strip().lower() for x in open(words, encoding="utf-8")}
    found = False
    for v in {w, w.replace("our", "or"), w.replace("ll", "l")}:      # British spellings
        if v in _DICT or any(v.endswith(x) and (v[:-len(x)] in _DICT or v[:-len(x)] + "e" in _DICT
                                                or v[:-len(x)] + "y" in _DICT) for x in SUFFIXES):
            found = True
            break
    _SEEN[w] = found
    LOOKUPS.write_text("word\tin the word list\n" + "".join(f"{k}\t{'yes' if v else 'no'}\n" for k, v in sorted(_SEEN.items())),
                       encoding="utf-8")
    return found


NOTE_LINE = "\u2028"    # a line break within a note (notes are one line each): before each line of verse in a note
                        # ("| " then the line) and before the prose that follows it


# Words broken at a line end that the dictionary does not know (Latin, German, names), checked on the scan: JOIN
# are one word, KEEP are hyphenated. proofreading/hyphens.md lists every hyphen kept at a line end.
JOIN = {
    "verschieden-heit", "anthropo-morphising", "idealisa-tion", "unrecon-cileable",
}
KEEP = set()
KEPT = []
HYPHENS = ROOT / "proofreading" / "hyphens.md"


def join_lines(a, b, words):
    """Join a printed line to the next; a word broken at the line end loses its hyphen unless the book prints it
    with one within a line, or neither the book nor the dictionary has it whole."""
    if not a:
        return b
    if a.endswith("-") and not a.endswith("--"):
        whole, compounds = words
        m1 = re.search(r"([A-Za-zÀ-žāēīōū]+)-$", a)
        m2 = re.match(r"([A-Za-zÀ-žāēīōū]+)", b)
        if m1 and m2:
            w1, w2 = m1.group(1).lower(), m2.group(1).lower()
            if f"{w1}-{w2}" in JOIN or f"{w1}-{w2}" not in compounds and f"{w1}-{w2}" not in KEEP and \
                    (w1 + w2 in whole or in_dictionary(w1 + w2)):
                return a[:-1] + b
            KEPT.append(f"{m1.group(1)}-{m2.group(1)}")
        return a + b
    if a.endswith(("—", "‘", "“")) or b.startswith("—") and not b.startswith("——"):
        return a + b                                     # a dash at either end of a line: "it seems to me / —to"
    return a + " " + b


DATELINE = re.compile(rf"(?:{text.MONTHS}|\b\d{{1,2}}(?:st|nd|rd|th)?)\b.*\d{{4}}\b[^a-z]*$|^\d{{1,2}}/\d{{1,2}}/\d{{2,4}}|^\(?(?:{text.MONTHS})\b.{{0,12}}$")


# the pages whose lines set in are verse (or an inscription, or automatic writing given line by line)
VERSE_PAGES = {149, 151, 157, 158, 171, 238, 551, 552, 604, 605, 608, 1099, 1121, 1159, 1253, 1254, 1277, 1297, 1302,
               1303, 1320, 1323, 1579}


def rejoin_centred(out):
    """A line taken as centred that a paragraph goes on from (the next line begins in lower case, or the line has no
    end) is the paragraph's first line: it joins it. A section's number opening it says so too."""
    res = []
    for k, o in enumerate(out):
        if o.startswith("{center} "):
            t = o[9:]
            nxt = next((x for x in out[k + 1:] if x.strip() and not x.startswith("<!--")), "")
            body = nxt[2:] if nxt.startswith("> ") else nxt
            if body.startswith("+ "):
                body = body[2:]
            if nxt.startswith("{center} ") and re.match(r"[a-z]", nxt[9:]):
                # two lines of one sentence, each taken as centred: a paragraph
                res.append(t + "\u0000")
                continue
            if (nxt and not nxt.startswith(("{", "#", "|", "[")) and
                    (re.match(r"[a-z]", body) or t.endswith(("-", ",")) or re.match(r"\d{3}\. ", t) or
                     not re.search(r"[.?!:;”’)\]—]$", t))):
                res.append(("> " if nxt.startswith("> ") else "") + t + "\u0000")     # joined below
                continue
        res.append(o)
    joined = []
    for o in res:
        if joined and joined[-1].endswith("\u0000") and not o.startswith("<!--") and o.strip():
            head = joined.pop()[:-1]
            body = o[2:] if o.startswith("> ") else o
            body = body.removeprefix("{center} ")
            if body.startswith("+ "):
                body = body[2:]
            joined.append(head[:-1] + body if head.endswith("-") else head + " " + body)
        else:
            joined.append(o)
    return [o[:-1] if o.endswith("\u0000") else o for o in joined]


def signature_like(l):
    """A line set far in that is a signature, an address or a date, not verse: mostly capitals (the book sets names
    and addresses in small capitals), or "(Signed)", or a date."""
    t = l.strip()
    letters = [c for c in t if c.isalpha()]
    caps = sum(c.isupper() for c in letters)
    return bool(letters) and (caps >= 0.6 * len(letters) or t.startswith(("(Signed)", "[Signed]")) or
                              DATELINE.search(t) is not None)


SMALL_WORDS = {"of", "de", "la", "le", "von", "van", "and", "on", "the", "du", "des", "in", "at"}


def small_caps(t):
    """A line in capitals and small capitals, as the readings give it in capitals, in title case: MARY HAMILTON.
    is Mary Hamilton. Initials (J. H. W.), abbreviations with points within (U.S.) and roman numerals stay."""
    def word(m):
        w = m.group(0)
        if len(w) < 2 or re.fullmatch(r"[IVXL]+", w) and len(w) <= 4 and w not in ("LIL", "VIVI"):
            return w
        low = w.lower()
        if low in SMALL_WORDS and m.start() > 0:
            return low
        if low.startswith("mc") and len(low) > 3:
            return "Mc" + low[2:].capitalize()
        return low.capitalize()
    return re.sub(r"(?<![A-Za-z’'0-9])[A-ZÀ-Ý]{2,}(?![a-z])", word, t)


def split_notes(t):
    """Short notes are set two or three to a line ("2 Suso, … pp. 289 ff. 3 Ibid., p. 291."): split a note where the
    next figure in order follows the end of a sentence."""
    m = re.match(r"\[(\d+)\] ", t)
    if not m:
        return [t]
    n, out = int(m.group(1)), []
    while True:
        nxt = re.search(rf"(?<=[.)’”])\s+{n + 1} (?=[A-Z‘“(])", t)
        if not nxt:
            return out + [t]
        out.append(t[:nxt.start()])
        n += 1
        t = f"[{n}] " + t[nxt.end():]


def main():
    pages = text.load()
    g = geometry(pages)
    words = unbroken_words(pages)
    hand = hand_pages()
    structure = {}
    for p, first, n, blocks in STRUCTURE:
        structure.setdefault(p, []).append((first, n, blocks))
    out = []
    cur = None      # the open block: [kind, text]
    ended = False   # the last body line ended a paragraph short of the right edge

    pending = []    # figures to set after the paragraph that runs on past them
    notes = margin_notes()
    placed = 0

    def flush():
        nonlocal cur
        if cur:
            k, t = cur
            if k == "note":
                out.extend(split_notes(t))
            else:
                out.append({"body": "", "small": "> ", "cont": "+ ", "smallcont": "> + "}[k] + t)
        cur = None

    for p in range(FIRST, LAST + 1):
        if p in SKIP or p not in pages:
            continue
        out.append(f"\n<!-- Page {p} -->\n")
        lines = pages[p].splitlines()
        for (q, read), printed in {**NOTE_MARKS, **LINE_STARTS}.items():
            if q == p:
                hit = [j for j, l in enumerate(lines) if l.lstrip().startswith(read)]
                if len(hit) != 1:
                    sys.exit(f"NOTE_MARKS: page {p}: {read!r} begins {len(hit)} lines")
                lines[hit[0]] = lines[hit[0]].replace(read, printed, 1)
        lines = same_row(p, lines, g)
        taken, at = set(), {}
        for first, n, blocks in structure.get(p, []):
            taken.update(range(first, first + n))
            at[first] = blocks
        for a, b in HAND_LINES.get(p, []):
            b = len(lines) if b is None else b
            taken.update(range(a, b))
            at.setdefault(a, []).append(f"{{hand {a}}}")
        rows = classify(p, lines, g, taken)
        # each marginal note at the line of text it is set level with: the line whose top is nearest the note's
        beside = {}
        for top, t in notes.get(p, []):
            text_rows = [i for i in rows if rows[i][0] != "note" and rows[i][2]]
            i = min(text_rows, key=lambda i: abs(rows[i][2][1] - top))
            # a note nearly always stands at a paragraph's first line: one within a line of its top is preferred
            near = [j for j in text_rows if abs(rows[j][2][1] - top) <= 75 and rows[j][3] > INDENT]
            if near and rows[i][3] <= INDENT:
                i = min(near, key=lambda j: abs(rows[j][2][1] - top))
            at_line = [w for (q, n), w in MARGIN_AT.items() if q == p and t.startswith(n)]
            if at_line:
                i = next(j for j in rows if rows[j][1].lstrip("+ ").startswith(at_line[0]))
            beside.setdefault(i, []).append(t)
        placed += sum(len(v) for v in beside.values())
        first_on_page = True
        for i in range(len(lines)):          # in printed order, so a heading falls where it stood
            figures = [b for b in at.get(i, []) if b.startswith("{figure")]
            pending.extend(figures)            # a figure waits for the end of the paragraph it interrupts
            blocks = [b for b in at.get(i, []) if b not in figures]
            if blocks:
                flush()
                out.extend(pending)
                pending.clear()
                ended = False
                for b in blocks:
                    m = re.fullmatch(r"\{hand (\d+)\}", b)
                    if m and not hand.get((p, int(m.group(1)))):
                        sys.exit(f"hand.md has no passage for page {p}, line {m.group(1)}")
                    out.extend(hand[p, int(m.group(1))] if m else [b])
                first_on_page = False
            if i not in rows:
                continue
            kind, l, x, ind, ends = rows[i]
            if i in beside:
                mark = "".join(f"{NOTE_OPEN}{t}{NOTE_CLOSE}" for t in beside[i])
                if cur and cur[1].endswith("-") and " " in l:   # a word broken at the line end stays whole
                    w, rest = l.split(" ", 1)
                    l = f"{w} {mark}{rest}"
                else:
                    l = mark + l
            if re.fullmatch(r"[*\s]+", l):
                flush()
                out.append("{break}")
                continue
            if kind == "note":
                if any(p == q and l.startswith(w) for q, w in NOTE_GOES_ON):
                    l = re.sub(r"^\S+ ", "“", l) if l[0].isdigit() else l
                if NOTE_START.match(l) and (ind > 20 or not (cur and cur[0] == "note")):
                    flush()
                    m = NOTE_START.match(l)
                    rest = l[m.end():]
                    rest = {"”": "“", "’": "‘"}.get(rest[:1], rest[:1]) + rest[1:]   # an opening quote read as closing
                    cur = ["note", f"[{m.group(0).strip()}] {rest}"]
                elif (cur and cur[0] == "note" and (re.match(r"[a-z]", l.strip())
                                                     or not re.search(r"[.?!:;”’)\]—]$", cur[1].rstrip()))):
                    cur[1] = join_lines(cur[1], l, words)     # a sentence runs on: the indent the reading gave misleads
                elif cur and cur[0] == "note" and ind > VERSE_INDENT:
                    # verse in a note: each line after a line separator and a bar, as "| " in the text
                    cur[1] = cur[1].rstrip() + NOTE_LINE + "| " + l.strip()
                elif cur and cur[0] == "note" and cur[1].rsplit(NOTE_LINE, 1)[-1].startswith("| "):
                    cur[1] = cur[1].rstrip() + NOTE_LINE + l.strip()        # the prose again after the verse
                elif cur and cur[0] == "note" and ind > 20 and not any(p == q and l.startswith(w) for q, w in NOTE_RUN_ON):
                    cur[1] = cur[1].rstrip() + NOTE_LINE + l.strip()        # a new paragraph within the note
                elif cur and cur[0] == "note":
                    cur[1] = join_lines(cur[1], l, words)
                else:
                    flush()
                    cur = ["note", "[+] " + l]
                continue
            if kind == "verse" and signature_like(l) and not re.match(r"[a-z]", l.strip()):
                flush()
                out.append("{signature} " + small_caps(l.strip()))
                first_on_page = False
                continue
            if kind == "verse" and p not in VERSE_PAGES:
                # a line set in that is not verse: a centred heading or label when it is short and stands alone;
                # otherwise prose, which the indent of a hanging line or a skewed scan made look like verse
                t = l.strip()
                runs_on = cur and cur[0] != "note" and (re.match(r"[a-z]", t) or
                                                        not re.search(r"[.?!:;”’)\]—]$", cur[1].rstrip()))
                if len(t) < 64 and not runs_on:
                    flush()
                    out.append("{center} " + t)
                    first_on_page = False
                    continue
                kind = "small" if cur and cur[0] in ("small", "smallcont") else "body"
                ind = 0 if runs_on else INDENT + 1
            if kind == "verse":
                flush()
                if re.match(r"[a-z]", l) and out and out[-1].startswith("| "):      # a turnover
                    out[-1] += " " + l.strip()
                else:
                    if any(p == q and l.strip().startswith(w) for q, w in STANZA_BEFORE):
                        out.append("|")                                     # a stanza ends
                    em = "\u2003" if any(p == q and l.strip().startswith(w) for q, w in VERSE_SET_IN) else ""
                    out.append("| " + em + l.strip())
                first_on_page = False
                continue
            # a line beginning in lower case carries on its paragraph, whatever its box says
            starts = (ind > INDENT or ended or any(p == q and l.startswith(w) for q, w in NEW_PARAGRAPH)) and \
                not re.match(r"[a-z]", l) and not any(p == q and l.startswith(w) for q, w in CARRY_ON)
            ended = ends
            block = "small" if kind == "small" else "body"
            if cur and cur[0] != "note" and re.match(r"[a-z]", l):     # a lower-case line carries on the open block
                block = "small" if cur[0] in ("small", "smallcont") else "body"
            if cur and cur[0] in ("body", "cont") and block == "body" and not starts:
                cur[1] = join_lines(cur[1], l, words)
            elif cur and cur[0] in ("small", "smallcont") and block == "small" and not starts:
                cur[1] = join_lines(cur[1], l, words)
            else:
                prev = next((o for o in reversed(out) if o.strip() and "<!--" not in o and not re.match(r"\[\S+\] ", o)), "")
                cont = first_on_page and not starts and prev and not prev.startswith(("#", "{", "|"))
                flush()
                if not cont:
                    out.extend(pending)
                    pending.clear()
                if block == "body":
                    cur = ["cont" if cont else "body", l]
                else:
                    cur = ["smallcont" if cont else "small", l]
            first_on_page = False
        flush()
    flush()
    out.extend(pending)
    out = rejoin_centred(out)
    OUT.write_text("\n".join(out).lstrip() + "\n", encoding="utf-8")
    HYPHENS.write_text("# Hyphens kept at a line end\n\nBy scripts/layout.py: check each on the scan; a word to join goes in "
                       "JOIN.\n\n" + "".join(f"- {w}\n" for w in sorted(set(KEPT))), encoding="utf-8")
    total = sum(len(v) for q, v in notes.items() if FIRST <= q <= LAST and q not in SKIP)
    if placed != total:
        sys.exit(f"{placed} of {total} marginal notes placed")
    print(OUT.relative_to(ROOT), sum(1 for o in out if o and not o.startswith(("<!--", "\n"))), "blocks;", placed,
          "marginal notes")


if __name__ == "__main__":
    main()
