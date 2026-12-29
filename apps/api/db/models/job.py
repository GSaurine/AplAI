from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from apps.api.db.models.base import TimestampedModel, utcnow

if TYPE_CHECKING:
    from apps.api.db.models.application import Application
    from apps.api.db.models.contact import Contact
    from apps.api.db.models.score import ScoreResult


class JobListing(TimestampedModel, table=True):
    __tablename__ = "job_listing"

    source: str  # adzuna | remoteok | greenhouse | lever | rss | manual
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
    discovered_at: datetime = Field(default_factory=utcnow)

    dedupe_hash: str = Field(index=True, unique=True)

    applications: list["Application"] = Relationship(back_populates="job_listing")
    contacts: list["Contact"] = Relationship(back_populates="job_listing")
    score_results: list["ScoreResult"] = Relationship(back_populates="job_listing")
