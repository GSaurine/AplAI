import uuid
from typing import TYPE_CHECKING

from sqlmodel import JSON, Column, Field, Relationship

from apps.api.db.models.base import TimestampedModel

if TYPE_CHECKING:
    from apps.api.db.models.application import Application
    from apps.api.db.models.job import JobListing


class ScoreResult(TimestampedModel, table=True):
    __tablename__ = "score_result"

    application_id: uuid.UUID = Field(foreign_key="application.id", index=True)
    job_listing_id: uuid.UUID = Field(foreign_key="job_listing.id", index=True)
    provider: str
    model_name: str
    fit_score: int  # 0-100
    rationale_text: str
    matched_skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    missing_skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    parse_degraded: bool = Field(default=False)

    application: "Application" = Relationship(back_populates="score_results")
    job_listing: "JobListing" = Relationship(back_populates="score_results")
