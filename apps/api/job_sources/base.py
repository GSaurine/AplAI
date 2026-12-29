"""Common interface every job source connector implements.

Every connector -- an API-backed one (Adzuna, RemoteOK, ...) or the
manual-paste ingestion path -- returns the same NormalizedJobListing shape,
which is what lets discovery treat "the user pasted a job" and "the Adzuna
API returned a job" identically downstream.

Deliberately out of scope: connectors that scrape sites like LinkedIn or
Indeed. Doing so would violate those sites' Terms of Service and typically
requires bypassing bot detection -- see docs/job-source-guide.md.
"""

from abc import ABC, abstractmethod
from datetime import datetime

from pydantic import BaseModel


class JobSearchQuery(BaseModel):
    keywords: str | None = None
    location: str | None = None
    remote_only: bool = False
    # Adzuna-specific: which country's job market to search (2-letter code,
    # e.g. "us", "gb", "pt"). Overrides the connector's saved default for
    # this one search when set, so switching countries doesn't require
    # going into Settings each time.
    country: str | None = None


class SourceConfig(BaseModel):
    api_key: str | None = None
    extra: dict = {}


class NormalizedJobListing(BaseModel):
    source: str
    source_job_id: str | None = None
    title: str
    company: str
    location: str | None = None
    remote_type: str | None = None
    description_raw: str | None = None
    description_text: str
    url: str
    salary_min: int | None = None
    salary_max: int | None = None
    posted_at: datetime | None = None


class JobSourceConnector(ABC):
    source_name: str
    requires_api_key: bool

    @abstractmethod
    async def fetch_listings(self, query: JobSearchQuery, config: SourceConfig) -> list[NormalizedJobListing]: ...
