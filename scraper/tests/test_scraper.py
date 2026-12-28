"""Offline tests. Samples follow the structure seen live on 28 Dec 2026."""
import csv
import json
import sys
import tempfile
import types
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scraper"))

import run  # noqa: E402
from fetchutil import SourceSkipped, fetch_each  # noqa: E402
from relevance import classify, level_of  # noqa: E402
from sources import (  # noqa: E402
    _madgex, adzuna, bioinformatics_org, company_boards, himalayas, jobs_ac_uk, platsbanken, scilifelab,
    workday_institutes,
)

TODAY = date(2026, 12, 28)


class Relevance(unittest.TestCase):
    def test_on_topic(self):
        for title, topic in [
            ("Senior Bioinformatician | Analysis of Variant Effect", "Bioinformatics"),
            ("Professor i bioinformatik", "Bioinformatics"),
            ("Computational Postdoctoral Fellow", "Bioinformatics"),
            ("Bioinformatics Application Scientist, NGS - AMER", "NGS & sequencing"),
            ("Postdoctoral Researcher in Machine Learning for Cancer Modelling", "AI & machine learning"),
            ("Agentic AI Engineer, Drug Discovery", "LLM & agentic AI"),
            ("LLM Engineer", "LLM & agentic AI"),
            ("Postdoctoral Fellow | Generative Genomics", "LLM & agentic AI"),
        ]:
            topics, rel = classify(title)
            self.assertIn(topic, topics, title)
            self.assertEqual(rel, "strong", title)

    def test_off_topic(self):
        for title in ["Caretaker", "HR Trainee", "Senior Legal Counsel", "Internal Auditor",
                      "Postdoctoral Researcher in deep reflection seismic imaging", "Maintenance technician"]:
            self.assertIsNone(classify(title)[1], title)
        self.assertEqual(classify("PhD in machine learning for power systems")[1], "weak")

    def test_levels(self):
        for title, level in [
            ("PhD student in genomics", "PhD"), ("Doctoral student in machine learning", "PhD"),
            ("PhD Studentship: pericytes", "PhD"), ("Postdoc in population genomics", "Postdoc"),
            ("Research Fellow - Cancer and Genomics", "Postdoc"), ("Assistant Professor", "Faculty / PI"),
            ("Bioinformatics Software Engineer", "Staff / industry"), ("Internal Auditor", "Staff / industry"),
            ("Prototyping Intern", "Internship / trainee"),
        ]:
            self.assertEqual(level_of(title), level, title)


