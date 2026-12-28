"""Company and institute career pages, read through the public job-board APIs
their recruitment systems publish. To follow another employer, add one line.

Greenhouse: the name in boards.greenhouse.io/<name> or job-boards.greenhouse.io/<name>
SmartRecruiters: the name in careers.smartrecruiters.com/<name>
Every entry was confirmed live on 28 Dec 2026.
"""

from fetchutil import fetch_each, get

SOURCE_NAME = "Company career pages"
STRICT = True  # these list every vacancy, so keep only on-topic titles

GREENHOUSE = {
    # sequencing & genomics
    "ultimagenomics": "Ultima Genomics",
    "elementbiosciences": "Element Biosciences",
    "parsebiosciences": "Parse Biosciences",
    "twistbioscience": "Twist Bioscience",
    "natera": "Natera",
    "freenome": "Freenome",
    "billiontoone": "BillionToOne",
    # AI-driven biology & drug discovery
    "recursionpharmaceuticals": "Recursion",
    "isomorphiclabs": "Isomorphic Labs",
    "xairatherapeutics": "Xaira Therapeutics",
    "generatebiomedicines": "Generate Biomedicines",
    "lilasciences": "Lila Sciences",
    "noetik": "Noetik",
    "valohealth": "Valo Health",
    "formationbio": "Formation Bio",
    "flagshippioneeringinc": "Flagship Pioneering",
    "ginkgobioworks": "Ginkgo Bioworks",
    # research institutes
    "arcinstitute": "Arc Institute",
    "chanzuckerberginitiative": "Chan Zuckerberg Initiative",
    "altoslabs": "Altos Labs",
    "calicolabs": "Calico",
    # AI labs with life-science teams
    "anthropic": "Anthropic",
}
LIFE_SCI_ONLY = {"anthropic"}  # big general employers: keep only biology-related titles

SMARTRECRUITERS = {"Eurofins": "Eurofins"}


def parse_greenhouse(data, name, slug=""):
    jobs = []
    for j in data.get("jobs", []):
        depts = " ".join(str(m.get("value")) for m in (j.get("metadata") or []) if m.get("value"))
        jobs.append({
            "title": j.get("title") or "",
            "org": name,
            "location": (j.get("location") or {}).get("name") or "",
            "url": j.get("absolute_url") or "",
            "posted_date": (j.get("first_published") or j.get("updated_at") or "")[:10] or None,
            "deadline": (j.get("application_deadline") or "")[:10] or None,
            "text": f"life science {depts}" if slug not in LIFE_SCI_ONLY else "",
            "life_sci_only": slug in LIFE_SCI_ONLY,
        })
    return jobs


def parse_smartrecruiters(data, name, slug):
    return [{
        "title": j.get("name") or "",
        "org": name,
        "location": (j.get("location") or {}).get("fullLocation") or "",
        "url": f"https://jobs.smartrecruiters.com/{slug}/{j.get('id')}",
        "posted_date": (j.get("releasedDate") or "")[:10] or None,
        "text": "life science",
    } for j in data.get("content", [])]


def _one(item):
    kind, slug, name = item
    if kind == "gh":
        return parse_greenhouse(get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs").json(), name, slug)
    out = []
    for q in ("bioinformatics", "genomics", "machine learning"):
        url = f"https://api.smartrecruiters.com/v1/companies/{slug}/postings"
        out += parse_smartrecruiters(get(url, params={"q": q, "limit": 100}).json(), name, slug)
    return out


def fetch():
    items = [("gh", s, n) for s, n in GREENHOUSE.items()] + [("sr", s, n) for s, n in SMARTRECRUITERS.items()]
    jobs, _ = fetch_each(items, _one, lambda i: i[2])
    return jobs
