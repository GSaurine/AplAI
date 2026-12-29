import uuid
from datetime import datetime

from pydantic import BaseModel


class JobPasteRequest(BaseModel):
    text_or_url: str


class JobSearchRequest(BaseModel):
    keywords: str | None = None
    location: str | None = None
    remote_only: bool = False
    # Adzuna only: 2-letter country code for this search. Falls back to the
    # saved Adzuna default_country when omitted.
    country: str | None = None


class ConnectorErrorRead(BaseModel):
    source: str
    message: str


class JobListingRead(BaseModel):
    id: uuid.UUID
    source: str
    source_job_id: str | None = None
    title: str
    company: str
    location: str | None = None
    remote_type: str | None = None
    description_text: str
    url: str
    salary_min: int | None = None
    salary_max: int | None = None
    posted_at: datetime | None = None
    discovered_at: datetime


class JobSearchResponse(BaseModel):
    jobs: list[JobListingRead]
    errors: list[ConnectorErrorRead] = []
