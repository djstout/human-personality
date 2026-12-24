#!/usr/bin/env python3
"""Set the index (Volume II, pp. 631–660; PDF 1652–1681) from the scan, an entry to a line.

    python3 scripts/index_build.py      # writes proofreading/index.md and proofreading/index-check.md

Two readings of each column: Apple Vision's reading of the column alone (proofreading/readings/index-vision/
NNNN-C.tsv, C 0 for the left column, 1 for the right: each line with its box as fractions of the column's image), and
the Archive's hOCR words that fall on the same line (the hOCR's own lines run two printed lines together where the
page is skewed, so its words are taken by their boxes). Vision gives the lines; the hOCR checks their references.
A line Vision missed is taken from the hOCR's words.

Each line is placed by its indent from the column's edge, as the book sets them:

    about 0      an entry                  Automatisms—
    about 100    a sub-entry               Highest-level and other centres active in,
    150 and more a turnover of the line before    i. 74.

The figures the readings miss (8o, S67, 58g) and the volumes (1. for i., 11. or il. for ii.) are mended in the
references. Where the two readings still differ in a line's references, or Vision missed the line, the line is
listed in proofreading/index-check.md to be read on the scan; LINE_FIXES record what the scan shows.

proofreading/index.md: `<!-- Page N -->` markers; an entry to a line; a sub-entry after "- "; a line that carries on an
entry from the page before after "+ ".
"""
import difflib
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crops  # noqa: E402
import index_draft  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VISION = ROOT / "proofreading" / "readings" / "index-vision"
OUT = ROOT / "proofreading" / "index.md"
CHECK = ROOT / "proofreading" / "index-check.md"
SUB, TURN = 60, 118          # the indents (pixels of the scan) of a sub-entry and of a turnover

# (PDF page, column, line as read): the line as printed, read on the scan
LINE_FIXES = {
    (1652, 0, '43-4•'): '43–4.',
    (1652, 0, 'by, ii. 170-1, 466-73, 493-5;'): 'by, ii. 25, 170–1, 466–73, 493–5;',
    (1652, 1, '@1100'): 'Alger, Mrs., case of, cited, ii. 248 note.',
    (1652, 1, '@1148'): 'Alice, clairvoyant diagnosis by, i. 486–7.',
    (1652, 1, '@1202'): 'Allbright, Mr., planchette experiments by,',
    (1654, 0, '@616'): 'Benedikt, Prof., i. 490; cited, i. 514.',
    (1654, 0, '161-2, 170, 20%, 439, 443, 459, 460,'): '161–2, 170, 207, 439, 443, 459, 460,',
    (1655, 0, '396; experiments by, i. 632-4; ii.'): 'ii. 396; experiments by, i. 632–4; ii.',
    (1655, 0, 'i. 335.'): 'i. 335.',
    (1655, 1, 'Circles, system of, ii. 57°-'): 'Circles, system of, ii. 570.',
    (1656, 1, '583.'): '583.',
    (1657, 0, '1• 352.'): 'i. 352.',
    (1657, 0, 'Day-dreaming habit, i. тоб.'): 'Day-dreaming habit, i. 106.',
    (1657, 0, '@3577'): '513.',
    (1658, 0, 'i1 140.'): 'ii. 140.',
    (1658, 1, '"Du Magnétisme Anímale," citéd,'): '“Du Magnétisme Animale,” cited, i. 159',
    (1658, 1, '476, reported'): '476, 510–12, 531–2; cases reported',
    (1660, 1, "491 and note3, 5'4; quoted, i.. 439;"): '491 and note 3, 514; quoted, i. 439;',
    (1660, 1, 'Fuchs, cited, i• 514.'): 'Fuchs, cited, i. 514.',
    (1661, 0, 'Garrison, Thomas B., case of, ii. 112-I4.'): 'Garrison, Thomas B., case of, ii. 112–14.',
    (1661, 1, "—, Dr. C. T'heodore, quoted, i. 472-3-"): '—, Dr. C. Theodore, quoted, i. 472–3.',
    (1661, 1, 'Collective, 62-3, 69-71, 246, 257'): 'Collective, i. 62–3, 69–71, 246, 257,',
    (1661, 1, '260-5, 273, 292-3, 680-2; ii. 197, 388.'): '260–5, 273, 292–3, 680–2; ii. 197, 388.',
    (1663, 0, 'ii. 37, 59, 107, 173, 19°, 322, 560;'): 'ii. 37, 59, 107, 172, 190, 322, 560;',
    (1663, 0, 'reported by,i369,692-3i sent to, i.'): 'reported by, i. 369, 692–3; sent to, i.',
    (1663, 0, '421-32434-6; 11. 107-14, 183-5,405-9,'): '421–3, 434–6; ii. 107–14, 183–5, 405–9,',
    (1663, 0, '5.29, 533-4, 536-7, 546-50, 555; criti-'): '529, 533–4, 536–7, 546–50, 555; criti-',
    (1664, 0, '402-8, 470, ,490-8, 510; 11.'): '462–8, 476, 490–8, 518; ii. 311–12;',
    (1664, 1, '@2034'): '309.',
    (1664, 1, '90, natural, contrasted with, i.'): '90, 202; natural, contrasted with, i.',
    (1665, 0, 'I73•'): '173.',
    (1666, 1, 'states of, 238; telæsthesia of, i.'): 'states of, i. 238; telæsthesia of, i.',
    (1666, 1, "661-3; apparition' seen by,"): '661–3; apparition seen by, ii. 61,',
    (1667, 0, '"Lancet," cited, i.491 note4.'): '“Lancet,” cited, i. 491 note 4.',
    (1667, 0, '645.note?; ii. 3* note, Iot notes, 555;'): '645 note 2; ii. 31 note, 101 notes, 555;',
    (1667, 0, '@3465'): '155.',
    (1667, 1, '238; cited, i. 6oz note; ii. 239, 542,'): '238; cited, i. 601 note; ii. 239, 542,',
    (1668, 0, 'Macario, Dr., cited, i. 522 note.'): 'Macario, Dr., cited, i. 522 note 1.',
    (1668, 0, '574-5, 645 note2 ; quoted, i. 505-8.'): '574–5, 645 note 2; quoted, i. 595–8.',
    (1668, 0, 'i. Io.'): 'i. 10.',
    (1668, 0, '@2024'): '104.',
    (1668, 0, '@3026'): 'seq.',
    (1668, 0, 'Materialisation (ectoplasy), ii.'): 'Materialisation (ectoplasy), ii. 529, 541,',
    (1668, 1, '@2646'): '132.',
    (1669, 0, 'Post - epileptic states, of, i. 61, 309.'): 'Post-epileptic states, of, i. 61, 309,',
    (1669, 0, '313-1E.'): '313–15.',
    (1669, 1, 'note, 506, 51% 527-30.'): 'note, 506, 513, 515, 527–30, 533–7,',
    (1670, 1, 'Suggestibility, relation to, i. 162, 440-1.'): 'Suggestibility, relation to, i. 162, 440–1.',
    (1670, 1, '461,463; quoted, i. 303-5, 46L.'): '461, 463; quoted, i. 303–5, 461.',
    (1670, 1, 'її. 199, 20%, 426-31.'): 'ii. 199, 207, 426–31.',
    (1671, 1, 'Pététin, cited, i. 485-6, 509, 523, 539 note2.'): 'Pététin, cited, i. 485–6, 500, 523, 539 note 2.',
    (1671, 1, '291; їi. 323, 345-6.'): '291; ii. 323, 345–6.',
    (1671, 1, '699-700 ; il. 31, 42-5, 52, IOI, 114,'): '699–700; ii. 31, 42–5, 52, 101, 114,',
    (1672, 1, '"Progrès Médical," cited, i. 497 notes2,3.'): '“Progrès Médical,” cited, i. 497 notes 2, 3.',
    (1673, 0, 'Prudhomme, Sully, quoted, i. 80; ii. 139.'): 'Prudhomme, Sully, quoted, i. 89; ii. 139.',
    (1673, 0, '1.39 note1.'): '139 note 1.',
    (1676, 0, 'with, 17°, 172;'): '202; contrasted with, i. 170, 172;',
    (1676, 1, '-, Hélène, Mlle., case of, ii.'): '—, Hélène, Mlle., case of, ii. 131–44;',
    (1676, 1, '@1370'): '343.',
    (1678, 0, 'Surin. Père, case of, cited, i. 304.'): 'Surin, Père, case of, cited, i. 304.',
    (1679, 1, '@3478'): '149–53.',
    (1681, 1, 'note3,540, 546, 558.'): 'note 2, 540, 546, 558.',
}
# (PDF page, column, line as read): not a line of the index (a page's heading, a speck)
NOT_LINES = {
    (1666, 1, 'cta'),
}

