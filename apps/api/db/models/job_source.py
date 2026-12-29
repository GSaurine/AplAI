from sqlmodel import Field

from apps.api.db.models.base import TimestampedModel


class JobSourceConfig(TimestampedModel, table=True):
    """Credentials for a polled, API-backed job source (e.g. Adzuna). Not
    every connector needs one -- RemoteOK requires no credentials at all and
    is always active."""

    __tablename__ = "job_source_config"

    source: str = Field(unique=True)  # e.g. "adzuna"
    app_id: str | None = None
    encrypted_app_key: str | None = None
    default_country: str = Field(default="us")
    is_active: bool = Field(default=True)
