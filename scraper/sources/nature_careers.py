"""Nature Careers -- RSS search feed (Madgex platform)."""

from sources import _madgex

SOURCE_NAME = "Nature Careers"


def fetch():
    return _madgex.fetch("https://www.nature.com/naturecareers/jobsrss/")