# (entry as set, entry as printed), read on the scan: words every reading missed, entries run together (a
# new line in the second splits them)
ENTRY_FIXES = [
    ('“Croonian Lectures on”Evolution and Dissolution of the Nervous System, The, cited,', '“Croonian Lectures on Evolution and Dissolution of the Nervous System, The,” cited,'),
    ('dream-consciousness primary conscious- with ness, i. 12 note 2.', 'dream-consciousness with primary consciousness, i. 12 note 2.'),
    ('“Myth, Ritual, and”Religion, cited,', '“Myth, Ritual, and Religion,” cited,'),
    ('Crawford, Earl’o of (Lord Lindsay), cited, ii. 533.4–579, 581, 58.', 'Crawford, Earl of (Lord Lindsay), cited, ii. 533–4, 579, 581.'),
    ('—, Jim, alleged from, ii. 474–7. case of, ii. 153–4.', '—, Jim, alleged communication from, ii. 474–7.\n—, S., case of, ii. 153–4.'),
    ('- Dowsers, of, i. 48t.', '- Dowsers, of, i. 481.'),
    ('- Drawing, ii. 400–1, 442–3, 449. and hypnotism, relation to, i. 104.', '- Drawing, ii. 400–1, 442–3, 449.\n- Genius and hypnotism, relation to, i. 104.'),
    ('Mlle., case of, i. 533. -, —, Mr., hallucination of, ii. 381.', '—, Mlle., case of, i. 533.\n—, Mr., hallucination of, ii. 381.'),
    ('planchette writing by, ii. 161–7, 457–8.', 'planchette writing by, ii. 161–7, 457–8.'),
    ('hypnotic effect on, i. 475. and external character of, i. 223.', 'hypnotic effect on, i. 475.\n- Internal and external character of, i. 223.'),
    ('Podmore, Frank-* Cases under notice of —attested by,', 'Podmore, Frank—\n- Cases under notice of—attested by,'),
    ('- Census of Hallucinations, on of, i. 570.', '- Census of Hallucinations, on committee of, i. 570.'),
    ('ii. 72 and note75 and note.', 'ii. 72 and note, 75 and note.'),
    ('i. 224 note, 6ıg note;', 'i. 224 note, 619 note;'),
    ('i. 644–5 and ii. 264;.', 'i. 644–5 and ii. 264.'),
    ('—, Mr. (mesmerist), ‘apparition of,', '—, Mr. (mesmerist), apparition of,'),
    ('Maughan, Miss Edith’ (Mrs.', 'Maughan, Miss Edith (Mrs.'),
    ('i. 173–5,’1, 179;', 'i. 173–5, 179;'),
    ('Speech—T Hysteric disturbances', 'Speech—\n- Hysteric disturbances'),
    ('Spiritualism—C Books on', 'Spiritualism—\n- Books on'),
    ('case cited, i. 29, 205; 137, 190–1,198,', 'case cited, i. 29, 205; ii. 137, 190–1, 198,'),
    ('“Statuvolism,” cited, i. 160, 48. quoted, i. 555–6.', '“Statuvolism,” cited, i. 160, 485, 500; quoted, i. 555–6.'),
    ('588–9, 591, 593. 595.', '588–9, 591, 593, 595.'),
    ('471, 472 486, 490–1', '471, 472, 486, 490–1'),
    ('ii. 144–53, 450•..', 'ii. 144–53, 450.'),
    ('\n- Sir Oliver, experiments by', '\n—, Sir Oliver, experiments by'),
    ('Luminescence, ii. 538–9; metetherial, 542.', 'Luminescence, ii. 538–9; metetherial, ii. 542.'),
    ('Character, hypnotic influence on, i. 192 198–202.', 'Character, hypnotic influence on, i. 192, 198–202.'),
    ('case of patient of, i. 130–1 331;', 'case of patient of, i. 130–1, 331;'),
    ('ii. 122, 416–18. I- Jeanne, case of, i. 460.', 'ii. 122, 416–18.\n—, Jeanne, case of, i. 460.'),
    ('- Dreams reach17g, i. 226–7. Dreams reaching, Excursive theory of, i. 232.', '- Dreams reaching, i. 226–7.\n- Excursive theory of, i. 232.'),
    ('-- Sex immaterial to success in, i. 438–9., Sight affected by,', '-- Sex immaterial to success in, i. 438–9.\n-- Sight affected by,'),
    ('-- Demoniacal possession, in, i. 304 Evidential quality in,', '-- Demoniacal possession, in, i. 304.\n-- Evidential quality in,'),
    ('546–9, 551–4. Case recorded by, ii. 560–1.', '546–9, 551–4.\n- Case recorded by, ii. 560–1.'),
    ('422, -435–40,', '422, 435–40,'),
    ('Sch-, Jeanne, case of, i-517–18.', 'Sch—, Jeanne, case of, i. 517–18.'),
    ('- Frederick L., case reported', '—, Frederick L., case reported'),
    ('Lodge, Mrs.,hallucination', 'Lodge, Mrs., hallucination'),
    ('“Livre des Médiums,” cited, ii. 117 note. ataxy, motor suggestibility of, ii. 114•-', '“Livre des Médiums,” cited, ii. 117 note.\nLocomotor ataxy, motor suggestibility of, ii. 114.'),
    ('Sir Oliver,experiments, i. 612; il 238;', 'Sir Oliver, experiments by, i. 612; ii. 238;'),
    ('Dr. H. Radcliffe, cited, ii. 529 note.', 'Crocker, Dr. H. Radcliffe, cited, ii. 529 note.'),
    ('ii. 60–76, 323–39, 342–4 348–56, 359–61, -375–6,', 'ii. 60–76, 323–39, 342–4, 348–56, 359–61, 375–6,'),
    ('C. T.. case of, i. 372–3.', '—, C. J., case of, i. 372–3.'),
    ('Rev. C. T., case reported by, ii. 66–7.', 'Forster, Rev. C. T., case reported by, ii. 66–7.'),
    ('“Gelalius “control,', '“Gelalius” control,'),
    ('Green, Mrs., dream, of, i. 43t-3: ii. 55.', 'Green, Mrs., dream of, i. 431–3; ii. 55.'),
    ('Gurwood, Col. John, communications from, i. 163–7.', 'Gurwood, Col. John, communications from, ii. 163–7.'),
    ('“American “Journal’ of Psychology,”', '“American Journal of Psychology,”'),
    ('“Annales” des Sciences Psychiques,”', '“Annales des Sciences Psychiques,”'),
    ('—, Miss (Dr. Bramwell’s patient), case of,| i.', '—, Miss (Dr. Bramwell’s patient), case of, i.'),
    ('Coloured, i. 225, 566–7: ii. 270. involving visual faculty', 'Coloured, i. 225, 566–7; ii. 270.\n- Hallucinations involving visual faculty'),
    ('Beaumont, “Mrs., apparition of,', 'Beaumont, Mrs., apparition of,'),
    ('i. 143–4, 413–415:ii:55.', 'i. 143–4, 413–415; ii. 55.'),
    ('ii. 217, 55t.', 'ii. 217, 551.'),
    ('(see also *”Phantasms Living”), i. 4,', '(see also “Phantasms of the Living”), i. 4,'),
    ('- Experiments by, i. 240, 497, 541–2, 600. ii. 223. -Moses case, view of, “Phantasms of the Quoted (see also “Phantasms of the Living “), i. 420 note, 425, 428, 448–52, 494, 502–5: 529,', '- Experiments by, i. 240, 497, 541–2, 600.\n- Moses case, view of, ii. 223.\n- Quoted (see also “Phantasms of the Living”), i. 420 note, 425, 428, 448–52, 494, 502–5, 529,'),
    ('Dentistry-.', 'Dentistry—'),
    ('Moleculesguidance of, individually, ii. 522.', 'Molecules—\n- Selective guidance of, individually, ii. 522.'),
    ('Sensory automatismand hypnotism, relation to, i. 104.', 'Sensory automatism—\n- Genius and hypnotism, relation to, i. 104.'),
    ('- Moral predisposing causes for, i. 229. automatisms, compared with', '- Moral predisposing causes for, i. 229.\n- Motor automatisms, compared with'),
    ('i. 263–9 649–50,', 'i. 263–9, 649–50,'),
    ('retains memory circumstance, 286–91', 'retains memory of circumstance, i. 286–91'),
    ('hallucination of, Ilo-ll;', 'hallucination of, ii. 110–11;'),
    ('“Suggestion” Hypnotique dans ses Rapports avec le Droit Civil et le Droit Criminel, “La,”', '“Suggestion Hypnotique dans ses Rapports avec le Droit Civil et le Droit Criminel, La,”'),
    ('“Suggestions - Therapie krankhaften Erscheinungen des Geschlechts-Lebens, Die,”', '“Suggestions-Therapie bei krankhaften Erscheinungen des Geschlechts-Lebens, Die,”'),
    ('I “Suggestions - Therapie bei—\n- Erscheinungen des Geschlechtssinnes, Die.” cited', '“Suggestions-Therapie bei krankhaften Erscheinungen des Geschlechtssinnes, Die,” cited'),
    ('hypnotic memory analogous to, i. 171–2; hyphypnotic influence', 'hypnotic memory analogous to, i. 171–2; hypnotic influence'),
    ('post-hypnotic sug_gestions', 'post-hypnotic suggestions'),
    ('-- Supraliminally” unapprehended', '-- Supraliminally unapprehended'),
    ('between hypno tiser and subject', 'between hypnotiser and subject'),
    ('classes.of derangements where sible, i. 458.', 'classes of derangements where possible, i. 458.'),
    ('as suggestion and selfsuggestion, i. 153.', 'as suggestion and self-suggestion, i. 153.'),
    ('(see also Self-suggestiontion)—', '(see also Self-suggestion)—'),
    ('Psycho-thrapie,”', 'Psycho-thérapie,”'),
    ('see ‘under Clairvosance.', 'see under Clairvoyance.'),
    ('produced-by selfsuggestion,', 'produced by self-suggestion,'),
    ('from temperaturesense,', 'from temperature-sense,'),
    ('Surin, Pere,', 'Surin, Père,'),
    ('from painsense, i. 65–6;hypnotic', 'from pain-sense, i. 65–6; hypnotic'),
    ('imperfect coordination of’inward with outward, i. 277, 281.', 'imperfect coordination of inward with outward, i. 277, 281.'),
    ('Angélique, Scur,', 'Angélique, Sœur,'),
    ('“Annales “Medico-Pyschologiques,”', '“Annales Médico-Psychologiques,”'),
    ('“Archives de Nevrologie,”', '“Archives de Névrologie,”'),
    ('Surg.-Maj. John, apparition', '—, Surg.-Maj. John, apparition'),
    ('Gazet-e, The,”', 'Gazette, The,”'),
    ('crystal-vision ported by', 'crystal-vision cases reported by'),
    ('Delbœuf,” Prof., dream of, i. 132; cases of patients of, i. 182, 470–1, 506; cited, ..i. 472, 514.', 'Delbœuf, Prof., dream of, i. 132; cases of patients of, i. 182, 470–1, 506; cited, i. 472, 514.'),
    ('knowledge of, dicated by', 'knowledge of state of, indicated by'),
    ('Double consciousness, Secondary sonality.', 'Double consciousness, see Secondary personality.'),
    ('Dramatic creation’, hysterical', 'Dramatic creation, hysterical'),
    ('Recriprocal, i. 417', 'Reciprocal, i. 417'),
    ('Du Porel, cited', 'Du Prel, cited'),
    ('et du bulisme,”', 'et du somnambulisme,”'),
    ('faculty following gested, i. 487.', 'faculty following on suggested, i. 487.'),
    ('Versuche mit Hypnotismus Geisterkranken', 'Versuche mit dem Hypnotismus bei Geisterkranken'),
    ('drawn from spirit cations,', 'drawn from spirit communications,'),
    ('“Hallucinations s Tělépathiques, Les,”', '“Hallucinations Télépathiques, Les,”'),
    ('443–4, 458 Community of sensation', '443–4, 458.\n- Community of sensation'),
    ('- Crimes committed under, for, i. 45, 198; question of, 513–17 illusions of- memory connectio: with, i. 646.', '- Crimes committed under, no evidence for, i. 45, 198; question of, 513–17; illusions of memory in connection with, i. 646.'),
    ('suggestibility Joped during_recovery', 'suggestibility developed during recovery'),
    ('reformatory force of, . 173', 'reformatory force of, i. 173'),
    ('see under Hyp- | notism.', 'see under Hypnotism.'),
    ('J. (Delbouf’s subject), i. 470, 472, 506.', 'J., (Delbœuf’s subject), i. 470, 472, 506.'),
    ('=, Mr. (Delbœuf’s patient)', '—, Mr. (Delbœuf’s patient)'),
    ('Self-adapting power’of', 'Self-adapting power of'),
    ('Ked, stimulation of faculty', 'Red, stimulation of faculty'),
    ('M. (Delbouf’s subject)', 'M. (Delbœuf’s subject)'),
    ('M’Guire, Katy, from, 215–17.', 'M’Guire, Katy, communications from, ii. 215–17.'),
    ('“Magnetisme Animal,”Le,” quoted, i. 329- | 330.', '“Magnetisme Animal, Le,” quoted, i. 329–30.'),
    ('allgemeine sprache, Der,”', 'allgemeine Weltsprache, Der,”'),
    ('Kev. G. W.', 'Rev. G. W.'),
    ('Mountain Tim,', 'Mountain Jim,'),
    ('Nascimento, Jose Custodio', 'Nascimento, José Custodio'),
    ('Newnham, Mrs.,”telepathic', 'Newnham, Mrs., telepathic'),
    ('653–6, 675. 700;', '653–6, 675–700;'),
    ('Read, Surg.-Genl. L, H., cited, i.', 'Read, Surg.-Genl. L. H., cited, i.'),
    ('“Recherches sur nambulisme,”', '“Recherches sur l’Homme dans le Somnambulisme,”'),
    ('(Lao Izu)', '(Lao Tzu)'),
    ('Divisibility of, theoretically, i. 484.', 'Divisibility of, theoretically possible, i. 484.'),
    ('Secondarypersonality starting', 'Secondary personality starting'),
    ('Kaigorodoff), munications to', 'Kaigorodoff), communications to'),
    ('I “Vesillo Spiritista,’', '“Vesillo Spiritista,”'),
    ('—, Dr. Hugh, hypnoticresults by,', '—, Dr. Hugh, hypnotic results obtained by,'),
    ('- Genius, of, i. 227. involving, stronger evidentially than those “involving tory, i. 254 note.', '- Genius, of, i. 227.\n- Hallucinations involving, stronger evidentially than those involving auditory, i. 254 note.'),
]

