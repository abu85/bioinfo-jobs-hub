"""Shared parser for job boards on the Madgex platform (Nature Careers,
Science Careers). Both expose /jobsrss/?keywords=<q>. Titles arrive as
"<Organisation>: <Job title>"."""

import re
import time

import feedparser

from fetchutil import fetch_each, get

QUERIES = ["bioinformatics", "computational biology", "genomics", "machine learning biology"]


def split_title(title):
    org, sep, rest = title.partition(": ")
    if sep and len(org) < 110 and rest:
        return org.strip(), rest.strip()
    return "", title


def parse_feed(content):
    parsed = feedparser.parse(content)
    if parsed.bozo and not parsed.entries:
        raise RuntimeError(f"feed did not parse: {parsed.bozo_exception}")
    jobs = []
    for entry in parsed.entries:
        org, title = split_title(entry.get("title", ""))
        desc = re.sub(r"\s+", " ", entry.get("description", "")).strip()
        # The location is the tail of the free-text summary: "..., Maryland (US)"
        m = re.search(r"([A-ZÀ-Þ][\w'’.-]+(?:[ -][A-ZÀ-Þ][\w'’.-]+){0,2}(?:, [\w '’.()-]{2,40}?)? \([A-Z]{2}\))$", desc)
        if not m:
            m = re.search(r"(?:^|[.…:] )([A-ZÀ-Þ][^.:…]{2,45}, [A-ZÀ-Þ][\w ]{1,30})$", desc)
        posted = entry.get("published_parsed")
        jobs.append({
            "title": title,
            "org": org,
            "location": m.group(1) if m else "",
            "url": entry.get("link", ""),
            "posted_date": time.strftime("%Y-%m-%d", posted) if posted else None,
            "text": desc,
        })
    return jobs


def fetch(base_url):
    jobs, _ = fetch_each(
        QUERIES,
        lambda q: parse_feed(get(base_url, params={"keywords": q}).content),
        lambda q: q,
    )
    return jobs
