import uuid
from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from apps.api.db.models.base import TimestampedModel, utcnow

if TYPE_CHECKING:
    from apps.api.db.models.email import EmailDraft
    from apps.api.db.models.job import JobListing
    from apps.api.db.models.profile import UserProfile
    from apps.api.db.models.score import ScoreResult

# Ordered pipeline statuses shared by both semi-auto and full-auto modes.
APPLICATION_STATUSES = (
    "discovered",
    "queued_review",
    "scored",
    "drafted",
    "pending_send",
    "sent",
    "responded",
    "interview",
    "offer",
    "rejected",
    "withdrawn",
)


class Application(TimestampedModel, table=True):
    __tablename__ = "application"

    job_listing_id: uuid.UUID = Field(foreign_key="job_listing.id", index=True)
    user_profile_id: uuid.UUID = Field(foreign_key="user_profile.id", index=True)
    status: str = Field(default="discovered", index=True)
    mode: str = Field(default="semi_auto")  # semi_auto | full_auto
    applied_at: str | None = None
    last_status_change_at: str = Field(default_factory=lambda: utcnow().isoformat())

    job_listing: "JobListing" = Relationship(back_populates="applications")
    user_profile: "UserProfile" = Relationship(back_populates="applications")
    events: list["ApplicationEvent"] = Relationship(back_populates="application")
    score_results: list["ScoreResult"] = Relationship(back_populates="application")
    email_drafts: list["EmailDraft"] = Relationship(back_populates="application")


class ApplicationEvent(TimestampedModel, table=True):
    __tablename__ = "application_event"

    application_id: uuid.UUID = Field(foreign_key="application.id", index=True)
    from_status: str | None = None
    to_status: str
    actor: str = Field(default="user")  # user | system | scheduler
    note: str | None = None

    application: Application = Relationship(back_populates="events")
