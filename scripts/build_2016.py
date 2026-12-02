"""Build the 2016 base (schedules/*.tsv) from the 2016 translation workbooks.

The workbooks (one per schedule, made for the 2016 Japanese translation) give
the structure: the order of the rows, range headers, subheadings and the
paragraphs of the notes. Only their English columns are read. Their English
text was then checked number by number against NLM's own 2016 PDF schedules
(scripts/check_pdf2016.py), and every place where it differs from the PDF is
corrected to the PDF text by sources/2016/corrections.tsv.

Usage (from the repository root):
    python3 -I scripts/build_2016.py raw/2016/xlsx

Writes:
    schedules/<schedule>.tsv         number, element, level, content
    sources/2016/structure.tsv       structural fixes made while reading the workbooks
    sources/2016/characters.tsv      characters tidied in the English text (before/after)

Assumptions about the workbooks (stop and look if one of them fails):
- One sheet, named after the schedule (QS ... WZ, W).
- Column A: the class number, or a marker: 分類 (header row), ■中見出■ (range
  header), ○小見出○ (subheading without a number). Columns B-H: the English
  caption, the column giving the indentation level. Column I: English notes,
  one paragraph per line. Columns J-Q are Japanese and are never read.
- One cell holds the schedule outline (the ranges, one per line, indented);
  it is the only place where range numbers appear.
"""
import difflib
import glob
import os
import re
import sys
import unicodedata
import warnings

import openpyxl

warnings.filterwarnings("ignore")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USAGE_2016 = "(Used for both monographs and serials)"
USAGE = "Monographs and Serials"   # stored value; the current site shows "(Monographs and Serials)"
TABLE_G = re.compile(r"\s*\(\s*(Not\s+)?Table[\s-]*G\s*\)$")
CUTTER = re.compile(r"\s*(\(Cutter [^()]*\))$")
WS = " \t\xa0　"
BULLETS = "•·"
CHARLOG = []  # (schedule, where, before, after, what)


def cell(v):
    return "" if v is None else str(v)


def tidy(s, sc="", where=""):
    """Remove characters that came in while the workbook was typed or pasted.
    NLM's wording is never changed here."""
    before = s
    what = []
    t = unicodedata.normalize("NFKC", s)  # full-width brackets, letters and periods, NBSP, ideographic space
    if t != s:
        what.append("full-width or no-break characters to ASCII")
    u = re.sub(r" {2,}", " ", t).strip()
    if u != t.strip():
        what.append("repeated spaces to one")
    if u[:1] in BULLETS:
        u = u[1:].strip()
        what.append("leading bullet removed")
    if what and sc:
        CHARLOG.append((sc, where, before, u, "; ".join(what)))
    return u


def flat(s):
    return re.sub(r"[\s\xa0　]*\n[\s\xa0　]*", " ", s).strip(WS)


def paras(s):
    return [p.strip(WS) for p in cell(s).split("\n") if p.strip(WS)]


def split_caption(text):
    """Move "(Cutter ...)" and "(Table G)" / "(Not Table G)" at the end of a
    caption to rows of their own: the current site shows them on separate
    lines under the caption."""
    extra = []
    m = TABLE_G.search(text)
    if m:
        extra.append(("table_g", "Not Table G" if m.group(1) else "Table G"))
        text = text[: m.start()]
    m = CUTTER.search(text)
    if m:
        extra.insert(0, ("cutter", m.group(1)))
        text = text[: m.start()]
    return text.strip(), extra


def nlm_number(sc, n):
    """NLM writes W1 ... W9 without a space (but W 3.5, W 4A with one)."""
    if sc == "W" and re.fullmatch(r"W \d", n):
        return n.replace(" ", "")
    return n


def suffix(sc, n):
    return n[len(sc):].strip()


