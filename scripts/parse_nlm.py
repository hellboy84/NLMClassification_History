"""Turn the saved pages of the current NLM site into schedules/*.tsv.

Usage (from the repository root):
    python3 -I scripts/parse_nlm.py raw/nlm/2026-11-30 [--tag 2026-winter]

Reads raw/nlm/<date>/<code>.html for the 35 schedules and writes
schedules/<code>.tsv in the format described in CLAUDE.md. The previous
edition's files (the ones in schedules/ before they are overwritten) are read
to keep the keys of range headers (see below). Writes a log of how each range
header got its key to sources/<tag>/ranges.tsv and copies the manifest of the
download to sources/<tag>/manifest.tsv.

Assumptions about the pages (checked on the pages of 2026-11-30, 2026 Winter
Edition). The parser stops with an error when one of them does not hold.

- The page header names the edition: "Classification <i>2026 Winter Edition</i>".
- In <main>, <h2 id="QS">QS</h2> (or <h1>) is followed by an <h2> with the
  schedule name.
- The content column is the one div whose class contains col-md-8. In document
  order it holds: the schedule notes (paragraphs and list items), then rows
  (div class "row"); the rows may sit in nested div.catalog-content.
- A row whose child div has class col-md-12 holds a range header,
  <h3 class="text-danger">, inside an <a class="schedules">; a "Back to top"
  link may precede it. A following div.mb-2 in the same row holds the notes of
  the range header.
- A row with div.col-md-3.schedules holds a class number, <a id="QS 1">QS 1</a>
  (unused numbers: <a id="QS 32">[QS 32]</a>). The next div (col-md-9) holds one
  div (its class gives the indentation) with:
  - <p class="caption">: the caption, ending with "(Cutter from ...)" and
    "(Table-G)" / "(Not Table-G)" where they apply, then optionally <br/> and
    <small> with the usage label, "(Monographs and Serials)" or "(Serials and
    serial analytics only)";
  - optionally <small style="color: black"> with the notes, one <p> per
    paragraph (inline <a>, <span>, <br> inside).
- The site shows no range numbers (neither on the schedule pages nor on the
  Outline page) and no headings without a number.

Mapping to rows (CLAUDE.md, "Data format"):
- Columns: number, element, level, content. level is set on caption rows only:
  the indentation class of the caption's div ("" = 1, ml-3 = 2, ... ml-11 = 6).
- Text is taken as a browser shows it: tags dropped (link text kept), all
  whitespace (including no-break spaces) collapsed to one space. Each <p>, list
  item or line break (<br>) ends a paragraph; empty paragraphs are skipped.
- The class numbers W 1 ... W 9 are written W1 ... W9, as in NLM's PDF
  schedules and in the notes (CLAUDE.md, number notation).
- Range header keys: a header whose text equals a range header of the
  previous edition in the same schedule (ignoring case, spacing and
  punctuation) keeps that edition's key, if the class numbers directly under
  it lie inside that range. Otherwise the key is derived from the integer
  parts of the first and last class numbers directly under it
  ("WA 670-674"). Every decision is written to ranges.tsv.
"""
import csv
import os
import re
import shutil
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEDULES = ["QS", "QT", "QU", "QV", "QW", "QX", "QY", "QZ", "W",
             "WA", "WB", "WC", "WD", "WE", "WF", "WG", "WH", "WI", "WJ", "WK", "WL", "WM",
             "WN", "WO", "WP", "WQ", "WR", "WS", "WT", "WU", "WV", "WW", "WX", "WY", "WZ"]
USAGE = {"(Monographs and Serials)": "Monographs and Serials",
         "(Serials and serial analytics only)": "Serials and serial analytics only"}
