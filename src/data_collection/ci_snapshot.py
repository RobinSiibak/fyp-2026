#!/usr/bin/env python3
"""
Citizens Information snapshot (FYP – public-services benchmark).

Saves a dated copy of every citizensinformation.ie page listed in the site's
sitemap, so pre-Budget content (Budget 2027: Tue 6 Oct 2026) can be compared
with post-Budget and post-implementation (Jan 2027) versions.

Run it three times:  before 6 Oct (by Sun 5 Oct), shortly after 6 Oct, and in January.

Licence: Citizens Information content is CC BY 4.0. Attribution statement:
"Contains Irish Public Sector Data licensed under a Creative Commons Attribution 4.0
International (CC BY 4.0) licence." No robots.txt exists (checked 30 Sep 2026);
this script still waits between requests to stay polite.

Usage:
    pip install requests
    python ci_snapshot.py                      # English pages only (/en/)
    python ci_snapshot.py --include-irish      # also /ga/ pages
    python ci_snapshot.py --limit 20           # quick test run
    python ci_snapshot.py --resume snapshots/2026-10-01T2000Z   # continue an interrupted run

Output: snapshots/<UTC timestamp>/pages/<sha1-of-url>.html.gz  and  manifest.csv
(url, http status, sha256 of body, bytes, fetched_at). The manifest is the evidence
file for the portfolio.
"""
import argparse
import csv
import gzip
import hashlib
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

SITEMAP = "https://www.citizensinformation.ie/sitemap.xml"
UA = "NCI-final-year-project research snapshot (student; CC BY 4.0 reuse)"
# Optional (--browser-ua): a standard browser User-Agent. Only use with written
# approval; the From header keeps the request traceable to the researcher.
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36")
DELAY_S = 3.0
MAX_BLOCKED = 5  # stop if the site refuses this many requests in a row


def sitemap_urls(session):
    r = session.get(SITEMAP, timeout=60)
    r.raise_for_status()
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", r.text)
    # If this is a sitemap index, expand the child sitemaps.
    if locs and all(u.endswith(".xml") for u in locs):
        expanded = []
        for child in locs:
            time.sleep(DELAY_S)
            cr = session.get(child, timeout=60)
            cr.raise_for_status()
            expanded += re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", cr.text)
        locs = expanded
    return list(dict.fromkeys(locs))  # de-duplicate, keep order


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-irish", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", type=str, default="")
    ap.add_argument("--browser-ua", action="store_true",
                    help="send a browser User-Agent (only with approval; see header)")
    ap.add_argument("--contact", type=str, default="",
                    help="your email, sent in the From header so the site can contact you")
    a = ap.parse_args()

    s = requests.Session()
    s.headers["User-Agent"] = BROWSER_UA if a.browser_ua else UA
    if a.contact:
        s.headers["From"] = a.contact

    urls = sitemap_urls(s)
    keep = ("/en/", "/ga/") if a.include_irish else ("/en/",)
    urls = [u for u in urls if any(k in u for k in keep)]
    # Fetch the sections the benchmark depends on first, so an interrupted run
    # still has them. Order within each group is kept.
    priority = ("/social-welfare/", "/money-and-tax/", "/employment/", "/housing/",
                "/health/", "/education/", "/whats-new/")
    def rank(u):
        for i, p in enumerate(priority):
            if p in u:
                return i
        return len(priority)
    urls.sort(key=rank)
    if a.limit:
        urls = urls[: a.limit]
    print(f"{len(urls)} URLs to fetch")

    if a.resume:
        out = Path(a.resume)
    else:
        out = Path("snapshots") / datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%MZ")
    (out / "pages").mkdir(parents=True, exist_ok=True)
    (out / "sitemap_urls.txt").write_text("\n".join(urls), encoding="utf-8")

    manifest = out / "manifest.csv"
    done = set()
    if manifest.exists():
        with manifest.open(encoding="utf-8") as f:
            done = {row["url"] for row in csv.DictReader(f) if row["status"] == "200"}
    new_file = not manifest.exists()
    with manifest.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["url", "status", "sha256", "bytes", "fetched_at", "file"])
        blocked = 0
        for i, url in enumerate(urls, 1):
            if url in done:
                continue
            fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            try:
                r = s.get(url, timeout=60)
                body = r.content
                name = hashlib.sha1(url.encode()).hexdigest() + ".html.gz"
                if r.status_code == 200:
                    (out / "pages" / name).write_bytes(gzip.compress(body))
                w.writerow([url, r.status_code, hashlib.sha256(body).hexdigest(),
                            len(body), fetched_at, name if r.status_code == 200 else ""])
                blocked = blocked + 1 if r.status_code in (403, 429) else 0
                if blocked >= MAX_BLOCKED:
                    f.flush()
                    sys.exit(f"stopped: site refused {blocked} requests in a row (last HTTP {r.status_code})")
            except requests.RequestException as ex:
                w.writerow([url, f"error: {ex}", "", 0, fetched_at, ""])
            f.flush()
            if i % 25 == 0:
                print(f"{i}/{len(urls)}")
            time.sleep(DELAY_S)
    print(f"done -> {out}")


if __name__ == "__main__":
    sys.exit(main())