VOLUME = {"i": "i", "1": "i", "l": "i", "I": "i", "ii": "ii", "11": "ii", "il": "ii", "li": "ii",
          "II": "ii", "u": "ii", "n": "ii", "Il": "ii", "1i": "ii", "i1": "ii", "iI": "ii", "Ii": "ii", "ü": "ii"}
FIGURE = str.maketrans("oOlIiSgzZ", "001115922")
CYRILLIC = str.maketrans("іїоаеКТНМВСРХсрх", "iïoaeKTHMBCPXcpx")


def vision_lines(pdf, c, g, size):
    """Vision's lines of a column in page pixels: [x0, y0, x1, y1, text]; pieces of one printed line joined."""
    W, H = size
    left, width = (0, g) if c == 0 else (g, W - g)
    obs = []
    for row in (VISION / f"{pdf}-{c}.tsv").read_text(encoding="utf-8").splitlines():
        if not row.strip():
            continue
        box, t = row.split("\t", 1)
        x0, y0, x1, y1 = map(float, box.split())
        obs.append([left + x0 * width, y0 * H, left + x1 * width, y1 * H, t.strip()])
    obs.sort(key=lambda o: (o[1] + o[3]) / 2)
    lines = []
    for o in obs:
        mid, h = (o[1] + o[3]) / 2, o[3] - o[1]
        last = lines[-1] if lines else None
        if last and abs(mid - (last[1] + last[3]) / 2) < 0.45 * min(h, last[3] - last[1]) and \
                (o[0] >= last[2] - 5 or o[2] <= last[0] + 5):
            last[4] = last[4] + " " + o[4] if o[0] >= last[2] - 5 else o[4] + " " + last[4]
            last[0], last[1], last[2], last[3] = min(last[0], o[0]), min(last[1], o[1]), max(last[2], o[2]), \
                max(last[3], o[3])
        else:
            lines.append(o)
    return lines