TABLE_G = re.compile(r"\s*\(\s*(Not\s+)?Table[\s-]*G\s*\)$")
CUTTER = re.compile(r"\s*(\(Cutter [^()]*\))$")
HEADER = ["number", "element", "level", "content"]
# indentation class of the caption's div -> level (caption rows only)
LEVELS = {"": 1, "ml-3": 2, "ml-5": 3, "ml-7": 4, "ml-9": 5, "ml-11": 6}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
BLOCK = {"p", "li", "ul", "ol", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6", "table", "tr", "td"}


class PageError(ValueError):
    pass


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    @property
    def classes(self):
        return (self.attrs.get("class") or "").split()

    def elements(self):
        return [c for c in self.children if isinstance(c, Node)]

    def walk(self):
        for c in self.elements():
            yield c
            yield from c.walk()


class TreeBuilder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.current = Node("#root", {}, None)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.current)
        self.current.children.append(node)
        if tag not in VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.current.children.append(Node(tag, attrs, self.current))

    def handle_endtag(self, tag):
        node = self.current
        while node is not None and node.tag != tag:
            node = node.parent
        if node is not None and node.parent is not None:
            self.current = node.parent

    def handle_data(self, data):
        self.current.children.append(data)


def squash(s):
    return " ".join(s.split())


def text(node, skip=()):
    parts = []

    def collect(n):
        for c in n.children:
            if isinstance(c, str):
                parts.append(c)
            elif c.tag == "br":
                parts.append(" ")
            elif c.tag not in skip:
                collect(c)

    collect(node)
    return squash("".join(parts))


def blocks(node, stop=None):
    """Paragraphs of a subtree in document order. A block-level element or a
    <br> ends a paragraph. `stop(n)` ends the walk when it returns True."""
    out, buf = [], []
    halted = False

    def flush():
        t = squash("".join(buf))
        if t:
            out.append(t)
        buf.clear()

    def visit(n):
        nonlocal halted
        for c in n.children:
            if halted:
                return
            if isinstance(c, str):
                buf.append(c)
                continue
            if stop and stop(c):
                halted = True
                return
            if c.tag in BLOCK:
                flush()
                visit(c)
                flush()
            else:
                visit(c)

    visit(node)
    flush()
    return out


def is_row(n):
    return n.tag == "div" and ("row" in n.classes or "catalog-content" in n.classes)


def number_value(sc, number):
    m = re.match(re.escape(sc) + r" ?(\d+)", number)
    if not m:
        raise PageError(f"class number not understood: {number!r}")
    return int(m.group(1))


def nlm_number(sc, n):
    if sc == "W" and re.fullmatch(r"W \d", n):
        return n.replace(" ", "")
    return n


def class_entry(sc, row):
    cells = row.elements()
    if len(cells) != 2 or "col-md-9" not in cells[1].classes:
        raise PageError(f"class row without a caption cell: {text(row)[:60]!r}")
    links = [n for n in cells[0].walk() if n.tag == "a"]
    if len(links) != 1:
        raise PageError(f"class number cell with {len(links)} links")
    number = links[0].attrs.get("id", "")
    shown = text(links[0])
    if shown not in (number, f"[{number}]") or not re.fullmatch(re.escape(sc) + r" \S+", number):
        raise PageError(f"class number not understood: id {number!r}, shown {shown!r}")
    inner = cells[1].elements()
    if len(inner) != 1 or inner[0].tag != "div":
        raise PageError(f"{number}: caption cell does not hold exactly one div")
    if " ".join(inner[0].classes) not in LEVELS:
        raise PageError(f"{number}: unknown indentation class {inner[0].classes}")
    caps = [c for c in inner[0].elements() if c.tag == "p" and "caption" in c.classes]
    others = [c for c in inner[0].elements() if c not in caps]
    if len(caps) != 1:
        raise PageError(f"{number}: {len(caps)} caption paragraphs")
    cap = caps[0]
    for d in cap.walk():
        if d.tag not in ("a", "br", "small", "i", "em", "sup", "sub", "span"):
            raise PageError(f"{number}: <{d.tag}> inside the caption")
    labels = [text(s) for s in cap.elements() if s.tag == "small"]
    caption = text(cap, skip=("small",))
    if not caption:
        raise PageError(f"{number}: empty caption")
    rows = []
    extra = []
    m = TABLE_G.search(caption)
    if m:
        extra.append(("table_g", "Not Table G" if m.group(1) else "Table G"))
        caption = caption[: m.start()].strip()
    m = CUTTER.search(caption)
    if m:
        extra.insert(0, ("cutter", m.group(1)))
        caption = caption[: m.start()].strip()
    if "Table" in caption and re.search(r"Table[\s-]*G", caption):
        raise PageError(f"{number}: Table G inside the caption: {caption!r}")
    number = nlm_number(sc, number)
    rows.append((number, "caption", str(LEVELS[" ".join(inner[0].classes)]), caption))
    rows += [(number, e, "", v) for e, v in extra]
    for lab in labels:
        if lab not in USAGE:
            raise PageError(f"{number}: unknown label {lab!r} under the caption")
        rows.append((number, "usage", "", USAGE[lab]))
    k = 0
    for o in others:
        if o.tag != "small":
            raise PageError(f"{number}: <{o.tag}> after the caption, expected <small>")
        for p in blocks(o):
            k += 1
            rows.append((number, f"note{k}", "", p))
    return number, rows


