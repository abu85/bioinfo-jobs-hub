"""Institutes that recruit through Workday (EMBL / EMBL-EBI, Wellcome Sanger).

The pages are drawn by JavaScript, but they load their list from a JSON
endpoint on the same host, which is what this calls. The boards themselves
were confirmed live on 28 Dec 2026 (EMBL 31 open jobs, Sanger 6) and EMBL's
robots.txt allows them; the JSON endpoint is undocumented, so if Workday
changes it this source will report a failure and nothing else breaks.

To add one: https://<tenant>.<host>.myworkdayjobs.com/<site>
"""

import re
from datetime import date, timedelta

from fetchutil import fetch_each, post_json

SOURCE_NAME = "EMBL & Sanger"
STRICT = True
BOARDS = [
    # (tenant, host, site, organisation)
    ("embl", "wd103", "EMBL", "EMBL / EMBL-EBI"),
    ("sanger", "wd103", "WellcomeSangerInstitute", "Wellcome Sanger Institute"),
]
MAX_JOBS = 100


def _posted(text, today=None):
    today = today or date.today()
    t = (text or "").lower()
    if "today" in t:
        return today.isoformat()
    if "yesterday" in t:
        return (today - timedelta(days=1)).isoformat()
    m = re.search(r"(\d+)(\+?) days? ago", t)
    # "30+ days ago" has no exact date, so leave it unknown
    return (today - timedelta(days=int(m[1]))).isoformat() if m and not m[2] else None


def parse(data, base, site, org, today=None):
    return [{
        "title": p.get("title") or "",
        "org": org,
        "location": p.get("locationsText") or "",
        "url": f"{base}/en-US/{site}{p['externalPath']}",
        "posted_date": _posted(p.get("postedOn"), today),
        "text": "life science",
    } for p in data.get("jobPostings", []) if p.get("externalPath")]


def _one(board):
    tenant, host, site, org = board
    base = f"https://{tenant}.{host}.myworkdayjobs.com"
    jobs = []
    for offset in range(0, MAX_JOBS, 20):
        data = post_json(f"{base}/wday/cxs/{tenant}/{site}/jobs",
                         {"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": ""}).json()
        page = parse(data, base, site, org)
        jobs += page
        if len(page) < 20:
            break
    return jobs


def fetch():
    jobs, _ = fetch_each(BOARDS, _one, lambda b: b[3])
    return jobs
