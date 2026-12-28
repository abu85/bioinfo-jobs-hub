"""USAJOBS -- official US federal jobs API: NIH, CDC, FDA, USDA (optional).

Needs a free key from https://developer.usajobs.gov. Add USAJOBS_EMAIL and
USAJOBS_API_KEY as repository secrets. Skipped quietly without them.
"""

import os

from fetchutil import SourceSkipped, fetch_each, get

SOURCE_NAME = "USAJOBS"
STRICT = True


def parse(data):
    jobs = []
    for item in (data.get("SearchResult") or {}).get("SearchResultItems", []):
        d = item.get("MatchedObjectDescriptor") or {}
        jobs.append({
            "title": d.get("PositionTitle") or "",
            "org": d.get("OrganizationName") or "",
            "location": d.get("PositionLocationDisplay") or "USA",
            "url": d.get("PositionURI") or "",
            "posted_date": (d.get("PublicationStartDate") or "")[:10] or None,
            "deadline": (d.get("ApplicationCloseDate") or "")[:10] or None,
            "text": d.get("QualificationSummary") or "",
        })
    return jobs


def fetch():
    email, key = os.environ.get("USAJOBS_EMAIL"), os.environ.get("USAJOBS_API_KEY")
    if not (email and key):
        raise SourceSkipped("no USAJOBS_EMAIL / USAJOBS_API_KEY set")
    headers = {"Host": "data.usajobs.gov", "User-Agent": email, "Authorization-Key": key}
    jobs, _ = fetch_each(
        ["bioinformatics", "computational biology", "genomics"],
        lambda q: parse(get("https://data.usajobs.gov/api/search", headers=headers,
                            params={"Keyword": q, "ResultsPerPage": 100}).json()),
        lambda q: q,
    )
    return jobs
