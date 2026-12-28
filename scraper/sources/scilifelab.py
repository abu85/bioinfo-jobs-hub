"""SciLifeLab -- careers listing page (static HTML).

Each posting is one link whose text nodes are: title, employer,
"Application deadline:", the date, "Read". They have to be read separately;
joining them glues the employer and deadline onto the title.
"""

import re

from bs4 import BeautifulSoup
from dateutil import parser as dateparser

from fetchutil import get

SOURCE_NAME = "SciLifeLab"
LIST_URL = "https://www.scilifelab.se/career/"

_POSTING_HREF = re.compile(r"^https://www\.scilifelab\.se/career/[^/]+/?$")


def _date(text):
    try:
        return dateparser.parse(text).date().isoformat()
    except (ValueError, OverflowError):
        return None


def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    jobs, seen = [], set()
    for a in soup.find_all("a", href=_POSTING_HREF):
        href = a["href"].rstrip("/") + "/"
        if href == LIST_URL or href in seen:
            continue
        seen.add(href)
        parts = [re.sub(r"\s+", " ", s) for s in a.stripped_strings]
        if not parts:
            parts = [href.rstrip("/").rsplit("/", 1)[-1].replace("-", " ").title()]

        deadline, org = None, ""
        for i, s in enumerate(parts):
            if s.lower().startswith("application deadline"):
                tail = s.partition(":")[2].strip() or (parts[i + 1] if i + 1 < len(parts) else "")
                deadline = _date(tail)
                org = parts[i - 1] if i >= 2 else ""
                break
        jobs.append({
            "title": parts[0],
            "org": org or "SciLifeLab",
            "location": "Sweden",
            "url": href,
            "posted_date": None,
            "deadline": deadline,
        })
    return jobs


def fetch():
    return parse(get(LIST_URL).text)
