# Bioinfo Jobs Hub

A static GitHub Pages site aggregating worldwide bioinformatics job postings, plus curated pages of training materials and bioinformatics infrastructure worldwide. The jobs feed updates itself automatically every night via GitHub Actions — no server, no database, no build step.

**Live site:** enable GitHub Pages (Settings → Pages → Deploy from branch → `main` / `/ (root)`) after pushing this repo, then it'll be at `https://<your-username>.github.io/<repo-name>/`.

## How it works

```
scraper/run.py  →  data/jobs.json + data/last_updated.json  →  index.html reads them client-side
        ↑ runs nightly via .github/workflows/update-jobs.yml (GitHub Actions cron)
```

No backend: the site is plain HTML/CSS/JS, and the only "dynamic" part is a JSON file that a scheduled GitHub Actions job overwrites and commits every night. GitHub Pages redeploys automatically on every push to `main`.

## Training materials

`training.html` is now auto-updated too, the same way the jobs board is:

```
scraper/run_training.py  →  data/training.json + data/training_last_updated.json  →  training.html reads them client-side
```

Source: [Glittr.org](https://glittr.org/api/list), a structured, actively maintained API of ~840 bioinformatics/data-science training repositories organised as category → topic → repository. It's also literally what generates the [SIB Training Collection](https://github.com/sib-swiss/training-collection)'s own README (see their `scripts/create_collection_from_rest_api.py`), so scraping it directly goes to the source rather than re-deriving from a page that itself re-derives from it.

To keep the page from being an 800-item wall, `scraper/training_sources/glittr.py` keeps only the top `MAX_PER_TOPIC` (8) repos per topic by GitHub star count, with a `MIN_STARS` (5) floor — both easy to tune in that file.

Run it the same way as the jobs scraper: `python scraper/run_training.py` from the repo root (after `pip install -r scraper/requirements.txt`). It's wired into the same nightly GitHub Actions workflow as a second step.

## Job sources

| Source | Method |
|---|---|
| EMBL / EMBL-EBI and Wellcome Sanger | Workday's JSON endpoint (undocumented, so it may change) |
| Company career pages (22 Greenhouse boards plus Eurofins) | Public Greenhouse and SmartRecruiters APIs; edit `company_boards.py` to add more |
| SciLifeLab, EuroScienceJobs, jobRxiv, bioinformatics.org, jobs.ac.uk | HTML |
| Platsbanken (Sweden) | Official JobTech API |
| Max Planck Society, Nature Careers, Science Careers | RSS |
| Himalayas (remote jobs) | Open search API |
| Adzuna (19 countries), USAJOBS | Official APIs, **optional**: need free keys |

**Optional keys.** Under Settings > Secrets and variables > Actions, add `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` (from developer.adzuna.com), and/or `USAJOBS_EMAIL` and `USAJOBS_API_KEY` (from developer.usajobs.gov). Without them those sources are skipped.

**Deliberately not scraped:** LinkedIn, Indeed, Academic Positions and PostdocJobs.com block automation. EURAXESS was dropped in December 2026: its robots.txt disallows `/jobs/*` and parameterised searches, and it ignored the keyword, so it was returning unrelated posts. All are linked under "More job sites" instead.

**Relevance.** `scraper/relevance.py` tags every job by topic and career level, and marks it strong or weak. The site hides weak matches unless the visitor ticks "Include loosely related".

A job stays listed while its source still shows it and its deadline hasn't passed. If a source breaks, its last good jobs stay up for 14 days.

## Adding a new source

1. Create `scraper/sources/<name>.py` with a `SOURCE_NAME` string and a `fetch()` function returning a list of dicts: `{title, org, location, url, posted_date, deadline, text, tags}` (only `title` and `url` are required; `text` is used for relevance, not shown). Set `STRICT = True` if the source lists jobs from every field.
2. Add it to the `SOURCES` list in `scraper/run.py`.
3. Test locally: `pip install -r scraper/requirements.txt && python scraper/run.py`, then check `data/jobs.json`.

## Local testing

`pip install -r scraper/requirements.txt`, then `python -m unittest discover -s scraper/tests` (offline) and `python scraper/run.py` (live).

## Update schedule

Nightly at 23:00 UTC (00:00 CET). GitHub Actions cron is UTC-only and doesn't observe daylight saving, so this drifts to 01:00 CEST in summer. If exact midnight Europe/Stockholm year-round ever matters, the fix is to schedule two cron triggers (22:00 and 23:00 UTC) and have `run.py` check the current Europe/Stockholm hour via `zoneinfo` at the top, exiting early if it isn't the "right" one for the current season — not built now since it's unneeded precision for a once-a-night job.

## Pages

- `index.html` — the auto-updated jobs board.
- `training.html` — the auto-updated training-materials list (see "Training materials" above; source is Glittr.org, not hand-maintained).
- `infrastructure.html` — searchable directory, read from `data/infrastructure.csv`. To add an entry, add a row. The `source` column records where each entry came from.

The "More job sites" list is in `data/job_sites.json`; `{q}` in a URL is replaced by the chosen search.

## Link checks

`.github/workflows/check-links.yml` tests every directory and job-site link on Sundays and whenever either file changes. A link that fails twice in a row is dimmed on the site. Nothing is deleted automatically.
