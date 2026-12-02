"""Check schedules/*.tsv against NLM's 2016 PDF schedules, number by number.

Usage (from the repository root; needs pdftotext from poppler-utils):
    python3 -I scripts/check_pdf2016.py raw/2016/classschedules_2016.pdf

Prints every difference as a tab-separated line and exits with 1 if there is any.
Use it for the 2016 base only: the PDF is the 2016 edition.

What is checked:
- every class number in the data is in the PDF, and every class number in the
  PDF is in the data;
- the caption, the Cutter instruction and Table G read together are exactly
  the caption line of the PDF, which ends there;
- the usage line and each note paragraph appear in the text under that number;
- nothing is left under a number (or at the start of a schedule) that is not in
  the data;
- range headers, subheadings and their notes appear in the text of the schedule.

Assumptions about the text that `pdftotext -layout` gives for this PDF:
- A class number starts a line (column 0), alone or in brackets, followed by two
  or more spaces and the caption. Everything up to the next such line belongs
  to that number (rest of the caption, usage line, notes, and any headers that
  follow).
- A line holding only the schedule letters, far indented, starts a schedule.
- "S-<n>", "National Library of Medicine Classification 2016" and "Schedule"
  lines are page furniture.
- The 19th Century Schedule at the end is out of scope.
"""
import csv
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = r"(?:Q[S-Z]|W[A-Z]?)"
NUM = re.compile(r"\[?(" + SC + r" ?\d+[A-Z]?(?:\.\d+)?(?:\.[A-Z]\d+|\.A-Z)?(?:-\d+(?:\.\d+)?)?)\]?\s{2,}(\S.*)$")
SCHED = re.compile(r"\s{20,}(" + SC + r")\s*")
DECOR = re.compile(r"\s*(National Library of Medicine Classification 2016|Schedule|S-\d+)\s*")
USAGE_2016 = "(Used for both monographs and serials)"


def norm(s):
    return re.sub(r"\s+", " ", s.replace("•", " ")).strip()


def pdf_text(path):
    if path.endswith(".pdf"):
        return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    return open(path, encoding="utf-8").read()


def pdf_blocks(path):
    text = pdf_text(path).replace("\f", "\n")
    cut = text.find("19th Century Schedule\n")
    if cut > 0:
        text = text[:cut]
    blocks, order, cur = {}, [], None
    for line in text.split("\n"):
        if DECOR.fullmatch(line):
            continue
        if SCHED.fullmatch(line):
            cur = "@" + SCHED.fullmatch(line).group(1)
            blocks[cur] = []
            order.append(cur)
            continue
        m = NUM.match(line)
        if m:
            cur = m.group(1)
            if cur in blocks:
                cur += "#dup"
            blocks[cur] = [m.group(2)]
            order.append(cur)
        elif cur is not None:
            blocks[cur].append(line)
    blocks = {k: norm(" ".join(v)) for k, v in blocks.items()}
    whole, cur_sc = {}, None
    for k in order:
        if k.startswith("@"):
            cur_sc = k[1:]
            whole[cur_sc] = []
        if cur_sc:
            whole[cur_sc].append(blocks[k])
    return blocks, order, {k: " ".join(v) for k, v in whole.items()}


def letters(s):
    return re.search(r"[A-Za-z]{3,}", s) is not None


def main(pdf):
    blocks, order, whole = pdf_blocks(pdf)
    problems, seen = [], set()
    for f in sorted(glob.glob(os.path.join(ROOT, "schedules", "*.tsv"))):
        sc = os.path.basename(f)[:-4]
        rows = list(csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"))
        headings = [r["content"] for r in rows if r["element"].split(".")[0] in ("range", "subheading")]
        heading_notes = [r["content"] for r in rows if r["element"].startswith(("range.", "subheading.", "schedule."))]

        hb = blocks.get("@" + sc)
        if hb is None:
            problems.append((sc, sc, "schedule", "schedule not found in the PDF", "", ""))
        else:
            rest = hb
            for r in rows:
                if r["element"].startswith("schedule"):
                    if r["content"] in rest:
                        rest = rest.replace(r["content"], " ", 1)
                    else:
                        problems.append((sc, r["number"], r["element"], "schedule header text differs", r["content"], ""))
            for h in sorted(headings, key=len, reverse=True):
                rest = rest.replace(h, " ")
            rest = norm(re.sub(r"\b" + SC + r" ?\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)?", " ", rest))
            if letters(rest):
                problems.append((sc, sc, "-", "text at the start of the schedule not in the data", "", rest[:300]))

        for r in rows:
            if r["element"].split(".")[0] in ("range", "subheading") and r["content"] not in whole.get(sc, ""):
                problems.append((sc, r["number"], r["element"], "header or header note not in the PDF", r["content"], ""))

        by = {}
        for r in rows:
            by.setdefault(r["number"], {})[r["element"]] = r["content"]
        for n, els in by.items():
            if "caption" not in els:
                continue
            seen.add(n)
            b = blocks.get(n)
            if b is None:
                problems.append((sc, n, "caption", "number not in the PDF", els["caption"], ""))
                continue
            head = els["caption"]
            if "cutter" in els:
                head += " " + els["cutter"]
            if "table_g" in els:
                head += f" ({els['table_g']})"
            if not b.startswith(head) or re.match(r"[^ ]", b[len(head):len(head) + 1] or " "):
                problems.append((sc, n, "caption", "caption differs", head, b[: len(head) + 40]))
            rest = b[len(head):] if b.startswith(head) else b
            if "usage" in els:
                if USAGE_2016 in rest:
                    rest = rest.replace(USAGE_2016, " ", 1)
                else:
                    problems.append((sc, n, "usage", "no usage line in the PDF", USAGE_2016, rest[:80]))
            elif USAGE_2016 in rest[:len(USAGE_2016) + 2]:
                problems.append((sc, n, "usage", "usage line in the PDF but not in the data", "", USAGE_2016))
            for e, v in els.items():
                if e.startswith("note"):
                    if v in rest:
                        rest = rest.replace(v, " ", 1)
                    else:
                        problems.append((sc, n, e, "note differs", v, rest[: len(v) + 40]))
            for h in sorted(headings + heading_notes, key=len, reverse=True):
                rest = rest.replace(h, " ")
            rest = norm(rest)
            if letters(rest):
                problems.append((sc, n, "-", "text in the PDF not in the data", "", rest[:200]))
    for k in order:
        if not k.startswith("@") and not k.endswith("#dup") and k not in seen:
            problems.append(("", k, "caption", "number in the PDF not in the data", "", blocks[k][:120]))
    w = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    w.writerow(["schedule", "number", "element", "problem", "data", "pdf"])
    w.writerows(problems)
    print(f"{len(problems)} differences; {len(seen)} class numbers checked", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
