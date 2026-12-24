"""Number the notes and tie each to its reference mark in the text.

The book numbers its notes with superior figures, afresh on each page. The readings garble the small figures, often
into !, ?, *, °, ® or •, and set them off from the word as a separate token. So, in proofreading/text.md (from
scripts/layout.py):

  - the notes are numbered through the book (the EPUB's note numbers), and each figure read is checked against its
    place on its page; a note carried over from the page before ("[+] …") is joined to it;
  - on each page, the marks in the text are found in order: a symbol, or a figure equal to the number of a note on the
    page, standing after a word or a closing mark; there must be as many as the page has notes. MARKS (below), checked
    on the scan, gives the mark's exact text where this finds the wrong one or none.

Writes proofreading/text-notes.md: the text with each mark as [^n] and each note as "[^n]: text".
Reports problems in proofreading/notes-check.md.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text.md"
OUT = ROOT / "proofreading" / "text-notes.md"
REPORT = ROOT / "proofreading" / "notes-check.md"

SYMBOL = r"[*°®•]"
PUNCT_SYMBOL = r"[!?]"     # a figure read as ! or ?: only after a stop or a closing mark
# Marks settled on the scan, where the search finds the wrong ones or none: PDF page -> [(text as read, text with ⟨⟩
# where the mark stands)], one for each note on the page, in order. The readings often take a superior figure for a
# closing quotation mark, or drop it.
MARKS = {
    112: [('Charcot’s *)', 'Charcot’s⟨⟩)')],
    424: [('interesting dream. 1', 'interesting dream.⟨⟩')],
    52: [('Swedenborg’s supernormal gift', 'Swedenborg’s supernormal⟨⟩ gift')],
    55: [('and to employ.!', 'and to employ.⟨⟩'), ('metetherial ^ world', 'metetherial⟨⟩ world')],
    61: [('marginal consciousness?—a', 'marginal consciousness,⟨⟩—a')],
    90: [('as far back as 1892, l fit', 'as far back as 1892,⟨⟩ fit')],
    96: [('acute observations ‘—a', 'acute observations⟨⟩—a')],
    172: [('elsewhere described ‘some', 'elsewhere described⟨⟩ some')],
    260: [('spirit-agency. 1 But', 'spirit-agency.⟨⟩ But'), ('in 1893, 2 my', 'in 1893,⟨⟩ my')],
    337: [('and did see her. 1', 'and did see her.⟨⟩')],
    369: [('L? Automatisme Psychologique ^ (1889)', 'L’Automatisme Psychologique⟨⟩ (1889)')],
    376: [('Binet and Fe * reV “qui', 'Binet and Féré,⟨⟩ “qui')],
    476: [('the supernatural that I', 'the supernatural⟨⟩ that I')],
    478: [('25 février,’ et', '25 février,⟨⟩ et'), ('p. 420.?', 'p. 420.⟨⟩')],
    526: [('by Nagel, 1 namely', 'by Nagel,⟨⟩ namely')],
    534: [('plus indifférent.” 1', 'plus indifférent.”⟨⟩')],
    538: [('hypnotic suggestion, 1 and', 'hypnotic suggestion,⟨⟩ and'), ('ecchymosis. 2 Dr.', 'ecchymosis.⟨⟩ Dr.'), ('fixed hour. 3 Dr.', 'fixed hour.⟨⟩ Dr.'), ('from 37 ° to 38. 5 ° C. 4 Buro', 'from 37° to 38.5° C.⟨⟩ Buro'), ('by suggestion. ® He', 'by suggestion.⟨⟩ He')],
    542: [('Krafft-Ebing ‘(mainly', 'Krafft-Ebing⟨⟩ (mainly')],
    544: [('Alma Rådberg 1:—', 'Alma Rådberg⟨⟩:—'), ('suggestion alone.?', 'suggestion alone.⟨⟩'), ('the Salpêtrière 3:—', 'the Salpêtrière⟨⟩:—')],
    566: [('Rachel Baker, 1 one', 'Rachel Baker,⟨⟩ one'), ('listen to it.? It', 'listen to it.⟨⟩ It')],
    571: [('August 1886. 1 I', 'August 1886.⟨⟩ I')],
    574: [('M. Janet. 1', 'M. Janet.⟨⟩'), ('at 3. 5 P.M. 2', 'at 3.5 P.M.⟨⟩'), ('six failures 3—the', 'six failures⟨⟩—the')],
    584: [('pointing<sup>1</sup> at', 'pointing⟨⟩ at')],
    586: [('S.P.R. Proceedings 1 in', 'S.P.R. Proceedings⟨⟩ in'), ('the mesmerist, 2 the', 'the mesmerist,⟨⟩ the'), ('and the subject. Unconscious', 'and the subject.⟨⟩ Unconscious')],
    602: [('is as follows 1:—', 'is as follows⟨⟩:—')],
    644: [('curly hair; 1 hat', 'curly hair;⟨⟩ hat'), ('with bare feet.? Miss', 'with bare feet.⟨⟩ Miss'), ('the crystal picture. *', 'the crystal picture.⟨⟩'), ('crystal picture. 4 The', 'crystal picture.⟨⟩ The')],
    649: [('was to name...-1 The', 'was to name. . . .⟨⟩ The')],
    668: [('(‘Laddie’). 1 I', '(‘Laddie’).⟨⟩ I')],
    680: [('the paper enclosed. 1 The', 'the paper enclosed.⟨⟩ The')],
    691: [('in two cases; ł in', 'in two cases;⟨⟩ in')],
    692: [('itself at once. 1 The', 'itself at once.⟨⟩ The'), ('by E. Parish. a He', 'by E. Parish.⟨⟩ He')],
    713: [('these occurrences. l Almost', 'these occurrences.⟨⟩ Almost')],
    714: [('subjective class. 1 It', 'subjective class.⟨⟩ It'), ('Kandinsky a calls', 'Kandinsky⟨⟩ calls')],
    727: [('A and B J are', 'A and B⟨⟩ are')],
    1031: [('in 1888. 1 The', 'in 1888.⟨⟩ The')],
    1051: [('Mr. Podmore has', 'Mr. Podmore⟨⟩ has')],
    1078: [('who writes:—1', 'who writes:—⟨⟩'), ('Canon Robinson! 2', 'Canon Robinson!⟨⟩')],
    1106: [('a step in evolution }', 'a step in evolution.⟨⟩'), ('psychical states. 2', 'psychical states.⟨⟩')],
    1158: [('no linguist *—had', 'no linguist⟨⟩—had')],
    1230: [('> * * * * * * 1\n> 927. The way', '* * * * * *⟨⟩\n927. The way')],
    1266: [('(p. 484) ^ she', '(p. 484),⟨⟩ she')],
    1268: [('Kakie’s death l placed', 'Kakie’s death⟨⟩ placed')],
    1308: [('like this l has', 'like this⟨⟩ has')],
    1310: [('says Plotinus, 1 “we', 'says Plotinus,⟨⟩ “we')],
    1442: [('1402–3.)<sup>1</sup>', '1402–3.)⟨⟩'), ('met his eye. 2 In', 'met his eye.⟨⟩ In')],
    1462: [('in hydromancy, 1 a', 'in hydromancy,⟨⟩ a')],
    1463: [('a translation of a paper', 'a translation⟨⟩ of a paper')],
    1490: [('July, 1887. 1', 'July, 1887.⟨⟩')],
    1563: [('Prof. Lodge ‘as merely', 'Prof. Lodge⟨⟩ as merely')],
    1572: [('January 20th, 1894. 1', 'January 20th, 1894.⟨⟩')],
    1599: [('Podmore continues ‘), no', 'Podmore continues⟨⟩), no')],
}
# Quotation marks and the like, read on the scan, in the text with its marks: (as read, as printed); each once.
FIXES = [
    # the readings' • : a speck of dirt, or a quotation mark (each read on the scan)
    ('the • effects', 'the effects'),
    ('experiments, • the motor', 'experiments, the motor'),
    ('+ • records', '+ records'),
    ('a • unique', 'a unique'),
    ('the • aid', 'the aid'),
    ('the • molecular', 'the molecular'),
    ('the • neurones', 'the neurones'),
    ('then • seized upon ‘by', 'then ‘seized upon’ by'),
    ('\n• I. F\n', '\n'),
    ('yards away... •', 'yards away...'),
    ('vol. viii. p. 34 •', 'vol. viii. p. 34.'),
    ('was 3 • 30 A.M.', 'was 3.30 A.M.'),
    ('written • private,’', 'written ‘private,’'),
    ('words: • Death warning!... ‘', 'words: ‘Death warning!...’'),
    ('and then a • Why do you ask? ‘She replied: • During', 'and then a ‘Why do you ask?’ She replied: ‘During'),
    ('repeating • God save the Queen ‘meanwhile', 'repeating ‘God save the Queen’ meanwhile'),
    ('say • Doctor ‘(', 'say ‘Doctor’ ('),
    ('case of • trial by battel ‘offered', 'case of ‘trial by battel’ offered'),
    ('> • Do not be surprised,’', '> ‘Do not be surprised,’'),
    ('| • I recognise thy glory; ‘in such', '| ‘I recognise thy glory;’ in such'),
    ('MUe * A. E.', 'Mlle. A. E.'),   # p. 544
    ('CompUs Ktndus dt la SociM eU Biologit', 'Comptes Rendus de la Société de Biologie'),   # p. 544
    ('18th, . 1.21', '18th,'),   # the gathering's mark (VOL. I. 2 I) read into the note   # p. 545
    ('“blue cedema.”', '“blue œdema.”'),   # p. 545
    ('May 1 760. See also the case of « X + Y = Z “in', 'May 1760. See also the case of “X + Y = Z” in'),   # p. 566
    ('Cues I and 4 were', 'Cases 1 and 4 were'),   # p. 574
    ('be cursive ® Japanese', 'be cursive Japanese'),   # p. 1158
]


# A note on a note: PDF page -> (text in the note before, with ⟨⟩ where the last note's mark stands).
NOTE_IN_NOTE = {}


def candidates(body, numbers):
    """(start, end) of each likely mark in a page's text, in order."""
    found = []
    for m in re.finditer(rf"(?<=[\w.,;:’”)\]])\s?(\d\s?{SYMBOL}|{SYMBOL}(?: ?{SYMBOL})?|(?<=[.,;:’”)]){PUNCT_SYMBOL}|\d{{1,2}})"
                         rf"(?=[\s.,;:’”)—]|$)", body):
        tok = m.group(1)
        if tok == "*" and not m.group(0).startswith(" "):
            continue        # the asterisk of an italic phrase
        if re.fullmatch(r"\d{1,2}", tok) and (m.start() == 0 or body[m.start() - 1] == "\n" or m.group(0)[0] == "\n"):
            continue        # the figure of a numbered paragraph
        if re.fullmatch(rf"\d\s?{SYMBOL}", tok) and int(tok[0] + "0") // 10 not in {n // 10 for n in numbers if n >= 10}:
            continue
        if re.fullmatch(r"\d{1,2}", tok):
            if int(tok) not in numbers:
                continue
            before = body[max(0, m.start() - 12):m.start()]
            # a figure in a reference (Part I, 52; Ch. II, 15) or a date is not a mark
            if re.search(r"(?:Part|Ch|Sect|Bk|Book|[IVX]+|\d)[.,]?\s?$", before):
                continue
        found.append((m.start(), m.end()))
    return found


