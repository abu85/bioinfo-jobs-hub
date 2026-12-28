#!/usr/bin/env python3
"""Nightly orchestrator for the Bioinfo Jobs Hub scraper.

Runs every configured source, tags each job by topic and career level, merges
duplicates, expires stale entries, and writes data/jobs.json plus
data/last_updated.json, so the site can show per-source status honestly.

Usage: run from the repo root as `python scraper/run.py`.
"""

import json
import re
import sys
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRAPER_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRAPER_DIR))  # so `from fetchutil import get` works inside sources/*

from fetchutil import SourceSkipped  # noqa: E402
from relevance import LIFE_SCI, classify, level_of  # noqa: E402
from sources import (  # noqa: E402
    adzuna,
    bioinformatics_org,
    company_boards,
    eurosciencejobs,
    himalayas,
    jobrxiv,
    jobs_ac_uk,
    mpg_jobs,
    nature_careers,
    platsbanken,
    science_careers,
    scilifelab,
    usajobs,
    workday_institutes,
)

# Order matters for duplicates: the first source to list a job keeps it.
SOURCES = [
    workday_institutes, company_boards, scilifelab, platsbanken, mpg_jobs,
    nature_careers, science_careers, jobs_ac_uk, jobrxiv, eurosciencejobs,
    bioinformatics_org, himalayas, usajobs, adzuna,
]
# If a source breaks, its last good jobs stay up this long.
FALLBACK_DAYS = 14

JOBS_PATH = REPO_ROOT / "data" / "jobs.json"
META_PATH = REPO_ROOT / "data" / "last_updated.json"

_TRACKING = re.compile(r"^(utm_\w+|trackid|source|src|ref)$", re.I)


def load_json(path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def clean_url(url):
    """Drop tracking parameters, so the same job keeps the same address."""
    p = urlsplit((url or "").strip())
    if p.scheme not in ("http", "https"):
        return ""
    query = urlencode([(k, v) for k, v in parse_qsl(p.query) if not _TRACKING.match(k)])
    return urlunsplit((p.scheme, p.netloc, p.path, query, ""))


def _squash(value):
    return re.sub(r"\s+", " ", value or "").strip()


def normalise(raw, module, first_seen, today):
    """Clean, tag and filter one raw job. Returns None if it shouldn't be shown."""
    url, title = clean_url(raw.get("url")), _squash(raw.get("title"))
    if not url or not title:
        return None
    deadline = raw.get("deadline")
    if deadline and deadline < today:
        return None

    text = f"{raw.get('text') or ''} {' '.join(raw.get('tags') or [])}"
    topics, relevance = classify(title, text)
    strict = getattr(module, "STRICT", False)
    if strict and relevance != "strong":
        return None
    if raw.get("life_sci_only") and not LIFE_SCI.search(title):
        return None

    job = {
        "title": title,
        "org": _squash(raw.get("org")),
        "location": _squash(raw.get("location")),
        "url": url,
        "source": module.SOURCE_NAME,
        "posted_date": raw.get("posted_date"),
        "first_seen": first_seen.get(url, today),
        "last_seen": today,
        "topics": topics,
        "level": level_of(title),
        "relevance": relevance or "weak",
        "tags": raw.get("tags") or [],
    }
    if deadline and not raw.get("deadline_is_listing_expiry"):
        job["deadline"] = deadline
    if raw.get("remote") or re.search(r"\bremote\b", f"{title} {job['location']}", re.I):
        job["remote"] = True
    return job


def _key(value):
    return re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()


def dedupe(jobs):
    """Merge the same job across sources (same link, or same distinctive title
    and a compatible employer and place). Later copies fill in blanks."""
    kept, by_url, by_title = [], {}, {}
    for job in jobs:
        title = _key(job["title"])
        match = by_url.get(job["url"])
        if match is None and len(title.split()) >= 4:
            for other in by_title.get(title, []):
                a, b = _key(job["org"]), _key(other["org"])
                la, lb = _key(job["location"]), _key(other["location"])
                same_org = not a or not b or a in b or b in a
                same_place = not la or not lb or bool(set(la.split()) & set(lb.split()))
                if same_org and same_place and other["source"] != job["source"]:
                    match = other
                    break
        if match is None:
            kept.append(job)
            by_url[job["url"]] = job
            by_title.setdefault(title, []).append(job)
            continue
        by_url[job["url"]] = match
        for field in ("org", "location", "posted_date", "deadline"):
            if not match.get(field) and job.get(field):
                match[field] = job[field]
        match["topics"] = list(dict.fromkeys(match["topics"] + job["topics"]))
        if job["relevance"] == "strong":
            match["relevance"] = "strong"
        if job["source"] != match["source"]:
            also = match.setdefault("also_on", [])
            if job["source"] not in also:
                also.append(job["source"])
    return kept


def run(sources=None):
    sources = SOURCES if sources is None else sources
    existing = load_json(JOBS_PATH, [])
    existing_meta = load_json(META_PATH, {"sources": {}})

    now = datetime.now(timezone.utc)
    now_iso, today = now.isoformat(), now.date().isoformat()
    fallback_cutoff = (now - timedelta(days=FALLBACK_DAYS)).date().isoformat()

    first_seen, by_source = {}, {}
    for j in existing:
        first_seen[clean_url(j["url"])] = j.get("first_seen", today)
        by_source.setdefault(j["source"], []).append(j)

    collected, status = [], {}
    for module in sources:
        name = module.SOURCE_NAME
        prev = existing_meta.get("sources", {}).get(name, {})
        try:
            jobs = [normalise(r, module, first_seen, today) for r in module.fetch()]
            jobs = dedupe([j for j in jobs if j])
            collected.extend(jobs)
            status[name] = {"status": "ok", "count": len(jobs), "last_success": now_iso}
            print(f"[ok]   {name}: {len(jobs)} jobs")
        except SourceSkipped as exc:
            print(f"[skip] {name}: {exc}")
        except Exception as exc:  # noqa: BLE001 -- one bad source must not kill the run
            print(f"[fail] {name}: {exc}")
            traceback.print_exc()
            fallback = [
                j for j in by_source.get(name, [])
                if j.get("last_seen", j.get("first_seen", "")) >= fallback_cutoff
                and not (j.get("deadline") and j["deadline"] < today)
            ]
            collected.extend(fallback)
            status[name] = {
                "status": "fail", "count": len(fallback),
                "last_success": prev.get("last_success"), "error": str(exc)[:300],
            }

    final = sorted(
        dedupe(collected),
        key=lambda j: j.get("posted_date") or j.get("first_seen") or "",
        reverse=True,
    )

    JOBS_PATH.parent.mkdir(parents=True, exist_ok=True)
    JOBS_PATH.write_text(json.dumps(final, indent=1, ensure_ascii=False), encoding="utf-8")
    META_PATH.write_text(
        json.dumps({"last_run": now_iso, "sources": status}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nWrote {len(final)} jobs from {len(status)} active sources.")


if __name__ == "__main__":
    run()