def refs(t):
    """The references of a line, for comparing two readings: its volumes and figures."""
    return re.findall(r"(?<![\w’'])(?:ii?|\d+)(?![\w’'])", mend(t))


def mend(entry):
    """The references of an entry: its volumes and its figures."""
    def num(m):
        w = m.group(0)
        return w.translate(FIGURE) if any(ch.isdigit() for ch in w) else w
    entry = entry.translate(CYRILLIC).replace("ï", "ii")
    entry = re.sub(r"(?<![\w.])(i|1|l|I|ii|11|il|li|II|u|n|Il|1i|i1|iI|Ii|ü) ?\.(?= ?[0-9oOlIiSgzZ]*\d)",
                   lambda m: VOLUME[m.group(1)] + ".", entry)
    entry = re.sub(r"(?:(?<=[.,;–\-] )|^)[0-9oOlISgzZ]*\d[0-9oOlISgzZ]*(?=[,.;:\s–\-*]|$)", num, entry)
    entry = re.sub(r"(?<=\d)[–\-](?=[0-9oOlISgzZ]*\d)", "–", entry)
    entry = re.sub(r"(?<=–)[0-9oOlISgzZ]+(?=[,.;:\s*]|$)", num, entry)
    entry = re.sub(r"(?<=\d)\*$", ".", entry)               # a full stop read as a star
    entry = re.sub(r"(?<=\d)-$", "–", entry)                # a range broken at the line, or a full stop (main)
    entry = re.sub(r"\b(ii?)[.,]{1,2} ?(?=\d)", r"\1. ", entry)        # i, 235  i.76  i.. 439
    entry = re.sub(r"\s+([,.;])", r"\1", entry)
    entry = re.sub(r"(?<=\d)•$|(?<=\d)\.[-•]$|(?<=\d)\.\.$", ".", entry)     # a full stop read as a bullet
    entry = re.sub(r"\biiii\.|\bii\.\.", "ii.", entry)
    entry = re.sub(r"(?<=\d)°", "0", entry)                    # figures the readings take for signs
    entry = re.sub(r"(?<=\d)%", "7", entry)
    entry = re.sub(r"(?<=\d)L\b", "1", entry)
    entry = re.sub(r"(?<=\d)~(?=\d)", "–", entry)
    entry = re.sub(r"(?<=\d)>(?= )", ",", entry)
    entry = re.sub(r"(?<=\d),(?=\d)", ", ", entry)
    entry = re.sub(r",,", ",", entry)
    entry = re.sub(r", [.-](?=\s?\d)\s?", ", ", entry)
    entry = re.sub(r"\bseg\.", "seq.", entry)
    entry = re.sub(r",[,.](?= )", ",", entry)
    entry = re.sub(r"\bot(?=[,.]? )", "of", entry)
    entry = re.sub(r"\btor(?=[,.]? )", "for", entry)
    entry = re.sub(r",(ii?)\.", r", \1.", entry)
    entry = re.sub(r"\b(ii?)[:\-] (?=\d)", r"\1. ", entry)
    entry = re.sub(r"\bnote(\d)\b", r"note \1", entry)
    entry = re.sub(r"(?<![\w.])g(\d)", r"9\1", entry)
    return entry


