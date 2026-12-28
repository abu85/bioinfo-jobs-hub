"""Himalayas -- open search API for remote jobs worldwide.

Checked live 28 Dec 2026: 116 results for "bioinformatics", 20 per page.
"""

import re
from datetime import datetime, timezone

from fetchutil import fetch_each, get

SOURCE_NAME = "Himalayas (remote)"
API_URL = "https://himalayas.app/jobs/api/search"
# (query, pages)
SEARCHES = [
    ("bioinformatics", 4), ("computational biology", 2), ("genomics", 2),
    ("machine learning biology", 1), ("AI agents", 1), ("LLM engineer", 1),
]


def _day(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).date().isoformat() if epoch else None


def parse(data):
    jobs = []
    for j in data.get("jobs", []):
        where = ", ".join(j.get("locationRestrictions") or []) or "Worldwide"
        jobs.append({
            "title": j.get("title") or "",
            "org": j.get("companyName") or "",
            "location": f"Remote ({where[:80]})",
            "remote": True,
            "url": j.get("guid") or j.get("applicationLink") or "",
            "posted_date": _day(j.get("pubDate")),
            "deadline": _day(j.get("expiryDate")),
            "deadline_is_listing_expiry": True,
            "text": f"{j.get('excerpt') or ''} {' '.join(j.get('categories') or []).replace('-', ' ')}",
        })
    return jobs


def fetch():
    pages = [(q, p) for q, n in SEARCHES for p in range(1, n + 1)]
    jobs, _ = fetch_each(
        pages,
        lambda s: parse(get(API_URL, params={"q": s[0], "page": s[1]}, headers={"Accept": "application/json"}).json()),
        lambda s: f"{s[0]} p{s[1]}",
    )
    return jobs
