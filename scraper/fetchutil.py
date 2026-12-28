"""Shared HTTP helpers for source scrapers: ordinary headers and a short
timeout, so one hanging site can't stall the whole nightly run.

Named `fetchutil` rather than `http` deliberately -- a same-named local
module would shadow Python's stdlib `http` package.
"""

import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
TIMEOUT = 20


class SourceSkipped(Exception):
    """Raised by a source that is switched off (e.g. no API key configured)."""


def get(url, headers=None, **kwargs):
    resp = requests.get(url, headers={**HEADERS, **(headers or {})}, timeout=TIMEOUT, **kwargs)
    resp.raise_for_status()
    return resp


def post_json(url, payload):
    resp = requests.post(
        url, json=payload, timeout=TIMEOUT,
        headers={**HEADERS, "Accept": "application/json"},
    )
    resp.raise_for_status()
    return resp


def fetch_each(items, fetch_one, label):
    """Run fetch_one over items, tolerating individual failures.

    Returns (jobs, problems). Raises only if every single item failed, so a
    board that moved doesn't take its whole source down -- but a real outage
    still shows up as a failure.
    """
    jobs, problems = [], []
    for item in items:
        try:
            jobs.extend(fetch_one(item))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{label(item)}: {exc}")
            print(f"  [warn] {label(item)}: {exc}")
    if problems and len(problems) == len(items):
        raise RuntimeError("; ".join(problems)[:300])
    return jobs, problems
