# CLAUDE.md

Working notes for Claude Code.

## What this repository is

The English text of the NLM Classification (NLMC) schedules under git, one
commit per edition, so that any two editions can be compared.

- English only. This repository never contains the Japanese translation, nor
  anything else that could not be published. It is private for now, but it is
  kept so that it can be made public later without rewriting its history.
- Scope: the 35 schedules (QS–QZ, W–WZ). Not the index, Table G or the 19th
  Century Schedule.
- Main line: the 2016 edition (`2016-base`) and then the current edition,
  2026 Winter (`2026-winter`). Editions in between are added only from a
  complete snapshot of all schedules (see "Adding an edition in between").
- Unofficial. Not affiliated with or endorsed by the U.S. National Library of
  Medicine (NLM). The authoritative source is <https://classification.nlm.nih.gov/>.

## Layout

```
schedules/<code>.tsv          one file per schedule (QS.tsv ... WZ.tsv, W.tsv): the data
editions.tsv                  one row per edition: tag, name, publication date, state, sources
sources/2016/corrections.tsv  where the 2016 workbook differs from NLM's 2016 PDF, and the PDF text used
sources/2016/structure.tsv    structural fixes made while reading the workbooks (generated)
sources/2016/characters.tsv   characters tidied in the workbook English (generated)
scripts/                      build and checks (Python)
raw/                          original inputs; git-ignored, never committed
```

`raw/2016/xlsx/` holds the 35 workbooks, `raw/2016/classschedules_2016.pdf` the
PDF. Pages fetched from NLM go to `raw/nlm/<retrieved-date>/`.

## Data format: `schedules/<code>.tsv`

UTF-8, tab-separated, LF line endings, one header row `number element level content`. No
tabs, line breaks or double quotes inside a field. GitHub shows the file as a
searchable table; keep it readable as one.

`number` + `element` identifies a row and is unique within the file. Rows
follow the order of the schedule as NLM presents it. Do not sort.

`content` is the text (or fixed value) of the row. `level` is the indentation
of a `caption` or `subheading` row as NLM shows it: 1 for an entry directly
under a range header, 2 for one indented under it, and so on. It is empty on
every other row. It is the only record of the hierarchy: class numbers do not
show it (a decimal is often a sibling inserted between two numbers).

| element | what | `number` |
|---|---|---|
| `schedule` | schedule name | the schedule letters (`QS`) |
| `schedule.note1` … | notes at the head of the schedule | the schedule letters |
| `range` | range header | its range (`QS 1-132`); see "Range header keys" |
| `range.note1` … | notes under a range header | its range |
| `subheading` | heading without a number | range of the numbers directly under it (`QS 5-7`) |
| `subheading.note1` … | notes under such a heading | the same |
| `caption` | caption of a class number | the class number |
| `cutter` | "(Cutter from …)" at the end of the caption | the class number |
| `table_g` | `Table G` or `Not Table G` | the class number |
| `usage` | `Monographs and Serials` or `Serials and serial analytics only` | the class number |
| `note1` … | note paragraphs of a class number | the class number |

Rules:

- English text is stored as NLM shows it in that edition, NLM's own slips
  included (for example "Classify directories in WF 22; Classify …",
  "Monitoring(General)"). The exceptions are listed below; add a rule here
  before using a new one.
- `table_g` and `usage` hold fixed values, not the displayed wording. The 2016
  edition writes "(Table G)" and "(Used for both monographs and serials)"; the
  current site writes "(Table-G)" and "(Monographs and Serials)". Storing the
  fixed value keeps a change of notation from showing up as a change in
  hundreds of rows.
- `cutter` and `table_g` are split off the caption because the current site
  shows them on lines of their own under the caption.
- Class numbers are written as in NLM's PDF schedules and in the notes:
  `W1` … `W9` without a space, everything else with one (`W 3.5`, `W 4A`,
  `QS 1`). The current site's number cells show `W 1` … `W 9`; the parser
  writes them `W1` … `W9`. An unused number is written without brackets
  (`QS 32`), with the caption `[This number not used]`.
- One row per note paragraph, so that a change in one paragraph shows in one
  row.
- Lines with no number of their own under a class number (the table of
  closing dates under WZ 270) are further notes of that number.
- `level` follows the source: in 2016 the column of the workbook holding the
  English (B = 1 … H = 7, subheadings included), in later editions the
  indentation class of the caption on the site (`""` = 1, `ml-3` = 2 …
  `ml-11` = 6). The site has no subheadings, so a caption that was under a
  2016 subheading is usually one level higher later.