class Parsers(unittest.TestCase):
    def test_scilifelab_title_not_glued(self):
        html = ('<a href="https://www.scilifelab.se/career/researcher-5/"><h3>Researcher</h3><p>University of Gothenburg</p>'
                '<p><b>Application deadline:</b> <span>January 18, 2027</span></p><span>Read</span></a>'
                '<a href="https://www.scilifelab.se/career/">All</a>')
        jobs = scilifelab.parse(html)
        self.assertEqual(len(jobs), 1)
        self.assertEqual((jobs[0]["title"], jobs[0]["org"], jobs[0]["deadline"]),
                         ("Researcher", "University of Gothenburg", "2027-01-18"))

    def test_jobs_ac_uk(self):
        def card(i, title, dept, org, placed, closes):
            return (f'<div><div><a href="/job/{i}/x">{title}</a><div>{dept}</div><div>{org}</div><div>Location: Oxford</div>'
                    f'<div><strong>Salary:</strong> £50,067</div><div><strong>Date Placed:</strong> {placed}</div></div>'
                    f'<div><div><span>Closes</span><span>{closes}</span></div></div></div>')
        jobs = jobs_ac_uk.parse("<div>" + card("DTZ130", "Bioinformatician", "NDORMS", "University of Oxford", "15 Dec", "06 Jan")
                                + card("DTL130", "PhD", "Sci", "University of Exeter", "28 Oct", "31 Dec") + "</div>", TODAY)
        self.assertEqual(len(jobs), 2)
        a, b = jobs
        self.assertEqual((a["org"], a["location"], a["posted_date"], a["deadline"]),
                         ("University of Oxford", "Oxford", "2026-12-15", "2027-01-06"))
        self.assertEqual((b["org"], b["posted_date"], b["deadline"]), ("University of Exeter", "2026-10-28", "2026-12-31"))

    def test_madgex(self):
        rss = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>x</title><item>
        <title>Ellison Institute of Technology: (Senior) Bioinformatician, Regulatory Genomics</title>
        <description>Competitive salary: Ellison Institute of Technology: We are seeking a Bioinformatician to work in close... Oxford, Oxfordshire</description>
        <link>https://jobs.sciencecareers.org/job/681666/x/?TrackID=9&amp;utm_source=rss</link>
        <pubDate>Fri, 18 Dec 2026 05:00:00 -0500</pubDate></item></channel></rss>"""
        j = _madgex.parse_feed(rss)[0]
        self.assertEqual((j["org"], j["title"]), ("Ellison Institute of Technology", "(Senior) Bioinformatician, Regulatory Genomics"))
        self.assertEqual((j["posted_date"], j["location"]), ("2026-12-18", "Oxford, Oxfordshire"))

    def test_json_sources(self):
        p = platsbanken.parse({"hits": [{
            "headline": "Professor i bioinformatik", "webpage_url": "https://arbetsformedlingen.se/platsbanken/annonser/31865458",
            "application_deadline": "2027-03-15T23:59:59", "publication_date": "2026-12-17T13:03:09",
            "employer": {"name": "Sveriges Lantbruksuniversitet"}, "workplace_address": {"municipality": "Uppsala"},
            "description": {"text": "..."}}]})[0]
        self.assertEqual((p["location"], p["deadline"]), ("Uppsala, Sweden", "2027-03-15"))
        h = himalayas.parse({"jobs": [{"title": "Bioinformatics Specialist", "companyName": "M", "locationRestrictions": [],
                                       "guid": "https://himalayas.app/x", "pubDate": 1796852774, "expiryDate": 1802036773}]})[0]
        self.assertEqual((h["location"], h["posted_date"]), ("Remote (Worldwide)", "2026-12-09"))
        g = company_boards.parse_greenhouse({"jobs": [{
            "title": "AI Scientist, Computational Protein Design", "absolute_url": "https://job-boards.greenhouse.io/x/jobs/1",
            "location": {"name": "South San Francisco"}, "first_published": "2025-10-24T15:53:45-04:00",
            "metadata": [{"value": "Computational Protein Design"}], "application_deadline": None}]}, "Xaira", "xairatherapeutics")[0]
        self.assertEqual(g["posted_date"], "2025-10-24")
        w = workday_institutes.parse({"jobPostings": [{"title": "Ensembl Microbes Bioinformatician", "externalPath": "/job/H/B_JR4343",
                                                       "locationsText": "Hinxton", "postedOn": "Posted 10 Days Ago"}]},
                                     "https://embl.wd103.myworkdayjobs.com", "EMBL", "EMBL", TODAY)[0]
        self.assertEqual((w["url"], w["posted_date"]),
                         ("https://embl.wd103.myworkdayjobs.com/en-US/EMBL/job/H/B_JR4343", "2026-12-18"))
        self.assertIsNone(workday_institutes._posted("Posted 30+ Days Ago", TODAY))

    def test_forum_title(self):
        self.assertEqual(bioinformatics_org.split_title("Opportunity: Associate Researcher @ Lund University -- Lund, Sweden"),
                         ("Associate Researcher", "Lund University", "Lund, Sweden"))
        self.assertEqual(bioinformatics_org.split_title("Opportunity: Principal Scientist -- Informatics @ Syngene -- Bangalore, India"),
                         ("Principal Scientist -- Informatics", "Syngene", "Bangalore, India"))

    def test_optional_key_never_leaks(self):
        import os
        for k in ("ADZUNA_APP_ID", "ADZUNA_APP_KEY"):
            os.environ.pop(k, None)
        with self.assertRaises(SourceSkipped):
            adzuna.fetch()

    def test_fetch_each(self):
        def f(x):
            if x == 2:
                raise ValueError("no")
            return [x]
        self.assertEqual(fetch_each([1, 2, 3], f, str)[0], [1, 3])
        with self.assertRaises(RuntimeError):
            fetch_each([2], f, str)


def source(name, jobs=None, error=None, **attrs):
    def fetch():
        if error:
            raise error
        return jobs
    return types.SimpleNamespace(SOURCE_NAME=name, fetch=fetch, **attrs)


class Orchestrator(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        run.JOBS_PATH, run.META_PATH = Path(self.dir.name) / "jobs.json", Path(self.dir.name) / "meta.json"
        self.today = datetime.now(timezone.utc).date()

    def tearDown(self):
        self.dir.cleanup()

    def day(self, n):
        return (self.today + timedelta(days=n)).isoformat()

    def jobs(self):
        return json.loads(run.JOBS_PATH.read_text())

    def test_long_running_ad_keeps_first_seen(self):
        run.JOBS_PATH.write_text(json.dumps([{"title": "Bioinformatician", "url": "https://a.org/1", "source": "A", "first_seen": self.day(-80)}]))
        run.run([source("A", [{"title": "Bioinformatician", "url": "https://a.org/1"}])])
        self.assertEqual(self.jobs()[0]["first_seen"], self.day(-80))

    def test_filters_dedupes_and_expires(self):
        run.run([
            source("A", [
                {"title": "Senior Bioinformatician, Regulatory Genomics", "org": "Ellison Institute", "location": "Oxford", "url": "https://a.org/1?utm_source=x"},
                {"title": "Bioinformatician closed", "url": "https://a.org/2", "deadline": self.day(-1)},
                {"title": "Bioinformatician bad link", "url": "javascript:alert(1)"},
            ]),
            source("B", [{"title": "Senior Bioinformatician, Regulatory Genomics", "org": "Ellison Institute of Technology",
                          "location": "Oxford, Oxfordshire", "url": "https://b.org/9", "deadline": self.day(9)}]),
            source("C", [{"title": "Caretaker", "url": "https://c.org/1"}, {"title": "Genomics Analyst", "url": "https://c.org/2"}], STRICT=True),
        ])
        jobs = self.jobs()
        self.assertEqual({j["title"] for j in jobs}, {"Senior Bioinformatician, Regulatory Genomics", "Genomics Analyst"})
        merged = next(j for j in jobs if j["source"] == "A")
        self.assertEqual((merged["url"], merged["also_on"], merged["deadline"]), ("https://a.org/1", ["B"], self.day(9)))

    def test_same_title_different_place_is_kept(self):
        t = "Postdoctoral Fellow in Computational Biology"
        run.run([source("A", [{"title": t, "org": "X", "location": "Boston", "url": "https://a.org/1"}]),
                 source("B", [{"title": t, "org": "Y", "location": "Lund", "url": "https://b.org/1"}])])
        self.assertEqual(len(self.jobs()), 2)

    def test_broken_and_skipped_sources(self):
        run.JOBS_PATH.write_text(json.dumps([
            {"title": "Recent", "url": "https://a.org/1", "source": "A", "first_seen": self.day(-60), "last_seen": self.day(-2)},
            {"title": "Stale", "url": "https://a.org/2", "source": "A", "first_seen": self.day(-60), "last_seen": self.day(-30)}]))
        # older records have no topics; dedupe must cope with them
        for j in (data := json.loads(run.JOBS_PATH.read_text())):
            j.update(org="", location="", topics=[], relevance="strong")
        run.JOBS_PATH.write_text(json.dumps(data))
        run.run([source("A", error=RuntimeError("down")), source("K", error=SourceSkipped("no key"))])
        self.assertEqual([j["title"] for j in self.jobs()], ["Recent"])
        meta = json.loads(run.META_PATH.read_text())["sources"]
        self.assertEqual(meta["A"]["status"], "fail")
        self.assertNotIn("K", meta)


class Data(unittest.TestCase):
    def test_directory(self):
        with open(ROOT / "data" / "infrastructure.csv", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        urls = [r["url"] for r in rows]
        self.assertEqual(len(urls), len(set(urls)))
        for r in rows:
            self.assertTrue(r["name"] and r["country"] and r["region"] and r["type"] and r["description"], r)
            self.assertTrue(r["url"].startswith(("http://", "https://")), r)

    def test_job_sites(self):
        data = json.loads((ROOT / "data" / "job_sites.json").read_text(encoding="utf-8"))
        urls = [s["url"] for g in data["groups"] for s in g["sites"]]
        self.assertEqual(len(urls), len(set(urls)))


if __name__ == "__main__":
    unittest.main()