def take_refs(t, other):
    """t with its references replaced, in order, by those of another reading, when both have as many."""
    pat = r"(?<![\w’'])(?:ii?|\d+)(?![\w’'])"
    a, b = mend(t), mend(other)
    ra, rb = re.findall(pat, a), re.findall(pat, b)
    if len(ra) != len(rb):
        return t
    it = iter(rb)
    return re.sub(pat, lambda m: next(it), a)


TEXT = ROOT / "proofreading" / "text-final.md"
VOCAB = {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ]+", TEXT.read_text(encoding="utf-8").replace("*", ""))}
VOCAB |= {"seq", "cited", "quoted", "note", "notes", "case", "cases", "see", "also", "under"}


def score(t):
    return sum(w.lower() in VOCAB for w in re.findall(r"[A-Za-zÀ-ÿ]{3,}", t))


def known(t, others):
    """A word that is not in the book, for which another reading has a close word that is: the other's word."""
    cands = {w for o in others for w in re.findall(r"[A-Za-zÀ-ÿ]+", o) if w.lower() in VOCAB}

    def one(m):
        w = m.group(0)
        if len(w) < 3 or w.lower() in VOCAB:
            return w
        near = difflib.get_close_matches(w, cands, n=1, cutoff=0.75)
        return near[0] if near else w
    return re.sub(r"[A-Za-zÀ-ÿ]+", one, t)


