"""Validate schedules/*.tsv. Run before every data commit.

Usage (from the repository root):
    python3 -I scripts/check.py

Exits with 1 on any error. Warnings (non-ASCII text) do not fail.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADER = ["number", "element", "level", "content"]
# rows that carry a level (a positive integer); every other row leaves it empty
LEVELLED = {"caption", "subheading"}
FIXED = {"table_g": {"Table G", "Not Table G"},
         "usage": {"Monographs and Serials", "Serials and serial analytics only"}}
# order of the elements of one class number
CAPTION_ORDER = ["caption", "cutter", "table_g", "usage"]
ELEMENT = re.compile(r"(schedule|range|subheading)(\.note[1-9]\d*)?|caption|cutter|table_g|usage|note[1-9]\d*")


def check_file(path):
    errors, warnings = [], []
    sc = os.path.basename(path)[:-4]
    raw = open(path, "rb").read()
    if b"\r" in raw:
        errors.append("CR found; use LF line endings")
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("byte order mark found")
    if not raw.endswith(b"\n"):
        errors.append("no newline at the end of the file")
    lines = raw.decode("utf-8").split("\n")[:-1]
    if lines[0].split("\t") != HEADER:
        errors.append(f"header is not {HEADER}")
    seen, groups, order = set(), {}, []
    for i, line in enumerate(lines[1:], 2):
        f = line.split("\t")
        if len(f) != 4:
            errors.append(f"line {i}: {len(f)} fields")
            continue
        number, element, level, en = f
        if element in LEVELLED and not re.fullmatch(r"[1-9]\d*", level):
            errors.append(f"line {i}: {element} needs a level (1, 2, ...), not {level!r}")
        if element not in LEVELLED and level:
            errors.append(f"line {i}: level set on a {element} row")
        if not en or en != en.strip() or "  " in en:
            errors.append(f"line {i}: empty text or extra spaces")
        if not re.fullmatch(re.escape(sc) + r"( ?\S+)?", number):
            errors.append(f"line {i}: number {number!r} does not belong to {sc}")
        if not ELEMENT.fullmatch(element):
            errors.append(f"line {i}: unknown element {element!r}")
        if element in FIXED and en not in FIXED[element]:
            errors.append(f"line {i}: {element} must be one of {sorted(FIXED[element])}")
        if (number, element) in seen:
            errors.append(f"line {i}: duplicate {number} {element}")
        seen.add((number, element))
        if any(ord(c) > 127 for c in en):
            warnings.append(f"line {i}: non-ASCII text in {number} {element}")
        if number not in groups:
            order.append(number)
        groups.setdefault(number, []).append(element)
    for number, els in groups.items():
        for prefix in ("", "schedule.", "range.", "subheading."):
            notes = [int(e[len(prefix) + 4:]) for e in els if re.fullmatch(re.escape(prefix) + r"note\d+", e)]
            if notes and notes != list(range(1, len(notes) + 1)):
                errors.append(f"{number}: {prefix}notes not numbered 1..n in order")
        cap = [e for e in els if e in CAPTION_ORDER]
        if cap and (cap[0] != "caption" or cap != sorted(cap, key=CAPTION_ORDER.index)):
            errors.append(f"{number}: caption rows out of order {cap}")
        if any(e in ("cutter", "table_g", "usage") for e in els) and "caption" not in els:
            errors.append(f"{number}: cutter, table_g or usage without a caption")
    if order and order[0] != sc:
        errors.append("the first row is not the schedule header")
    return errors, warnings


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "schedules", "*.tsv")))
    bad = 0
    for path in files:
        errors, warnings = check_file(path)
        name = os.path.relpath(path, ROOT)
        for e in errors:
            print(f"ERROR {name}: {e}")
        for w in warnings:
            print(f"warning {name}: {w}")
        bad += len(errors)
    print(f"{len(files)} files checked, {bad} errors")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
