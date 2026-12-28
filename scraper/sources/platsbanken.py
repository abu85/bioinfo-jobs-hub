"""Platsbanken, the Swedish Public Employment Service -- official open API.

https://jobsearch.api.jobtechdev.se (JobTech). No key needed. Covers every
Swedish university as well as industry. Checked live 28 Dec 2026: 29 open
ads for "bioinformatik".
"""

from fetchutil import fetch_each, get

SOURCE_NAME = "Platsbanken (Sweden)"
API_URL = "https://jobsearch.api.jobtechdev.se/search"
QUERIES = ["bioinformatik", "bioinformatics", "genomik", "sekvensering", "computational biology", "LLM machine learning"]


def parse(data):
    jobs = []
    for h in data.get("hits", []):
        addr = h.get("workplace_address") or {}
        jobs.append({
            "title": h.get("headline") or "",
            "org": (h.get("employer") or {}).get("name") or "",
            "location": ", ".join(p for p in [addr.get("municipality"), "Sweden"] if p),
            "url": h.get("webpage_url") or "",
            "posted_date": (h.get("publication_date") or "")[:10] or None,
            "deadline": (h.get("application_deadline") or "")[:10] or None,
            "text": ((h.get("description") or {}).get("text") or "")[:4000],
        })
    return jobs


def fetch():
    jobs, _ = fetch_each(
        QUERIES,
        lambda q: parse(get(API_URL, params={"q": q, "limit": 50}, headers={"Accept": "application/json"}).json()),
        lambda q: q,
    )
    return jobs