def bare(w):
    return unicodedata.normalize("NFD", w).encode("ascii", "ignore").decode()


def accents(t, others):
    """A word Vision gave an accent (Ścientifique, Cósinical) that no other reading has: the others' word."""
    seen = set(re.findall(r"[\w’']+", " ".join(others)))
    plain = {}
    for w in sorted(seen, key=lambda w: (w.lower() not in VOCAB, w.isascii(), w)):
        plain.setdefault(bare(w), w)              # the book's own spelling first, then accented, then in order

    def one(m):
        w = m.group(0)
        if w.isascii() or w in seen:
            return w
        return plain.get(bare(w), bare(w) if any(bare(w) in o for o in others) else w)
    return re.sub(r"[\w’']+", one, t)


def tidy(line):
    """What the readings add between the words: bars, specks read as marks, quotation marks that close nothing."""
    if line.startswith("<!--"):
        return line
    m = re.match(r"(-- |- |\+ )?", line)
    lead, t = m.group(0), line[m.end():]
    t = re.sub(r"\s?\|\s?", " ", t)
    t = re.sub(r"_", " ", t)
    t = t.translate(str.maketrans("іїІЇ", "iiII"))           # Cyrillic letters the readings put for i
    t = re.sub(r"(?<=\d) (?=\d)", ", ", t)                   # a comma lost between figures
    t = re.sub(r"(?<=\d)[•*]+(?=\W|$)", "", t)
    t = re.sub(r"(?<=\d)\.{2,}$", ".", t)
    t = re.sub(r"(?<=\d)$", ".", t) if re.search(r"\b(ii?)\. [\d–, ]+$", t) else t
    t = re.sub(r"\b(ii?) (?=\d)", r"\1. ", t)
    t = re.sub(r"\b(ii?)-(?=\d)", r"\1. ", t)
    t = re.sub(r"^[\[\]•«»→!¦#]+\s?(?=[“‘A-Za-z(—])", "", t)
    t = re.sub(r"^I[”’]?\s(?=[A-Z])", "", t)
    t = re.sub(r"\s?»", "”", t)
    t = re.sub(r"\b(of|the|and|in|on|a|to|des|de|la|le)[’'](?= )", r"\1", t)
    if re.match(r"[A-Z][^“”]*,”", t):
        t = "“" + t                               # a title whose opening mark was lost
    if t.startswith("“") and "”" not in t and re.search(r", (?=cited|quoted)", t):
        t = re.sub(r", (?=cited|quoted)", ",” ", t, count=1)     # and one whose closing mark was
    t = re.sub(r"(?<=[\s(])[#•]", "", t)
    t = re.sub(r",(?=[A-Za-z])", ", ", t)
    t = re.sub(r"(?<=[,;:]) ?[.,:;]+ ?(?=\S)", " ", t)
    t = re.sub(r"(?<=[;:])\.", "", t)
    t = re.sub(r"(?<= )\.(?=\d)", "", t)
    t = re.sub(r"\.\.(?=\d)", "", t)
    # quotation marks: a closing mark with no opening before it, an opening one never closed, are specks
    out, open_ = [], None
    for k, ch in enumerate(t):
        if ch == "“":
            if open_ is not None:
                out[open_] = ""
            open_ = len(out)
        elif ch == "”":
            if open_ is None:
                out.append("")
                continue
            open_ = None
        out.append(ch)
    if open_ is not None:
        out[open_] = ""
    t = "".join(out)
    t = re.sub(r"\s{2,}", " ", t).strip()
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    return lead + t


def quotes(t):
    t = re.sub(r'(^|[\s(—-])"\s?', r"\1“", t)
    t = re.sub(r'\s?"', "”", t)
    t = re.sub(r"(^|[\s(—])'\s?", r"\1‘", t)
    t = t.replace("'", "’")
    t = re.sub(r"^[-–—]{1,2}\s?,\s?", "—, ", t)        # the book's dash for the heading repeated
    t = re.sub(r"^[-–—]\s?(?=[A-Z])", "—, ", t)
    return t


LINES = ROOT / "proofreading" / "readings" / "index-lines"