def stray_quotes(body):
    """(start, end) of each closing quotation mark with no opening one before it on the page: the readings often take
    a superior figure for one ("justification.’ Difficult"). An apostrophe within or ending a word is not one."""
    out, open_ = [], {"’": 0, "”": 0}
    for m in re.finditer(r"[‘“’”]", body):
        c = m.group(0)
        if c in "‘“":
            if c == "‘" and m.start() and body[m.start() - 1].isalpha():
                continue
            open_["’" if c == "‘" else "”"] += 1
            continue
        if c == "’" and m.end() < len(body) and body[m.end()].isalpha():
            continue                                    # don’t, Bergson’s
        if c == "’" and re.search(r"(?:s|in)$", body[max(0, m.start() - 3):m.start()]) and \
                re.match(r" [a-z]", body[m.end():m.end() + 2]) and not open_["’"]:
            pass                                        # a plural possessive (the senses’ data) is also stray
        if open_[c]:
            open_[c] -= 1
            continue
        if m.start() and re.match(r"[\w.,;:)]", body[m.start() - 1]) and re.match(r"\s|$", body[m.end():m.end() + 1]):
            out.append((m.start(), m.end()))
    return out


def stray_openers(para):
    """An opening quotation mark just after a note's mark, which nothing in the paragraph closes, is the figure read
    twice."""
    for m in reversed(list(re.finditer(r"(?<=\]) ([‘“])(?=\w)", para))):
        a, b = ("‘", "’") if m.group(1) == "‘" else ("“", "”")
        rest = para[m.end():]
        if len(re.findall(rf"{b}(?!\w)", rest)) <= rest.count(a):
            para = para[:m.start()] + " " + para[m.end():]
    return para


