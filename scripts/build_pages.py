"""Write the data of the comparison page (docs/) from the edition tags.

Usage (from the repository root):
    python3 -I scripts/build_pages.py

For every edition in editions.tsv whose state is not "not-imported" and whose
tag exists, reads schedules/*.tsv as of that tag (git show <tag>:schedules/...)
and writes docs/data/<tag>.json:

    {"tag": ..., "schedules": {"QS": [[number, element, level, content], ...], ...}}

Rows keep the order of the TSV files. docs/data/editions.json lists those
editions (tag, edition name, publication date), oldest first. Run it again
after an edition is added; commit the output separately from edition commits.
"""
import csv
import io
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "data")


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=True).stdout


def tag_exists(tag):
    return subprocess.run(["git", "-C", ROOT, "rev-parse", "-q", "--verify", f"refs/tags/{tag}"],
                          capture_output=True).returncode == 0


def main():
    with open(os.path.join(ROOT, "editions.tsv"), encoding="utf-8") as f:
        editions = [r for r in csv.DictReader(f, delimiter="\t") if r["state"] != "not-imported"]
    os.makedirs(OUT, exist_ok=True)
    listed = []
    for e in editions:
        tag = e["tag"]
        if not tag_exists(tag):
            sys.exit(f"tag {tag} not found (git fetch --tags?)")
        names = [p for p in git("ls-tree", "--name-only", f"{tag}:schedules").split() if p.endswith(".tsv")]
        schedules = {}
        for name in names:
            text = git("show", f"{tag}:schedules/{name}")
            rows = list(csv.reader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE))
            if rows[0] != ["number", "element", "level", "content"]:
                sys.exit(f"{tag}:schedules/{name}: unexpected header {rows[0]}")
            schedules[name[:-4]] = rows[1:]
        with open(os.path.join(OUT, f"{tag}.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"tag": tag, "schedules": schedules}, f, ensure_ascii=False, separators=(",", ":"))
        listed.append({"tag": tag, "edition": e["edition"], "published": e["published"]})
        print(f"{tag}: {len(schedules)} schedules, {sum(len(v) for v in schedules.values())} rows")
    listed.sort(key=lambda x: x["published"])
    with open(os.path.join(OUT, "editions.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(listed, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
