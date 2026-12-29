import uuid
from typing import TYPE_CHECKING

from sqlmodel import JSON, Column, Field, Relationship

from apps.api.db.models.base import TimestampedModel

if TYPE_CHECKING:
    from apps.api.db.models.application import Application


class UserProfile(TimestampedModel, table=True):
    __tablename__ = "user_profile"

    full_name: str
    email: str
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    summary: str | None = None

    linkedin_url: str | None = None
    portfolio_url: str | None = None
    github_url: str | None = None
    work_authorization: str | None = None
    willing_to_relocate: bool | None = None

    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    years_experience: float | None = None
    desired_roles: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    desired_locations: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    salary_expectation_min: int | None = None
    salary_expectation_max: int | None = None
    remote_preference: str | None = None

    # Each entry: {company, title, location, start_date, end_date, current, description}
    work_experience: list[dict] = Field(default_factory=list, sa_column=Column(JSON))
    # Each entry: {school, degree, field_of_study, start_date, end_date}
    education: list[dict] = Field(default_factory=list, sa_column=Column(JSON))

    raw_cv_text: str | None = None

    cv_documents: list["CVDocument"] = Relationship(back_populates="user_profile")
    cover_letter_documents: list["CoverLetterDocument"] = Relationship(back_populates="user_profile")
    applications: list["Application"] = Relationship(back_populates="user_profile")


class CVDocument(TimestampedModel, table=True):
    __tablename__ = "cv_document"

    user_profile_id: uuid.UUID = Field(foreign_key="user_profile.id", index=True)
    filename: str
    file_path: str
    mime_type: str
    parsed_text: str | None = None
    parse_status: str = Field(default="pending")  # pending | success | failed

    user_profile: UserProfile = Relationship(back_populates="cv_documents")


class CoverLetterDocument(TimestampedModel, table=True):
    """A reusable cover letter file (PDF/DOCX) the user has already written --
    unlike CVDocument, this is never AI-parsed, just stored so it can be
    attached when applying to jobs."""

    __tablename__ = "cover_letter_document"

    user_profile_id: uuid.UUID = Field(foreign_key="user_profile.id", index=True)
    filename: str
    file_path: str
    mime_type: str

    user_profile: UserProfile = Relationship(back_populates="cover_letter_documents")