### Range header keys

NLM published range numbers only in the outline of the older schedules. The
current site shows none (the Outline page lists the schedules only), so a
range header's key is decided as follows:

- 2016: the range of the schedule outline (`QS 1-132`).
- Later editions (`scripts/parse_nlm.py`): a header whose text is the same as
  a range header of the previous edition (ignoring case, spacing and
  punctuation) keeps that key, if the class numbers directly under it lie
  inside that range. Otherwise the key is derived from the integer parts of
  the first and last class numbers directly under it (`WA 670-674`).
- Each decision is listed in `sources/<tag>/ranges.tsv`. A changed key shows
  in a diff as one range row removed and one added, with the same or a new
  text.

## The 2016 base

Built by `scripts/build_2016.py` from two sources:

1. The 2016 translation workbooks (one per schedule, English and Japanese
   columns; only the English is read). They give the rows, their order, range
   headers, subheadings and note paragraphs.
2. NLM's 2016 PDF schedules ("2016 National Library of Medicine
   Classification Schedule", created 2016-05-23, 199 pages). It gives the text.

`scripts/check_pdf2016.py` compares the result with the PDF number by number,
in both directions. Against the PDF, the workbooks had 39 rows with different
text and one note that is not in the PDF, and lacked 2 class numbers, one note
and three "(Table G)". `sources/2016/corrections.tsv` (actions `set`, `level`,
`delete`, `add`) sets all of these to the PDF. After the corrections the check
reports no difference.
The levels were compared with the indentation of neighbouring numbers in the
PDF (`pdftotext -layout`, not part of the check): 6 workbook levels differ from
the PDF (QU 22.1, WG 22.1, WU 19.1, WV 19.1, WB 55.F3, WB 55.U5) and are set
to it by `level` lines in corrections.tsv.
In 12 places a note paragraph of the PDF had been pasted into the workbook
with its line breaks (W2, WB 18.2 ...); the build joins a paragraph that does
not end a sentence with a following one that starts with a lower-case letter
or a digit (logged in `sources/2016/structure.tsv`). The PDF check cannot see
paragraph breaks; these were found by comparing with the 2026 Winter pages.
Many of the differences are older or edited wording that is neither in the
2016 PDF nor in NLM's 2015 HTML (for example "Stress, Physiological" for
"Physiological stress").

Also checked against NLM's cumulative lists (retrieved 2026-11-30): of the
numbers added from the 2017 Winter Edition on, only QW 521 (unused in 2016) and
QS 516.1 are present. QS 516.1 is dated 2018 Summer in the cumulative list but
is announced as a 2016 addition in the 2016 Tech Bulletin; the 2018 Summer
addition is QS 523.1, which is absent. All numbers canceled from 2017 on are
present as numbers in use.

Counts: 35 schedules, 7,535 rows, 4,212 class numbers (107 unused), 332 range
headers, 135 subheadings.

## The 2026 Winter Edition

- Source: the 35 schedule pages of <https://classification.nlm.nih.gov/>,
  retrieved by the owner on 2026-11-30 with `scripts/fetch_nlm.py`; every
  page names the 2026 Winter Edition. `sources/2026-winter/manifest.tsv`
  lists the pages with their SHA-256.
- Parsed by `scripts/parse_nlm.py`.
- Counts: 8,395 rows, 4,876 class numbers (328 unused), 323 range headers, no
  headings without a number (the site has none; the 2016 subheadings are now
  part of the captions under them, e.g. "Collected works by several authors").
- Checked against NLM's cumulative lists as saved with the pages: all 4,212
  numbers of 2016 are still there; the 664 numbers new since 2016 are all on
  the list of numbers added from 2017 on, except QS 523.1 (dated 2016 in that
  list, see above), WX 30, WX 30.1 and WX 31 (listed as "WX 30-31") and W 600
  (a 19th-century-only number now shown in W). Every number canceled from 2017
  on is shown as unused; WC 900 is shown as unused but is not on the canceled
  list.
- Range header keys: 163 kept from 2016, 160 derived (34 of them for a header
  whose text is unchanged but whose numbers now go beyond the 2016 range).

If the workbooks or the PDF are rebuilt or re-read, both checks must again
report no difference before the result is committed.

## Editions and history

The history is the point of this repository.

- One edition = one commit, tagged with the edition tag (`2016-base`,
  `2026-winter`, …). An edition commit changes `schedules/` only. Scripts,
  documentation and `editions.tsv` go in separate commits.
