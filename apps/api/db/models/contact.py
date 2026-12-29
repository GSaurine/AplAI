import uuid
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship

from apps.api.db.models.base import TimestampedModel

if TYPE_CHECKING:
    from apps.api.db.models.job import JobListing


class Contact(TimestampedModel, table=True):
    __tablename__ = "contact"

    job_listing_id: uuid.UUID | None = Field(default=None, foreign_key="job_listing.id", index=True)
    company: str | None = None
    name: str
    title: str | None = None
    email: str | None = None
    linkedin_url: str | None = None
    # Only ever populated by the user or from a job listing's own published
    # metadata -- never by scraping a third-party site.
    source: str = Field(default="manual")  # user_pasted | listing_metadata | manual
    confidence: str = Field(default="inferred")  # verified | inferred
    notes: str | None = None

    job_listing: Optional["JobListing"] = Relationship(back_populates="contacts")
