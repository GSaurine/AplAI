import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship

from apps.api.db.models.base import TimestampedModel, utcnow

if TYPE_CHECKING:
    from apps.api.db.models.application import Application
    from apps.api.db.models.contact import Contact


class EmailAccount(TimestampedModel, table=True):
    __tablename__ = "email_account"

    label: str
    backend_type: str  # smtp | gmail_oauth
    from_address: str
    encrypted_credentials: str
    daily_send_limit: int = Field(default=25)
    per_domain_cooldown_minutes: int = Field(default=60)
    is_active: bool = Field(default=True)


class EmailDraft(TimestampedModel, table=True):
    __tablename__ = "email_draft"

    application_id: uuid.UUID = Field(foreign_key="application.id", index=True)
    contact_id: uuid.UUID | None = Field(default=None, foreign_key="contact.id")
    subject: str
    body_text: str
    body_html: str | None = None
    provider: str
    model_name: str
    status: str = Field(default="draft")  # draft | approved | queued | sent | rejected
    generated_at: datetime = Field(default_factory=utcnow)
    edited_by_user: bool = Field(default=False)

    application: "Application" = Relationship(back_populates="email_drafts")
    contact: Optional["Contact"] = Relationship()


class EmailSendLog(TimestampedModel, table=True):
    __tablename__ = "email_send_log"

    email_draft_id: uuid.UUID = Field(foreign_key="email_draft.id", index=True)
    email_account_id: uuid.UUID = Field(foreign_key="email_account.id", index=True)
    to_address: str
    to_domain: str = Field(index=True)
    scheduled_send_at: datetime
    sent_at: datetime | None = None
    status: str = Field(default="queued")  # queued | delayed | sent | cancelled | failed
    cancel_reason: str | None = None
    provider_message_id: str | None = None
    retry_count: int = Field(default=0)
