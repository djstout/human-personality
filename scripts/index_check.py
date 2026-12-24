#!/usr/bin/env python3
"""Check the index (ii. 631–660) against the text: for each page an entry cites, look on that page for its heading's
word or the sub-entry's own first words (a page either side is allowed, since a paragraph carried over a page sits
with the page it begins on). A page number takes the volume (i. or ii.) last named in its entry. A miss is worth a
look on the scan: it is not always a mistake, since an entry can name a matter the page treats in other words.

    python3 scripts/index_check.py     # lists the misses
"""
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
INDEX = ROOT / "proofreading" / "index.md"
SMALL = {"the", "a", "an", "of", "in", "on", "and", "to", "by", "for", "with", "see", "case", "cases", "cited",
         "quoted", "dr", "mr", "mrs", "miss", "prof", "rev", "la", "le", "les", "de", "du", "des", "die", "der"}


def fold(s):
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z]", "", "".join(c for c in s if not unicodedata.combining(c)).lower())


def label(pdf):
    if 48 <= pdf < 1000:
        return ("i", pdf - 47)
    if pdf >= 1022:
        return ("ii", pdf - 1021)
    return None


def pages():
    t = TEXT.read_text(encoding="utf-8")
    out = {}
    for n, b in re.findall(r"<!-- Page (\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S):
        k = label(int(n))
        if k:
            out[k] = fold(b)
    return out


def keys(s):
    words = [w for w in re.findall(r"[A-Za-zÀ-ÿœæŒÆ]+", s) if fold(w) not in SMALL and len(fold(w)) >= 3]
    return [fold(w)[:6] for w in words[:2]]


MISSES = []


def main():
    text = pages()
    src = re.sub(r"<!--.*?-->", "", INDEX.read_text(encoding="utf-8"), flags=re.S)
    entries, head = [], ""
    for line in src.splitlines():
        if not line.strip():
            continue
        if line.startswith("+ "):
            entries[-1] = (entries[-1][0], entries[-1][1] + " " + line[2:])
            continue
        sub = line.startswith("- ") or line.startswith("-- ")
        body = re.sub(r"^-+ ", "", line)
        if not sub and not re.match(r"[—=–-]+,", body):
            head = body
        if not sub and re.match(r"[—=–-]+,", body):
            entries.append((head, body))                  # —, Mrs.: the name above, repeated
            continue
        entries.append((head if sub else "", body))
    misses, refs = [], 0
    for head, line in entries:
        ks = keys(re.sub(r"\(.*?\)", "", line)) + keys(head)[:1]
        vol = None
        line = re.sub(r"\bnotes? \d+(?:, \d+)?", "note", line)
        for m in re.finditer(r"(?<![\w.])(i{1,2})\. (?=\d)|(?<![\w.(])(\d{1,3})(?:–(\d{1,3}))?(?![\w)])", line):
            if m.group(1):
                vol = m.group(1)
                continue
            if vol is None:
                continue
            a = int(m.group(2))
            b = a
            if m.group(3):
                e = m.group(3)
                b = int(str(a)[:len(str(a)) - len(e)] + e) if len(e) < len(str(a)) else int(e)
            refs += 1
            span = range(a - 1, max(a, b) + 2)
            if not any(k in text.get((vol, p), "") for p in span for k in ks):
                misses.append(f"{line[:70]} | {vol}. {m.group(0)} | {ks}")
                MISSES.append((line, f"{vol}. {m.group(0)}"))
    print(f"{refs} references; {len(misses)} where the entry's words aren't found:")
    for x in misses:
        print("  " + x)


if __name__ == "__main__":
    main()
