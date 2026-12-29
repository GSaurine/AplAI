"""Detects which applicant tracking system (ATS) hosts a job listing, from
its URL, so the app knows whether it can fetch that job's application-form
questions.

Verified live against real boards (see docs/job-source-guide.md):
- Greenhouse's Job Board API (boards-api.greenhouse.io) is fully public for
  reads, including the application question schema (?questions=true) --
  no API key needed. Only *submitting* an application requires an
  employer-issued key, which we don't have and can't get.
- Lever's public Postings API (api.lever.co/v1/postings) now returns 401
  Unauthorized even for reads, despite older docs describing it as public.
  So Lever job pages are detected (for labeling) but questions can't be
  fetched from them right now.
"""

import re
from typing import Literal, NamedTuple

ATSName = Literal["greenhouse", "lever"]

_GREENHOUSE_RE = re.compile(
    r"(?:job-boards|boards)\.greenhouse\.io/(?P<token>[\w-]+)/jobs/(?P<job_id>\d+)"
)
_LEVER_RE = re.compile(r"jobs\.lever\.co/(?P<site>[\w-]+)/(?P<posting_id>[\w-]+)")


class ATSMatch(NamedTuple):
    ats: ATSName
    identifiers: dict[str, str]


def detect_ats(url: str) -> ATSMatch | None:
    if not url:
        return None

    match = _GREENHOUSE_RE.search(url)
    if match:
        return ATSMatch(ats="greenhouse", identifiers={"token": match["token"], "job_id": match["job_id"]})

    match = _LEVER_RE.search(url)
    if match:
        return ATSMatch(ats="lever", identifiers={"site": match["site"], "posting_id": match["posting_id"]})

    return None
