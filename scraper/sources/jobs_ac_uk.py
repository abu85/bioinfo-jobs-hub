"""jobs.ac.uk -- keyword search results (static HTML).

Checked live 28 Dec 2026: 79 results for "bioinformatics"; robots.txt allows
/search/ and /job/. Anchored on the /job/<ID>/ link pattern and the visible
"Location:" / "Date Placed:" / "Closes" labels instead of CSS classes, which
are likelier to change.
"""

import re
from datetime import date, datetime, timedelta

from bs4 import BeautifulSoup
from dateutil import parser as dateparser

from fetchutil import fetch_each, get

SOURCE_NAME = "jobs.ac.uk"
BASE_URL = "https://www.jobs.ac.uk"
QUERIES = ["bioinformatics", "computational biology", "genomics"]
PAGES = 2
_JOB_HREF = re.compile(r"^/job/[A-Z0-9]+/")


def _day_month(text, future, today=None):
    """'10 Dec' -> ISO date. The year isn't shown, so infer it."""
    today = today or date.today()
    try:
        d = dateparser.parse(text, default=datetime(today.year, today.month, 1)).date()
    except (ValueError, OverflowError):
        return None
    if future and d < today - timedelta(days=60):
        d = d.replace(year=d.year + 1)
    if not future and d > today + timedelta(days=2):
        d = d.replace(year=d.year - 1)
    return d.isoformat()


def _after(strings, label):
    for i, s in enumerate(strings):
        if s.startswith(label):
            rest = s[len(label):].strip()
            return rest or (strings[i + 1] if i + 1 < len(strings) else "")
    return ""


def parse(html, today=None):
    soup = BeautifulSoup(html, "html.parser")
    jobs = []
    for a in soup.find_all("a", href=_JOB_HREF):
        title = a.get_text(" ", strip=True)
        if not title:
            continue
        # Climb to the whole card: the smallest ancestor that has the closing
        # date, without swallowing a neighbouring job.
        card = a
        while card.parent is not None and "Closes" not in card.get_text():
            if len(card.parent.find_all("a", href=_JOB_HREF)) > 1:
                break
            card = card.parent
        strings = [re.sub(r"\s+", " ", s) for s in card.stripped_strings]
        loc_at = next((i for i, s in enumerate(strings) if s.startswith("Location:")), None)
        org = strings[loc_at - 1] if loc_at and strings[loc_at - 1] != title else ""
        jobs.append({
            "title": title,
            "org": org,
            "location": ", ".join(p for p in [_after(strings, "Location:")] if p),
            "url": BASE_URL + a["href"],
            "posted_date": _day_month(_after(strings, "Date Placed:"), False, today),
            "deadline": _day_month(_after(strings, "Closes"), True, today),
            "text": " ".join(strings[1:loc_at]) if loc_at else "",
        })
    return jobs


def fetch():
    searches = [(q, p) for q in QUERIES for p in range(PAGES)]
    jobs, _ = fetch_each(
        searches,
        lambda s: parse(get(f"{BASE_URL}/search/", params={
            "keywords": s[0], "sortOrder": 1, "pageSize": 25, "startIndex": 1 + 25 * s[1],
        }).text),
        lambda s: f"{s[0]} p{s[1] + 1}",
    )
    return jobs
