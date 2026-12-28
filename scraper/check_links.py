#!/usr/bin/env python3
"""Weekly link check for the Infrastructure Directory and the job-site list.

Reads data/infrastructure.csv and data/job_sites.json, writes
data/link_status.json. The site dims a link once it has failed two checks in
a row; nothing is ever deleted automatically.

Usage: python scraper/check_links.py
"""

import csv
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

from fetchutil import HEADERS

DATA = Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "link_status.json"
# The server answered but refuses scripts: the page exists.
ALIVE_BUT_GUARDED = {401, 403, 405, 406, 429, 999}


def check(url):
    try:
        with requests.get(url, headers=HEADERS, timeout=25, stream=True) as resp:
            if resp.status_code < 400 or resp.status_code in ALIVE_BUT_GUARDED:
                return True, resp.status_code
            return False, resp.status_code
    except requests.exceptions.SSLError:
        return True, "certificate problem"  # common on older university hosts; browsers often cope
    except requests.RequestException as exc:
        return False, type(exc).__name__


def urls():
    with open(DATA / "infrastructure.csv", encoding="utf-8", newline="") as fh:
        found = [row["url"] for row in csv.DictReader(fh)]
    for group in json.loads((DATA / "job_sites.json").read_text(encoding="utf-8"))["groups"]:
        found += [s["url"].replace("{q}", "bioinformatics") for s in group["sites"]]
    return list(dict.fromkeys(found))


def run():
    previous = {}
    if OUT.exists():
        previous = json.loads(OUT.read_text(encoding="utf-8")).get("links", {})
    todo = urls()
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = dict(zip(todo, pool.map(check, todo)))
    links = {}
    for url, (alive, detail) in results.items():
        fails = 0 if alive else previous.get(url, {}).get("fails", 0) + 1
        links[url] = {"fails": fails, "detail": detail}
        if not alive:
            print(f"[{'DOWN' if fails > 1 else 'warn'}] {url} ({detail})")
    OUT.write_text(json.dumps(
        {"checked": datetime.now(timezone.utc).isoformat(), "links": links}, indent=1), encoding="utf-8")
    print(f"\nChecked {len(links)} links, {sum(1 for v in links.values() if v['fails'])} not answering.")


if __name__ == "__main__":
    run()