def parse_page(html, sc):
    tb = TreeBuilder()
    tb.feed(html)
    tb.close()
    root = tb.root
    m = re.search(r"Classification\s*<i>([^<]+)</i>", html)
    if not m:
        raise PageError("edition name not found in the page header")
    edition = squash(m.group(1))
    main = next((n for n in root.walk() if n.tag == "main"), None)
    if main is None:
        raise PageError("no <main>")
    heads = [n for n in main.walk() if n.tag in ("h1", "h2")]
    i = next((k for k, n in enumerate(heads) if n.attrs.get("id") == sc), None)
    if i is None or i + 1 >= len(heads) or text(heads[i]) != sc or heads[i + 1].tag != "h2":
        raise PageError(f'no <h2 id="{sc}"> followed by the schedule name in <h2>')
    cols = [n for n in main.walk() if n.tag == "div" and "col-md-8" in n.classes]
    if len(cols) != 1:
        raise PageError(f"expected one content column, found {len(cols)}")
    col = cols[0]

    items = [("schedule", sc, text(heads[i + 1]), [])]
    for p in blocks(col, stop=is_row):
        items[0][3].append(p)
    for n in col.walk():
        if not (n.tag == "div" and "row" in n.classes):
            continue
        cells = n.elements()
        if cells and "col-md-12" in cells[0].classes:
            h3 = [d for d in cells[0].walk() if d.tag == "h3"]
            if len(h3) != 1 or "text-danger" not in h3[0].classes:
                raise PageError(f"range row without one <h3 class=text-danger>: {text(n)[:60]!r}")
            notes = []
            for c in cells[1:]:
                if "mb-2" not in c.classes:
                    raise PageError(f"unexpected div in a range row: {c.classes}")
                notes += blocks(c)
            items.append(("range", None, text(h3[0]), notes))
        elif cells and "col-md-3" in cells[0].classes and "schedules" in cells[0].classes:
            number, rows = class_entry(sc, n)
            items.append(("class", number, rows, None))
        else:
            raise PageError(f"row not understood: {text(n)[:60]!r}")
    return edition, items