def printed_style(s):
    """As the book sets them: ellipses spaced (". . .", after a sentence ". . . .")."""
    s = re.sub(r"(?<=\w)\.\.\.\.", ". . . .", s)
    s = re.sub(r"“\s?\.\.\.\s?", "“. . . ", s)
    s = re.sub(r"\s?\.\.\.(?=\S)(?![”’.])", " . . . ", s)
    s = re.sub(r"\s?\.\.\.", " . . .", s)
    return s


def main():
    lines = TEXT.read_text(encoding="utf-8").split("\n")
    # pass 1: number the notes
    seq, on_page, chapter, page = 0, 0, "Preface", None
    notes = {}        # line index -> (page, number, chapter, text)
    report = []
    last = None       # the line index of the last note, which a "[+]" line carries on
    for i, l in enumerate(lines):
        m = re.match(r"<!-- Page (\d+)", l)
        if m:
            page, on_page = int(m.group(1)), 0
        elif re.match(r"#{1,2} ", l):
            chapter = l.lstrip("# ")
        elif l.startswith("[+] "):
            if last is None:
                sys.exit(f"page {page}: a note carried on with no note before it")
            if notes[last][0] in NOTE_IN_NOTE:      # the note on a note is whole; the note it belongs to carries on
                last = sorted(notes)[-2]
            p0, n0, ch0, b0 = notes[last]
            notes[last] = (p0, n0, ch0, (b0[:-1] + l[4:]) if b0.endswith("-") else b0 + " " + l[4:])
            lines[i] = None
        elif re.match(r"\[(?:\d{1,2}|[*°®•†‡§¶])\] ", l):
            seq += 1
            on_page += 1
            mark, body = re.match(r"\[(\d{1,2}|[*°®•†‡§¶])\] (.*)", l).groups()
            body = re.sub(rf"^(?:{SYMBOL}\s?)+", "", body)   # a mark read twice ("1 ° Cf.")
            if mark.isdigit() and int(mark) != on_page and not (page in NOTE_IN_NOTE and int(mark) == 1):
                report.append(f"| {page} | {chapter} | note {on_page} on the page | figure read as {mark} |")
            notes[i] = (page, seq, chapter, body)
            last = i
    # pass 2: the marks, page by page
    by_page = {}
    for i, (p, n, ch, _) in notes.items():
        by_page.setdefault(p, []).append(n)
    out, page, cur_chapter = [], None, "Preface"
    unmatched = 0
    page_lines = []

    def emit_page():
        nonlocal unmatched
        if page is None:
            return
        nums = by_page.get(page, [])
        inner = None
        if page in NOTE_IN_NOTE:
            inner, nums = nums[-1], nums[:-1]
            old, new = NOTE_IN_NOTE[page]
            k = next(k for k, l in enumerate(page_lines) if l.startswith(f"[^{nums[-1]}]: "))
            if page_lines[k].count(old) != 1:
                sys.exit(f"NOTE_IN_NOTE[{page}]: {old!r} not in note {nums[-1]}")
            page_lines[k] = page_lines[k].replace(old, new.replace("⟨⟩", f"[^{inner}]"))
        # a mark settled in MARKS may stand in a heading (Appendix X's title)
        body_idx = [j for j, l in enumerate(page_lines)
                    if l and (not l.startswith(("<!--", "[^", "{")) or l.startswith("{html}"))
                    and (page in MARKS or not l.startswith("#"))]
        joined = "\n".join(page_lines[j] for j in body_idx)
        if page in MARKS:
            fixes = MARKS[page]
            if len(fixes) != len(nums):
                sys.exit(f"MARKS[{page}]: {len(fixes)} marks for notes {nums}")
            for (old, new), n in zip(fixes, nums):
                if joined.count(old) != 1:
                    sys.exit(f"MARKS[{page}]: {old!r} occurs {joined.count(old)} times")
                joined = joined.replace(old, new.replace("⟨⟩", f"[^{n}]"))
            spans = []
        else:
            spans = candidates(joined, set(range(1, len(nums) + 1))) if nums else []   # figures as printed: per page
            if nums and len(spans) < len(nums):
                more = sorted(set(spans) | set(stray_quotes(joined)))
                if len(more) == len(nums):
                    spans = more
        if nums and page not in MARKS and len(spans) != len(nums):
            unmatched += 1
            report.append(f"| {page} | {cur_chapter} | notes {', '.join(map(str, nums))} | "
                          f"{len(spans)} marks found: {'; '.join(repr(joined[max(0, a - 15):b]) for a, b in spans)} |")
            spans = []
        for (a, b), n in sorted(zip(spans, nums), reverse=True):
            joined = joined[:a] + f"[^{n}]" + joined[b:]
        new = joined.split("\n") if body_idx else []
        for j, k in enumerate(body_idx):
            page_lines[k] = new[j]
        out.extend(page_lines)

    for i, l in enumerate(lines):
        if l is None:
            continue
        if l.startswith("<!-- Page"):
            emit_page()
            page = int(re.match(r"<!-- Page (\d+)", l).group(1))
            page_lines = [l]
            continue
        if re.match(r"#{1,2} ", l):
            cur_chapter = l.lstrip("# ")
        if i in notes:
            _, n, _, body = notes[i]
            l = f"[^{n}]: {body}"
        page_lines.append(l)
    emit_page()
    text = "\n".join(l for l in out if l is not None)
    for old, new in FIXES:
        if text.count(old) != 1:
            sys.exit(f"FIXES: {old!r} occurs {text.count(old)} times")
        text = text.replace(old, new)
    text = text.replace("•.. ", ". . . ").replace("•..", ". . .")      # an ellipsis
    # a gathering's signature (VOL. I. 2 M) at a page's foot that the layout took for text
    text = re.sub(r"(?m)^(?:> )?(?:VOL|vol|Vol)\.?\.? ?[iIl1nu]{1,2}\.? ?[0-9]? ?[A-Za-z0-9]{0,2}\n", "", text)
    text = re.sub(r":-(?=\]?$)", ":—", text, flags=re.M)               # the book's colon and dash
    text = text.replace("1 : 000 $ 000", "1:000$000")                     # Brazilian reis, as printed
    text = re.sub(r"\$ (?=\d)", "$", text)                                # dollars
    text = "\n".join(stray_openers(l) for l in text.split("\n"))
    # the book's own asterisks (the Glossary's mark of a word Myers coined; a row of stars) are set as ∗, so that
    # the asterisks of the italics are not confused with them
    text = re.sub(r"(?<![\w*])\* (?=[A-Za-z])", "∗", text)
    text = re.sub(r"(?m)^(?:\* ){5}\*", "∗ ∗ ∗ ∗ ∗ ∗", text)
    OUT.write_text(printed_style(text), encoding="utf-8")
    REPORT.write_text("# Notes to check on the scan\n\n| PDF | chapter | notes | problem |\n|---|---|---|---|\n"
                      + "\n".join(report) + "\n", encoding="utf-8")
    print(f"{len(notes)} notes; {unmatched} pages with marks to settle; {len(report)} lines in {REPORT.name}")


if __name__ == "__main__":
    main()
