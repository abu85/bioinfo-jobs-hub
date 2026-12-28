"""Max Planck Society -- jobs RSS feed, keyword-filtered.

Verified live: https://www.mpg.de/feeds/jobs.rss is a clean, well-formed
RSS feed (confirmed 30 current items). It has no keyword-search parameter
though -- it's every open position across the whole Max Planck Society
(physics, chemistry, biology, humanities, everything) -- so STRICT is
set and relevance.py drops everything off topic.
"""

import time

import feedparser

from fetchutil import get

SOURCE_NAME = "Max Planck Society"
FEED_URL = "https://www.mpg.de/feeds/jobs.rss"

STRICT = True  # keep on-topic posts only; see relevance.py


def fetch():
    resp = get(FEED_URL)
    parsed = feedparser.parse(resp.content)
    if parsed.bozo and not parsed.entries:
        raise RuntimeError(f"Max Planck jobs feed did not parse: {parsed.bozo_exception}")

    jobs = []
    for entry in parsed.entries:
        title = entry.get("title", "")
        description = entry.get("description", "")
        posted = None
        if entry.get("published_parsed"):
            posted = time.strftime("%Y-%m-%d", entry.published_parsed)

        jobs.append({
            "title": title or "Untitled listing",
            "org": "Max Planck Society",
            "location": "Germany",
            "url": entry.get("link", ""),
            "posted_date": posted,
            "text": description,
        })

    return jobs
