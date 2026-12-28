"""Adzuna -- official aggregator API covering 19 countries (optional).

Needs a free key from https://developer.adzuna.com. Add ADZUNA_APP_ID and
ADZUNA_APP_KEY under Settings > Secrets and variables > Actions. Without
them this source is skipped quietly.
"""

import os
import re

from fetchutil import SourceSkipped, fetch_each, get

SOURCE_NAME = "Adzuna"
STRICT = True
COUNTRIES = {
    "gb": "UK", "us": "USA", "de": "Germany", "fr": "France", "nl": "Netherlands", "be": "Belgium",
    "at": "Austria", "ch": "Switzerland", "es": "Spain", "it": "Italy", "pl": "Poland", "ca": "Canada",
    "au": "Australia", "nz": "New Zealand", "sg": "Singapore", "in": "India", "za": "South Africa",
    "br": "Brazil", "mx": "Mexico",
}


def parse(data, country):
    return [{
        "title": re.sub(r"</?strong>", "", j.get("title") or ""),
        "org": (j.get("company") or {}).get("display_name") or "",
        "location": ", ".join(p for p in [(j.get("location") or {}).get("display_name"), country] if p),
        "url": j.get("redirect_url") or "",
        "posted_date": (j.get("created") or "")[:10] or None,
        "text": j.get("description") or "",
    } for j in data.get("results", [])]


def fetch():
    app_id, app_key = os.environ.get("ADZUNA_APP_ID"), os.environ.get("ADZUNA_APP_KEY")
    if not (app_id and app_key):
        raise SourceSkipped("no ADZUNA_APP_ID / ADZUNA_APP_KEY set")

    def one(code):
        # Never let the key reach a log line or the public status file.
        try:
            resp = get(f"https://api.adzuna.com/v1/api/jobs/{code}/search/1", params={
                "app_id": app_id, "app_key": app_key, "results_per_page": 50, "max_days_old": 30,
                "what_or": "bioinformatics bioinformatician genomics", "sort_by": "date",
            })
        except Exception as exc:  # noqa: BLE001
            status = getattr(getattr(exc, "response", None), "status_code", "no response")
            raise RuntimeError(f"request failed ({status})") from None
        return parse(resp.json(), COUNTRIES[code])

    jobs, _ = fetch_each(list(COUNTRIES), one, lambda c: COUNTRIES[c])
    return jobs
