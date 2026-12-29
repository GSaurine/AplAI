import uuid
from datetime import date, datetime

from sqlmodel import JSON, Column, Field

from apps.api.db.models.base import TimestampedModel


class SharePreset(TimestampedModel, table=True):
    __tablename__ = "share_preset"

    name: str
    template: str  # wrapped_summary | weekly_streak | response_rate
    date_range_start: date
    date_range_end: date
    # Explicit opt-in flags. Defaults are conservative: only aggregate counts
    # are shown; nothing that could identify a company, role, or recruiter
    # contact is included unless the user turns it on here.
    visibility_flags: dict = Field(
        default_factory=lambda: {
            "show_company_names": False,
            "show_role_titles": False,
            "show_exact_numbers": True,
        },
        sa_column=Column(JSON),
    )


class StatSnapshot(TimestampedModel, table=True):
    __tablename__ = "stat_snapshot"

    share_preset_id: uuid.UUID = Field(foreign_key="share_preset.id", index=True)
    computed_stats: dict = Field(default_factory=dict, sa_column=Column(JSON))
    rendered_image_path: str | None = None
    generated_at: datetime