def page_lines(pdf, flags):
    """The page's lines, column by column: (indent, text). The lines are those scripts/index_lines.py cut from each
    column, each read alone; the column's reading, the hOCR's words and the page's reading at the same height are
    the others. A line keeps its own reading when another agrees with its references; otherwise it takes the
    references two others agree on; otherwise it is listed to be read on the scan."""
    im = crops.page_image(pdf)
    W, H = im.size
    words = index_draft.hocr_words(pdf)
    g = index_draft.gutter(words)
    top = 1060 if pdf == 1652 else 0       # the heading, INDEX and By Miss E. M. Samson, above the columns
    out = []
    for c in (0, 1):
        rows = []
        for row in (LINES / f"{pdf}-{c}.tsv").read_text(encoding="utf-8").splitlines():
            ind, y, t = (row.split("\t") + [""])[:3]
            if float(y) < top:
                continue
            t = t.strip()
            ind = float(ind) if ind else None
            rows.append([ind, float(y), t])
        vl = [l for l in vision_lines(pdf, c, g, im.size) if l[1] > top]
        cw = [w for w in words if ((w[0][0] + w[0][2]) / 2 < g) == (c == 0) and w[0][1] > top]
        pv = []
        for row in (ROOT / "proofreading" / "readings" / "vision-boxes" / f"{pdf:04d}.tsv").read_text().splitlines():
            box, t = row.split("\t", 1)
            x0, y0, x1, y1 = map(float, box.split())
            if ((x0 + x1) / 2 * W < g) == (c == 0) and y0 * H > top:
                pv.append((x0 * W, y0 * H, x1 * W, y1 * H, t))

        def first_x(y, tol=17):
            xs = [b[0] for b, w in cw if abs((b[1] + b[3]) / 2 - y) < tol and not re.fullmatch(r"[|!I1l]", w)]
            return min(xs) if xs else None

        # where Vision read nothing on a line, its indent is taken from the other readings' left edge
        shift = sorted(first_x(y) - ind for ind, y, t in rows if ind is not None and t and first_x(y) is not None)
        shift = shift[len(shift) // 2] if shift else 0

        def at(y, tol=17):
            col = " ".join(l[4] for l in vl if abs((l[1] + l[3]) / 2 - y) < tol)
            hocr = " ".join(w for b, w in sorted(cw, key=lambda t: t[0][0]) if abs((b[1] + b[3]) / 2 - y) < tol)
            third = " ".join(t for x0, y0, x1, y1, t in sorted(pv) if abs((y0 + y1) / 2 - y) < tol)
            return col, hocr, third

        lines = []
        for ind, y, t in rows:
            col, hocr, third = at(y)
            if not (t or col or hocr or third):
                continue                                      # a blank band: no line there
            if ind is None:
                x = first_x(y)
                ind = (x - shift) if x is not None else 0
            if re.fullmatch(r"\d{3}|INDEX|\(?\d+\)?|[^\w]*", (t or col or hocr).strip()) and \
                    not re.search(r"[a-z]{3}", col + hocr):
                continue                                      # the page's number, its heading, a speck
            if y < 340 + top and re.fullmatch(r"(\d{3} )?[A-Z .)]{2,9}( \d{3})?|\d{3}|[)A-Z]{2,4}",
                                              (t or col or hocr).strip()):
                continue                                      # the running head, INDEX
            if re.fullmatch(r"\d [A-Z]{1,2}|VOL\.? [IVX1l]+\.?", (t or col or hocr).strip()):
                continue                                      # a gathering's signature at the page's foot
            if lines and t and t == lines[-1][2] and y - lines[-1][1] < 60:
                continue                                      # one line cut twice
            # the gutter's shadow, read as a bar before the line: dropped, and the line's indent taken from the
            # hOCR's first word after it
            bar = re.compile(r"^(?:[|!¦]\s?|I\s(?=[A-Z“‘—=-]))")
            if bar.match(t) or (not t and bar.match(col or hocr or "")):
                x = first_x(y)
                if x is not None:
                    ind = x - shift
            t, col, hocr, third = (bar.sub("", v) for v in (t, col, hocr, third))
            lines.append([ind, y, t, col, hocr, third])
        if not lines:
            continue
        def robust_left(vals):
            vals = sorted(vals)
            for v in vals:                         # the lowest indent that several lines share: a stray one is not
                if sum(abs(u - v) <= 15 for u in vals) >= max(4, 0.15 * len(vals)):
                    return v
            return vals[min(2, len(vals) - 1)]

        # the column's edge, a line down the column (the scan's skew leans it): fitted to the entries' indents
        a0, b0 = robust_left([l[0] for l in lines]), 0.0
        cont = [l[0] for l in lines if re.search(r"continued\.?$", l[2]) and l[0] > a0 - 130]
        low = [l for l in lines if abs(l[0] - a0) <= 15]
        above = [l for l in lines if 30 <= l[0] - a0 <= 75]
        if cont:
            a0 = min(cont)                         # a heading carried on from the page before is an entry
        elif len(above) >= 3 and sum(bool(re.match(r"[a-z0-9]|ii?\. ", l[2])) for l in above) >= 0.6 * len(above) \
                and sum(bool(re.match(r"[A-Z“‘]", l[2])) for l in low) >= 0.6 * len(low):
            a0 -= 95                                # the column is all one heading's sub-entries and their turnovers
        for _ in range(4):
            ent = [(l[1], l[0]) for l in lines if abs(l[0] - (a0 + b0 * l[1])) < 30]
            if len(ent) < 4:
                break
            my, mx = sum(y for y, _ in ent) / len(ent), sum(x for _, x in ent) / len(ent)
            var = sum((y - my) ** 2 for y, _ in ent)
            b0 = sum((y - my) * (x - mx) for y, x in ent) / var if var else 0.0
            b0 = max(-0.03, min(0.03, b0))
            a0 = mx - b0 * my

        def left_at(k):
            return a0 + b0 * lines[k][1]

        rel = [l[0] - left_at(k) for k, l in enumerate(lines)]
        for k, (ind, y, t, col, hocr, third) in enumerate(lines):
            r = rel[k]
            level = 0 if r < SUB else 100 if r < TURN else 150 if r < 168 else 200
            key = (pdf, c, t or f"@{int(y)}")
            others = [o for o in (col, hocr, third) if o]
            if key in LINE_FIXES:
                t = LINE_FIXES[key]
            elif key in NOT_LINES:
                continue
            elif not t:
                agree = [o for o in others if sum(refs(o) == refs(p) for p in others) >= 2]
                if agree:
                    t = agree[0]
                else:
                    flags.append((pdf, c, y, f"@{int(y)}", " / ".join(others)))
                    t = col or third or hocr
            elif any(refs(t) == refs(o) for o in others):
                pass                                          # two readings agree
            else:
                pairs = [o for o in others if sum(refs(o) == refs(p) for p in others) >= 2]
                if pairs and len(refs(t)) == len(refs(pairs[0])):
                    t = take_refs(t, pairs[0])
                elif pairs:
                    t = pairs[0]                              # the line misread: two others agree
                else:
                    flags.append((pdf, c, y, t, " / ".join(others)))
            if key not in LINE_FIXES:
                # a reading with the same references and more words of the book: the line read short
                mine = {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ]{3,}", t) if w.lower() in VOCAB}
                fuller = [o for o in others if refs(o) == refs(t) and score(o) > score(t) + 1 and
                          mine <= {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ]{3,}", o)}]
                if fuller:
                    t = max(fuller, key=score)
            t = known(accents(t, others), others)
            m = re.match(r"(?:[/|\[]\s*)?[—=–-]{1,2}\s*,?\s*(?=[A-Z“‘(])", t)
            if m:
                rest = t[m.end():]
                title = r"(?:Mr|Mrs|Miss|Dr|Prof|Rev|Sir|Lady|Lord|Col|Capt|Major|Mlle|Mme|Mdlle|Gen|Herr|Frau|Hon)\b"
                name = re.match(rf"(?:\(|{title}\.?\s?[^,]*[,(]|(?:(?:[A-Z][\w’'-]*\.?|[A-Z]\.|de|von|van)\s?)+,)",
                                rest)
                if name:
                    t, level = "—, " + rest, 0          # the name above, repeated: —, Sir Oliver
                else:
                    t, level = rest, 100               # a rule before a sub-entry, as under a name: —— Cited
            out.append((level, quotes(mend(t)), c, y))
    return out


WHERE = {}
UNKNOWN_AT = []
FLAGS = []
MISSED = []


def last_entry(out):
    """The line that began the entry being read: not a page marker, not a carried line."""
    return next((l for l in reversed(out) if not l.startswith(("<!--", "+ "))), "")


def main():
    out, flags = [], FLAGS
    flags.clear()
    MISSED.clear()
    UNKNOWN_AT.clear()
    for pdf in sorted(index_draft.INDEX_PAGES):
        out.append(f"<!-- Page {pdf} -->")
        first = True
        for ind, t, col, y in page_lines(pdf, flags):
            WHERE[t] = (pdf, col, y)
            prev = next((l for l in reversed(out) if not l.startswith("<!--")), "")
            if re.match(r"[a-z0-9]|ii?\. ", t):
                turn = True                         # no entry begins so: the line carries on the one before
            elif re.search(r"\d[-–]$", prev):
                turn = bool(re.match(r"\d", t))     # a range broken at the line, or a full stop misread
            elif prev.endswith(("-", "–")):
                turn = not re.match(r"[A-Z“‘]", t)
                #                                    a word broken, or a heading's dash
            elif re.search(r"(?:\d|note|seq)[,.]?$", prev) and re.match(r"[A-Z“‘]", t) and (
                    ind < TURN or (ind < 200 and last_entry(out).startswith("-- "))):
                turn = False                        # an entry's last figure, its full stop lost; a new entry
                k = len(out) - 1 - next(i for i, l in enumerate(reversed(out)) if not l.startswith("<!--"))
                out[k] = re.sub(r"[,.]?$", ".", out[k], count=1)
            elif re.search(r"[.:—•]$", prev):
                turn = False                        # every entry ends with a full stop, a heading with a dash
            elif ind >= SUB and re.match(r"[A-Z“‘]", t) and re.search(r"[A-Za-z]$", prev) and \
                    not prev.startswith(("- ", "+ ")) and len(prev) <= 30:
                turn = False                        # a heading whose dash the readings lost
                k = len(out) - 1 - next(i for i, l in enumerate(reversed(out)) if not l.startswith("<!--"))
                out[k] = out[k] + "—"
            else:
                turn = bool(prev)
            if turn and len(out) > 1:
                if first:
                    out.append("+ " + t)
                elif re.search(r"\d–$", out[-1]) and re.match(r"\d", t):
                    out[-1] = out[-1] + t                   # 447–/457
                elif out[-1].endswith("-") and not out[-1].endswith(" -"):
                    out[-1] = out[-1][:-1] + t
                else:
                    out[-1] = out[-1] + " " + t
                first = False
                continue
            first = False
            under = None                            # a sub-entry with a dash heads sub-sub-entries
            for l in reversed(out):
                if l.startswith("<!--"):
                    continue
                if l.startswith("-- "):
                    under = True
                    break
                if l.startswith("- "):
                    under = l.endswith("—") or l.endswith("-")
                    break
                if not l.startswith("+ "):
                    break
            if ind >= TURN and under:
                out.append("-- " + t)
            else:
                out.append(("- " if ind >= SUB else "") + t)
    for k in range(len(out) - 1):              # a heading with sub-entries ends in a dash, read as a hyphen
        if re.search(r"[A-Za-z)]\s?[-–]$", out[k]) and out[k + 1].startswith(("- ", "-- ")):
            out[k] = out[k][:-1].rstrip() + "—"
    out = [re.sub(r"(?<=\d)–$", ".", l) for l in out]          # a full stop read as a hyphen
    text = "\n".join(out)
    later = []
    for old, new in ENTRY_FIXES:
        n = text.count(old)
        if n == 0 and new in text:
            continue                                  # the readings now give it right
        if n != 1:
            later.append((old, new))
            continue
        text = text.replace(old, new)
    out = [tidy(l) for l in text.split("\n")]
    text = "\n".join(out)
    for old, new in later:                            # a fix written against the tidied line
        n = text.count(old)
        if n == 0 and new in text:
            continue
        if n != 1:
            MISSED.append(f"{old!r} found {n} times")
            continue
        text = text.replace(old, new)
    out = text.split("\n")
    page, unknown = None, []
    for line in out:
        m = re.match(r"<!-- Page (\d+)", line)
        if m:
            page = int(m.group(1))
            continue
        ws = [w for w in re.findall(r"[A-Za-zÀ-ÿœæŒÆ]{3,}", re.sub(r"[’']s\b", "", line))
              if w.lower() not in VOCAB]
        if ws:
            unknown.append((page, line, ws))
            UNKNOWN_AT.append((line, ws))
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    CHECK.write_text("# Index lines to read on the scan\n\nBy scripts/index_build.py: the two readings differ in the "
                     "line's references, or Vision missed it. Record the line as printed in LINE_FIXES.\n\n"
                     "| PDF | col | y | Vision | hOCR |\n|---|---|---|---|---|\n" +
                     "".join(f"| {p} | {c} | {int(y)} | `{t}` | `{h}` |\n" for p, c, y, t, h in flags) +
                     "\n## Words in the index that are not in the book\n\n| PDF | entry | words |\n|---|---|---|\n" +
                     "".join(f"| {p} | `{l}` | {', '.join(ws)} |\n" for p, l, ws in unknown) +
                     "\n## ENTRY_FIXES that no longer apply\n\n" + "".join(f"- {m}\n" for m in MISSED), encoding="utf-8")
    print(OUT.relative_to(ROOT), sum(1 for l in out if not l.startswith("<!--")), "entries;", len(flags),
          "lines to check;", len(unknown), "entries with words not in the book;", len(MISSED), "fixes missed")


if __name__ == "__main__":
    main()
