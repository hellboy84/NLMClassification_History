# NLM Classification History

The English text of the NLM Classification schedules, one git commit per
edition, so that any two editions can be compared row by row.

Unofficial. Not affiliated with or endorsed by the U.S. National Library of
Medicine. The authoritative NLM Classification is at
<https://classification.nlm.nih.gov/>.

## Editions

| tag | edition | published | state |
|---|---|---|---|
| `2016-base` | 2016 edition | 2016-05-03 | in the repository |
| `2026-winter` | 2026 Winter Edition | 2026-01-21 | planned |

The editions in between are listed in `editions.tsv`. They will be added only
from complete snapshots of all schedules.

## Comparing two editions

On GitHub: `https://github.com/hellboy84/NLMClassification_History/compare/2016-base..2026-winter`
(two dots: the direct difference between the two tags).

In a clone:

```
git diff 2016-base 2026-winter --stat                       # which schedules changed
git diff 2016-base 2026-winter -- schedules/WA.tsv          # one schedule
git diff 2016-base 2026-winter --word-diff -- schedules/WA.tsv   # changed words only
git log -p -- schedules/WA.tsv                              # every change to WA, edition by edition
```

## Data

`schedules/<code>.tsv`, one file per schedule (QS–QZ, W–WZ): UTF-8,
tab-separated, with the columns `number`, `element` and `en`. `number` and
`element` together identify a row; rows follow the order of the schedule.

| element | what |
|---|---|
| `schedule`, `schedule.note1` … | schedule name and its notes |
| `range`, `range.note1` … | range header (number: the range, as in the outline) and its notes |
| `subheading`, `subheading.note1` … | heading without a number (number: the range of the numbers under it) |
| `caption` | caption of a class number |
| `cutter` | "(Cutter from …)" instruction |
| `table_g` | `Table G` or `Not Table G` |
| `usage` | `Monographs and Serials` |
| `note1` … | note paragraphs |

The files open in any spreadsheet program and in R, Python or DuckDB as they
are; no field contains a tab, a line break or a double quote.

## Sources and modifications

- 2016 edition: the text of NLM's 2016 PDF schedules ("2016 National Library
  of Medicine Classification Schedule", 2016-05-23). The division into rows and
  note paragraphs follows the workbooks made for the 2016 Japanese translation;
  every row was checked against the PDF, and where the workbooks differed the
  PDF text was used (`sources/2016/corrections.tsv`).
- Later editions: the schedule pages of the NLM Classification website.

Modifications made to NLM's data:

- "(Table G)", "(Not Table G)" and "(Cutter from …)" at the end of a caption are
  stored in rows of their own; Table G and the usage line "(Used for both
  monographs and serials)" / "(Monographs and Serials)" are stored as the
  fixed values `Table G`, `Not Table G` and `Monographs and Serials`.
- Line breaks inside a caption or note are replaced by a space; bullets at the
  start of a note and repeated spaces are removed.
- Unused numbers are written without brackets in the `number` column.

Courtesy of the U.S. National Library of Medicine.

## 日本語での概要

NLM分類法（NLMC）の本表の英文を、版ごとに1コミットで記録しています。2016年版と2026年冬版から始め、任意の2つの版を行単位で比べられるようにするのが目的です。2016年版の英文はNLMが出した2016年版のPDFを正とし、2016年の翻訳作業用Excelは行と段落の分け方だけに使いました。日本語訳は入れていません。
