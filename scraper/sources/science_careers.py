"""Science Careers (AAAS) -- RSS search feed (Madgex platform).

Checked live 28 Dec 2026: 56 matches for "bioinformatics", 20 per feed.
The feed localises to the caller's country; GitHub's runners are in the US.
"""

from sources import _madgex

SOURCE_NAME = "Science Careers"


def fetch():
    return _madgex.fetch("https://jobs.sciencecareers.org/jobsrss/")
