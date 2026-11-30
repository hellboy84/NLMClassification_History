"""Download the pages of the current NLM Classification edition.

Usage (from the repository root, Python 3.11 or later, standard library only):
    python scripts/fetch_nlm.py            # all pages
    python scripts/fetch_nlm.py WA QS      # only these schedules (plus nothing else)

Saves to raw/nlm/<YYYY-MM-DD>/ (git-ignored):
    <code>.html              the 35 schedule pages
    outline.html             the Outline (the only place with range numbers)
    added.html, canceled.html, current.html
                             cumulative lists of added and canceled numbers, and
                             those of the current edition (for the checks)
    manifest.tsv             name, url, HTTP status, bytes, sha256, retrieved
                             time (UTC) and the edition named in the page header

Politeness (CLAUDE.md, "Fetching from NLM"):
- one request at a time, at least 5 seconds apart (about 3.5 minutes for all);
- a descriptive User-Agent with a contact address, taken only from the
  environment variable NLMC_CONTACT (the script stops if it is not set; no
  address is ever written into the repository);
- a page already saved today is reused, not fetched again.

The script stops at the first HTTP error. At the end it prints the edition
named on each page; all pages should name the same edition.
"""

import datetime as dt
import hashlib
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://classification.nlm.nih.gov/"
SCHEDULES = ["QS", "QT", "QU", "QV", "QW", "QX", "QY", "QZ", "W",
             "WA", "WB", "WC", "WD", "WE", "WF", "WG", "WH", "WI", "WJ", "WK", "WL", "WM",
             "WN", "WO", "WP", "WQ", "WR", "WS", "WT", "WU", "WV", "WW", "WX", "WY", "WZ"]
OTHER = {"outline": "outline",
         "added": "cumulative_class_numbers_added",
         "canceled": "cumulative_class_numbers_canceled",
         "current": "current_edition_class_numbers"}
MIN_INTERVAL = 5.0
# The page header names the edition: "Classification <i>2026 Winter Edition</i>"
EDITION = re.compile(r"Classification\s*<i>\s*([^<]*?Edition)\s*</i>")


def user_agent():
    contact = os.environ.get("NLMC_CONTACT", "").strip()
    if not contact:
        sys.exit("set NLMC_CONTACT to the contact address to send to NLM, for example\n"
                 '  PowerShell: $env:NLMC_CONTACT="name@example.org"')
    return ("NLMClassification-History/0.1 (personal, non-commercial comparison of "
            f"NLM Classification editions; contact: {contact})")


def main(args):
    ua = user_agent()  # stop before creating anything if no contact is set
    today = dt.date.today().isoformat()
    out = ROOT / "raw" / "nlm" / today
    out.mkdir(parents=True, exist_ok=True)
    pages = [(c, f"schedules/{c}") for c in SCHEDULES] + list(OTHER.items())
    if args:
        unknown = [a for a in args if a not in SCHEDULES]
        if unknown:
            sys.exit(f"unknown schedule: {' '.join(unknown)}")
        pages = [(c, f"schedules/{c}") for c in args]
    manifest = out / "manifest.tsv"
    done = {}
    if manifest.exists():
        for line in manifest.read_text(encoding="utf-8").splitlines()[1:]:
            done[line.split("\t")[0]] = line
    last = 0.0
    for i, (name, path) in enumerate(pages, 1):
        target = out / f"{name}.html"
        if target.exists() and name in done:
            print(f"[{i}/{len(pages)}] {name}: already saved today, reused")
            continue
        wait = MIN_INTERVAL - (time.time() - last)
        if wait > 0:
            time.sleep(wait)
        url = SITE + path
        req = urllib.request.Request(url, headers={"User-Agent": ua})
        last = time.time()
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body, status = resp.read(), resp.status
        except Exception as e:  # stop at the first failure
            sys.exit(f"[{i}/{len(pages)}] {name}: {url} failed: {e}")
        target.write_bytes(body)
        m = EDITION.search(body.decode("utf-8", "replace"))
        edition = m.group(1) if m else ""
        done[name] = "\t".join([name, url, str(status), str(len(body)),
                                hashlib.sha256(body).hexdigest(),
                                dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                edition])
        manifest.write_text("name\turl\tstatus\tbytes\tsha256\tretrieved\tedition\n"
                            + "\n".join(done.values()) + "\n", encoding="utf-8")
        print(f"[{i}/{len(pages)}] {name}: {len(body):,} bytes, HTTP {status}, {edition or 'edition not found'}")
    editions = {line.split("\t")[6] for line in done.values() if line.split("\t")[6]}
    print(f"\nsaved in {out}")
    print("editions named on the pages:", ", ".join(sorted(editions)) or "none found")
    if len(editions) > 1:
        print("WARNING: the pages name different editions")


if __name__ == "__main__":
    main(sys.argv[1:])