def mkey(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKC", s).lower())


def first_text(vals):
    for i, v in enumerate(vals, 1):
        if v not in (None, ""):
            return i, str(v)
    return None, ""


def num_value(sc, n):
    m = re.match(re.escape(sc) + r" ?(\d+(?:\.\d+)?)", n)
    return float(m.group(1)) if m else None


def parse_outline(sc, text, issues):
    """The outline cell -> [(range, level, English)]. Splits a line holding two ranges."""
    entries = []
    for line in text.split("\n"):
        if not line.strip(WS):
            continue
        indent = len(line) - len(line.lstrip(WS))
        body = re.sub(r"[\xa0　 ]+", " ", line.strip(WS))
        parts = re.split(r"(?<=\S) (?=" + re.escape(sc) + r" \d)", body)
        if len(parts) > 1:
            issues.append((sc, "outline", body, "two ranges on one line of the outline; split"))
        for p in parts:
            m = re.match(re.escape(sc) + r" ([\d.]+(?:-[\d.]+)?) (.*)", p)
            if not m:
                issues.append((sc, "outline", p, "outline line not understood"))
                continue
            entries.append(dict(rng=f"{sc} {m.group(1)}", lv=1 + indent // 4, en=m.group(2).strip(WS)))
    return entries


def read_workbook(path):
    ws = openpyxl.load_workbook(path).worksheets[0]
    sc = ws.title.strip()
    issues = []
    outline, items = None, []
    for i, r in enumerate(ws.iter_rows(values_only=True), 1):
        a = cell(r[0]).strip(WS)
        lv, en = first_text(r[1:8])
        en_note = paras(r[8])
        if a == "分類" or (not a and not en and not en_note and not any(r[9:17])):
            continue
        if outline is None and "\n" in en and re.match(r"[\s\xa0]*" + re.escape(sc) + r" [\d.]+", en):
            outline = parse_outline(sc, en, issues)
            if a:
                shown = {"■中見出■": "(range header marker)", "○小見出○": "(subheading marker)"}.get(a, a)
                issues.append((sc, f"row {i}", shown, "value in column A of the outline row; ignored"))
            continue
        if a == sc and any(x["kind"] == "schedule" for x in items):
            issues.append((sc, f"row {i}", flat(en), "second row marked with the schedule letters; read as a range header"))
            items.append(dict(kind="range", key=None, lv=None, en=flat(en), notes=en_note, row=i))
        elif a == sc:
            items.append(dict(kind="schedule", key=sc, lv=0, en=flat(en), notes=en_note, row=i))
        elif a == "■中見出■":
            items.append(dict(kind="range", key=None, lv=None, en=flat(en), notes=en_note, row=i))
        elif a == "○小見出○":
            items.append(dict(kind="subheading", key=None, lv=lv, en=flat(en), notes=en_note, row=i))
        else:
            key = unicodedata.normalize("NFKC", a)
            if key != a:
                issues.append((sc, f"row {i}", a, f"full-width character in the number; read as {key}"))
            m = re.fullmatch(r"\[(.+)\]", key)
            if m:
                key = m.group(1)
            if re.fullmatch(re.escape(sc) + r"\d.*", key) and not (sc == "W" and re.fullmatch(r"W\d", key)):
                fixed = sc + " " + key[len(sc):]
                issues.append((sc, f"row {i}", key, f"no space in the number; read as {fixed}"))
                key = fixed
            key = nlm_number(sc, key)
            if not re.fullmatch(re.escape(sc) + r" ?\S+", key):
                issues.append((sc, f"row {i}", a, "number not understood"))
            if "\n" in en:
                issues.append((sc, key, en.replace("\n", " / "), "line break inside the caption; replaced by a space"))
            items.append(dict(kind="caption", key=key, lv=lv, en=flat(en), notes=en_note, row=i))

    # Range headers get their range and level from the outline, matched by their English text.
    outline = outline or []
    used = [False] * len(outline)
    pending = []
    for it in items:
        if it["kind"] != "range":
            continue
        for k, o in enumerate(outline):
            if not used[k] and mkey(o["en"]) == mkey(it["en"]):
                used[k] = True
                it["key"], it["lv"], it["oi"] = o["rng"], o["lv"], k
                if tidy(o["en"]) != tidy(it["en"]):
                    issues.append((sc, o["rng"], f"header: {it['en']} / outline: {o['en']}",
                                   "range header and outline differ in punctuation or spacing"))
                break
        else:
            pending.append(it)
    for it in pending:
        best, score = None, 0.0
        for k, o in enumerate(outline):
            if not used[k]:
                r = difflib.SequenceMatcher(None, mkey(o["en"]), mkey(it["en"])).ratio()
                if r > score:
                    best, score = k, r
        if best is not None and score >= 0.9:
            o = outline[best]
            used[best] = True
            it["key"], it["lv"], it["oi"] = o["rng"], o["lv"], best
            issues.append((sc, o["rng"], f"header: {it['en']} / outline: {o['en']}", "range header and outline differ slightly"))
        else:
            issues.append((sc, f"row {it['row']}", it["en"], "range header not found in the outline"))
            it["key"], it["lv"], it["oi"] = f"{sc} ?", 1, 10**6
    # A range in the outline without a header row: insert it before its first number.
    for k, o in enumerate(outline):
        if used[k]:
            continue
        start = num_value(sc, o["rng"].split("-")[0])
        pos = len(items)
        for j, it in enumerate(items):
            v = num_value(sc, it["key"]) if it["kind"] == "caption" else None
            if v is not None and v >= start:
                pos = j
                while pos > 0 and items[pos - 1]["kind"] in ("range", "subheading") and items[pos - 1].get("oi", -1) > k:
                    pos -= 1
                break
        items.insert(pos, dict(kind="range", key=o["rng"], lv=o["lv"], en=o["en"], notes=[], row=None, oi=k))
        issues.append((sc, o["rng"], o["en"], "range only in the outline; header row added"))
    # Consecutive range headers follow the order of the outline.
    j = 0
    while j < len(items):
        if items[j]["kind"] == "range":
            k = j
            while k < len(items) and items[k]["kind"] == "range":
                k += 1
            run = items[j:k]
            srt = sorted(run, key=lambda x: x["oi"])
            if [x["oi"] for x in run] != [x["oi"] for x in srt]:
                issues.append((sc, " / ".join(x["key"] for x in run), "", "range headers put in the order of the outline"))
                items[j:k] = srt
            j = k
        else:
            j += 1
    # A subheading is keyed by the range of the numbers directly under it.
    for i, it in enumerate(items):
        if it["kind"] != "subheading":
            continue
        kids = []
        for nx in items[i + 1:]:
            if nx["kind"] != "caption" or nx["lv"] <= it["lv"]:
                break
            if nx["lv"] == it["lv"] + 1:
                kids.append(nx["key"])
        if kids:
            it["key"] = kids[0] if len(kids) == 1 else f"{kids[0]}-{suffix(sc, kids[-1])}"
        else:
            it["orphan"] = True
    # A subheading with no number under it continues the notes of the number
    # before it (the table of dates under WZ 270). The current site shows these
    # lines after that note.
    merged, host = [], None
    for it in items:
        if it.get("orphan"):
            if host is None:
                issues.append((sc, f"row {it['row']}", it["en"], "subheading with no number under it and none before it"))
                it["key"] = f"{sc} ?"
                merged.append(it)
                continue
            host["notes"].append(it["en"])
            host["absorbed"] = host.get("absorbed", 0) + 1
            continue
        host = it if it["kind"] == "caption" else None
        merged.append(it)
    items = merged
    for it in items:
        if it.get("absorbed"):
            issues.append((sc, it["key"], f"{it['absorbed']} lines", "subheadings with no number read as further notes of this number"))

    rows = []
    for it in items:
        text = tidy(it["en"], sc, f"{it['key']} {it['kind']}")
        extra = []
        if it["kind"] == "caption":
            text, extra = split_caption(text)
        # level: the indentation of a caption or subheading, from the column
        # holding its English (B = 1 ... H = 7); empty for every other row
        lv = str(it["lv"]) if it["kind"] in ("caption", "subheading") else ""
        recs = [[it["key"], it["kind"], lv, text]] + [[it["key"], e, "", v] for e, v in extra]
        pre = "" if it["kind"] == "caption" else it["kind"] + "."
        k = 0
        notes = list(it["notes"])
        if notes and notes[0].startswith(USAGE_2016 + " "):
            # the usage line typed into the same paragraph as the note
            notes[0:1] = [USAGE_2016, notes[0][len(USAGE_2016):].strip(WS)]
            issues.append((sc, it["key"], USAGE_2016, "usage line in the same paragraph as the first note; split"))
        # A paragraph that does not end a sentence, followed by one that starts
        # with a lower-case letter or a digit, is one paragraph of the PDF that
        # was pasted with its line break (W2, WB 18.2 ...); join them.
        joined = []
        for p in notes:
            if joined and not re.search(r"[.:;)\]!?]$", joined[-1].strip(WS)) and re.match(r"[a-z0-9]", p.strip(WS)):
                issues.append((sc, it["key"], f"{joined[-1][-40:]} / {p[:40]}", "note split at a line break of the PDF; joined"))
                joined[-1] = joined[-1].strip(WS) + " " + p.strip(WS)
            else:
                joined.append(p)
        for p in joined:
            p = tidy(p, sc, f"{it['key']} note")
            if p == USAGE_2016 and k == 0 and not any(r[1] == "usage" for r in recs):
                recs.append([it["key"], "usage", "", USAGE])
            else:
                k += 1
                recs.append([it["key"], f"{pre}note{k}", "", p])
        rows += recs
    return sc, rows, issues


def schedule_of(number):
    return re.match(r"[A-Z]+", number).group(0)


def apply_corrections(data, path):
    """Apply sources/2016/corrections.tsv. Every line must apply exactly once.

    Actions: set (the content), level (the level), delete, add (a row with
    the given level and content after the anchor row)."""
    lines = open(path, encoding="utf-8").read().splitlines()
    head = lines[0].split("\t")
    for line in lines[1:]:
        c = dict(zip(head, line.split("\t")))
        rows = data[schedule_of(c["number"])]
        idx = [i for i, r in enumerate(rows) if r[0] == c["number"] and r[1] == c["element"]]
        if c["action"] == "set":
            if len(idx) != 1:
                raise SystemExit(f"correction: no single row {c['number']} {c['element']}")
            if rows[idx[0]][3] == c["content"]:
                raise SystemExit(f"correction: {c['number']} {c['element']} already has this text")
            rows[idx[0]][3] = c["content"]
        elif c["action"] == "level":
            if len(idx) != 1:
                raise SystemExit(f"correction: no single row {c['number']} {c['element']}")
            if rows[idx[0]][2] == c["level"] or not c["level"].isdigit():
                raise SystemExit(f"correction: {c['number']} {c['element']}: level {c['level']!r} already set or not a number")
            rows[idx[0]][2] = c["level"]
        elif c["action"] == "delete":
            if len(idx) != 1:
                raise SystemExit(f"correction: no single row {c['number']} {c['element']}")
            del rows[idx[0]]
            renumber_notes(rows, c["number"], c["element"])
        elif c["action"] == "add":
            if idx:
                raise SystemExit(f"correction: {c['number']} {c['element']} already exists")
            at = [i for i, r in enumerate(rows) if r[0] == c["after_number"] and r[1] == c["after_element"]]
            if len(at) != 1:
                raise SystemExit(f"correction: anchor {c['after_number']} {c['after_element']} not found")
            rows.insert(at[0] + 1, [c["number"], c["element"], c["level"], c["content"]])
        else:
            raise SystemExit(f"correction: unknown action {c['action']}")


def renumber_notes(rows, number, element):
    prefix = re.sub(r"note\d+$", "note", element)
    if not prefix.endswith("note"):
        return
    k = 0
    for r in rows:
        if r[0] == number and re.fullmatch(re.escape(prefix) + r"\d+", r[1]):
            k += 1
            r[1] = f"{prefix}{k}"


def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(header) + "\n")
        for r in rows:
            assert all("\t" not in c and "\n" not in c for c in r), r
            f.write("\t".join(r) + "\n")


def main(src):
    data, issues = {}, []
    for path in sorted(glob.glob(os.path.join(src, "*.xlsx"))):
        if os.path.basename(path).startswith("分類番号"):
            continue  # a table of counts, not a schedule
        sc, rows, iss = read_workbook(path)
        data[sc] = rows
        issues += iss
    apply_corrections(data, os.path.join(ROOT, "sources", "2016", "corrections.tsv"))
    os.makedirs(os.path.join(ROOT, "schedules"), exist_ok=True)
    total = 0
    for sc, rows in data.items():
        keys = [(r[0], r[1]) for r in rows]
        dup = {k for k in keys if keys.count(k) > 1}
        if dup:
            raise SystemExit(f"{sc}: duplicate keys {sorted(dup)}")
        write_tsv(os.path.join(ROOT, "schedules", f"{sc}.tsv"), ["number", "element", "level", "content"], rows)
        total += len(rows)
    write_tsv(os.path.join(ROOT, "sources", "2016", "structure.tsv"), ["schedule", "where", "text", "what"],
              [[str(c).replace("\t", " ") for c in x] for x in issues])
    write_tsv(os.path.join(ROOT, "sources", "2016", "characters.tsv"), ["schedule", "where", "before", "after", "what"],
              [[str(c).replace("\t", " ").replace("\n", " ") for c in x] for x in CHARLOG])
    print(f"{len(data)} schedules, {total} rows, {len(issues)} structural fixes, {len(CHARLOG)} character fixes")


if __name__ == "__main__":
    main(sys.argv[1])
