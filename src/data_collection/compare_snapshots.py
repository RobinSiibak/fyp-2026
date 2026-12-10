#!/usr/bin/env python3
"""
Compare two Citizens Information snapshots (FYP – public-services benchmark).

Why not just compare the SHA-256 in manifest.csv? Every page carries hidden
"related documents" relevance scores (<span class="score">) that change on each
download, so every page's bytes differ even when the content hasn't changed.
This script compares the readable text of the main content instead, with those
scores removed, and records the "Page edited" date separately.

Usage (stdlib only, any Python 3.9+):
    python compare_snapshots.py snapshots/2026-10-05T1543Z snapshots/2026-10-12T1057Z
Output: results/snapshot_diff_<old>_vs_<new>.csv  (one row per URL) and a summary
printed to the screen. Read-only: never changes the snapshot folders.
"""
import argparse
import csv
import difflib
import gzip
import html
import re
import sys
from collections import Counter
from pathlib import Path

SCORE = re.compile(r'<span[^>]*class="score"[^>]*>.*?</span>', re.S)
# Automatic link lists that reshuffle between downloads: "Related documents" on
# content pages (<ul>) and "Most Read in ..." on section index pages (<ol>).
# Compared separately from the page's own content.
RELATED = re.compile(r'<div class="page_navigation_module".*?</[ou]l>\s*</div>', re.S)
EDITED = re.compile(r'<div id="lastupdated">.*?Page edited:</b>\s*([^<]+?)\s*</em>\s*</div>', re.S)
MAIN = re.compile(r"<main.*?</main>", re.S)
DROP = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.S)
TAG = re.compile(r"<[^>]+>")
SECTION = re.compile(r"citizensinformation\.ie/en/([^/]+)/")


def load_manifest(folder):
    rows = {}
    with (folder / "manifest.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows[r["url"]] = r  # a later row (e.g. from --resume) replaces an earlier one
    return rows


def lines_of(fragment):
    text = html.unescape(TAG.sub("\n", DROP.sub(" ", fragment)))
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.split("\n")]
    return [l for l in lines if l]


def page(folder, row):
    """Return (edited_date, content lines, related-documents lines) for one saved page."""
    raw = gzip.decompress((folder / "pages" / row["file"]).read_bytes()).decode("utf-8", "replace")
    m = MAIN.search(raw)
    body = m.group(0) if m else raw
    em = EDITED.search(body)
    edited = em.group(1).strip() if em else ""
    body = SCORE.sub(" ", EDITED.sub(" ", body))
    related = lines_of(" ".join(RELATED.findall(body)))
    content = lines_of(RELATED.sub(" ", body))
    return edited, content, related


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    old, new = Path(a.old), Path(a.new)
    mo, mn = load_manifest(old), load_manifest(new)
    out = Path(a.out or f"results/snapshot_diff_{old.name}_vs_{new.name}.csv")
    out.parent.mkdir(exist_ok=True)

    counts = Counter()
    by_section = Counter()
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "section", "status", "edited_old", "edited_new",
                    "lines_added", "lines_removed", "mentions_budget_2027_new",
                    "added_text_sample", "removed_text_sample"])
        for url in sorted(set(mo) | set(mn)):
            ro, rn = mo.get(url), mn.get(url)
            sec = (SECTION.search(url) or [None, ""])[1]
            ok_o = ro is not None and ro["status"] == "200"
            ok_n = rn is not None and rn["status"] == "200"
            if not ok_o and not ok_n:
                status = "missing_both"
            elif not ok_o:
                status = "new_page"
            elif not ok_n:
                status = "gone_or_failed_new"
            else:
                status = None
            eo, lo, rel_o = page(old, ro) if ok_o else ("", [], [])
            en, ln, rel_n = page(new, rn) if ok_n else ("", [], [])
            diff = list(difflib.ndiff(lo, ln)) if lo != ln else []
            added = [l for l in diff if l.startswith("+ ")]
            removed = [l for l in diff if l.startswith("- ")]
            if status is None:
                if added or removed:
                    status = "content_changed"
                elif eo != en:
                    status = "date_only"
                elif rel_o != rel_n:
                    status = "related_docs_only"
                else:
                    status = "unchanged"
            counts[status] += 1
            if status in ("content_changed", "new_page"):
                by_section[sec] += 1
            mentions = "y" if any("Budget 2027" in l for l in ln) else "n"
            w.writerow([url, sec, status, eo, en, len(added), len(removed), mentions,
                        " | ".join(l[2:] for l in added)[:500],
                        " | ".join(l[2:] for l in removed)[:500]])

    print(f"{old.name} -> {new.name}: {sum(counts.values())} URLs")
    for k, v in counts.most_common():
        print(f"  {k:20s} {v}")
    print("content_changed + new_page by section:")
    for k, v in by_section.most_common():
        print(f"  {k:28s} {v}")
    print(f"saved {out}")


if __name__ == "__main__":
    sys.exit(main())