def mkey(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def range_span(key):
    m = re.fullmatch(r"[A-Z]+ ?(\d+)(?:\.\d+)?(?:-(\d+)(?:\.\d+)?)?", key)
    if not m:
        return None
    a = int(m.group(1))
    return a, int(m.group(2) or a)


def assign_range_keys(sc, items, previous):
    """Give each range header its key; returns the log lines."""
    log, used = [], set()
    prev = [(r[0], r[2]) for r in previous if r[1] == "range"]
    for idx, it in enumerate(items):
        if it[0] != "range":
            continue
        under = []
        for nx in items[idx + 1:]:
            if nx[0] == "range":
                break
            if nx[0] == "class":
                under.append(number_value(sc, nx[1]))
        derived = None
        if under:
            a, b = min(under), max(under)
            derived = f"{sc} {a}" if a == b else f"{sc} {a}-{b}"
        match = [k for k, t in prev if mkey(t) == mkey(it[2]) and k not in used]
        key, how = None, ""
        if match:
            span = range_span(match[0])
            if not under or (span and span[0] <= min(under) and max(under) <= span[1]):
                key, how = match[0], "same header in the previous edition"
            else:
                how = f"same header as {match[0]} in the previous edition, but numbers outside it; "
        if key is None:
            if derived is None:
                raise PageError(f"range header {it[2]!r}: no class numbers under it and no match in the previous edition")
            key, how = derived, how + "derived from the numbers under it"
        if key in used:
            raise PageError(f"range key {key} used twice")
        used.add(key)
        items[idx] = ("range", key, it[2], it[3])
        log.append((sc, key, it[2], derived or "", how))
    return log


def read_tsv(path):
    """The previous edition's rows as (number, element, content)."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    if rows[0] != HEADER:
        sys.exit(f"{path}: unexpected header {rows[0]}")
    return [(r[0], r[1], r[3]) for r in rows[1:]]


def write_tsv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(header) + "\n")
        for r in rows:
            assert all("\t" not in c and "\n" not in c and '"' not in c for c in r), r
            f.write("\t".join(r) + "\n")


def main(argv):
    src = argv[0]
    tag = argv[argv.index("--tag") + 1] if "--tag" in argv else None
    out, logs, editions = {}, [], set()
    for sc in SCHEDULES:
        path = os.path.join(src, f"{sc}.html")
        try:
            edition, items = parse_page(open(path, encoding="utf-8").read(), sc)
            editions.add(edition)
            previous = read_tsv(os.path.join(ROOT, "schedules", f"{sc}.tsv"))
            logs += assign_range_keys(sc, items, previous)
        except PageError as e:
            sys.exit(f"{sc}: the page does not match the parser's assumptions: {e}")
        rows = []
        for kind, key, a, b in items:
            if kind == "schedule":
                rows.append((sc, "schedule", "", a))
                rows += [(sc, f"schedule.note{k}", "", p) for k, p in enumerate(b, 1)]
            elif kind == "range":
                rows.append((key, "range", "", a))
                rows += [(key, f"range.note{k}", "", p) for k, p in enumerate(b, 1)]
            else:
                rows += a
        keys = [(r[0], r[1]) for r in rows]
        dup = sorted({k for k in keys if keys.count(k) > 1})
        if dup:
            sys.exit(f"{sc}: duplicate keys {dup[:5]}")
        out[sc] = rows
    if len(editions) != 1:
        sys.exit(f"the pages name different editions: {sorted(editions)}")
    for sc, rows in out.items():
        write_tsv(os.path.join(ROOT, "schedules", f"{sc}.tsv"), HEADER, rows)
    if tag:
        d = os.path.join(ROOT, "sources", tag)
        os.makedirs(d, exist_ok=True)
        write_tsv(os.path.join(d, "ranges.tsv"), ["schedule", "number", "range header", "derived", "how"], logs)
        shutil.copy(os.path.join(src, "manifest.tsv"), os.path.join(d, "manifest.tsv"))
    n = sum(len(r) for r in out.values())
    caps = sum(1 for r in out.values() for x in r if x[1] == "caption")
    print(f"{editions.pop()}: {len(out)} schedules, {n} rows, {caps} class numbers, "
          f"{sum(1 for x in logs if 'derived' in x[4])} range keys derived")


if __name__ == "__main__":
    main(sys.argv[1:])