- Edition commits carry the edition's publication date as both author and
  committer date, at noon UTC:
  `GIT_AUTHOR_DATE=2026-01-21T12:00:00Z GIT_COMMITTER_DATE=2026-01-21T12:00:00Z`.
  `Published` is the date the Tech Bulletin gives for the update, or else its
  posted date. Other commits use the real time.
- Commit messages follow Conventional Commits: `data(en): 2026 Winter Edition`,
  `feat(scripts): …`, `fix(scripts): …`, `docs: …`.
- Edition commits end with trailers:

```
Edition: 2026 Winter
Published: 2026-01-21
Change-Type: mesh
Source: https://classification.nlm.nih.gov/schedules/
Retrieved: 2026-12-01
Tech-Bulletin: https://www.nlm.nih.gov/pubs/techbull/jf26/jf26_NLM_Classification_2026_WinterEd.html
```

  `Change-Type` is `annual` (up to 2016), `mesh` (winter editions) or
  `review` (summer editions).
- Never rewrite `main` or move an edition tag once the owner has shared the
  repository with anyone. Until then, ask the owner first.

### Adding an edition in between

An edition between two on `main` may be added only from a complete snapshot of
all 35 schedules for that edition (archived copies of every schedule page, or
NLM's PDF schedules, published up to the 2019 data). Never from partial
evidence such as the cumulative lists. It goes on a side line, so `main` is
not rewritten:

```
git switch --detach <previous edition tag on main or side line>
# replace schedules/ with the edition's rows, run the checks
GIT_AUTHOR_DATE=... GIT_COMMITTER_DATE=... git commit -m "data(en): 2021 Winter Edition" ...
git tag 2021-winter
git branch editions/2021-winter      # optional, to find it on GitHub
```

Add the trailer `Added: <date>` and record the edition in `editions.tsv` with
`state` `side`. `git diff 2016-base 2021-winter` and `git diff 2021-winter
2026-winter` then work as for any two tags.

## Fetching from NLM

- NLMC offers no bulk download. The schedule pages are
  `https://classification.nlm.nih.gov/schedules/<code>`. The site shows no
  range numbers (see "Range header keys").
- Be polite: at most one request every 5 seconds, a descriptive User-Agent
  with a contact address the owner provides, and reuse the saved copy in
  `raw/` instead of fetching the same page twice on the same day.
- Look at the saved HTML before writing or changing a parser. Write the
  parser's assumptions in comments, so a change in NLM's pages shows up as a
  clear failure, not as silently wrong data.
- `scripts/fetch_nlm.py` downloads the 35 schedule pages, the Outline and
  the lists of added and canceled numbers to `raw/nlm/<date>/`, with a
  `manifest.tsv` (URL, status, size, SHA-256, time, edition on the page). The
  cloud session cannot reach the NLM site; the owner runs the script on their
  own computer and makes `raw/nlm/<date>/` available to the session.
- The contact in the User-Agent comes only from the environment variable
  `NLMC_CONTACT`, set by the owner when running the script. Never write an
  e-mail address into the repository.
- `scripts/parse_nlm.py` turns the saved pages into `schedules/`; its
  docstring lists the assumptions it makes about the pages.

## Checks

- `python3 -I scripts/check.py` before every data commit (format, unique
  keys, element order, fixed values).
- `python3 -I scripts/check_pdf2016.py raw/2016/classschedules_2016.pdf` for
  any change to the 2016 base.
- For a new edition: compare its class numbers with NLM's cumulative lists of
  added and canceled numbers. If they do not match, stop and find out why
  before committing.

## Working rules

- Python 3.11 or later, standard library only; `openpyxl` (for the 2016
  workbooks) is the one dependency, and `pdftotext` (poppler) for the PDF
  check.
- Never commit anything under `raw/`.
- Never add Japanese text, or text from any source other than NLM's
  publications.
- Ask the owner before changing the repository's visibility, enabling GitHub
  Pages, adding collaborators or a LICENSE file, rewriting pushed history,
  force pushing, or creating releases or tags other than edition tags.
- If a source cannot be fetched or does not pass the checks, stop and report
  instead of guessing.

## Rights and credit

- NLM Classification data is a work of the U.S. Government. It is not
  protected by copyright in the United States, but may be protected outside
  it. NLM asks to be credited ("Courtesy of the U.S. National Library of
  Medicine"). Its former terms for NLMC data also asked to state the edition
  and to say when the data has been modified, with a description of the
  modification. The README does both; keep it up to date.
