from apps.api.db.models.base import TimestampedModel


class OutreachTemplate(TimestampedModel, table=True):
    """A reusable, user-authored email template ("premade email") for
    networking outreach -- e.g. a follow-up to HR or an intro to a peer.

    Unlike EmailDraft (which is AI-generated and tied to one application),
    these are hand-written by the user once and reused across many
    companies: pick a template, fill in the recipient, send. Placeholders
    like {{company}}, {{name}}, {{role}} in subject/body_text are substituted
    client-side before sending."""

    __tablename__ = "outreach_template"

    title: str
    category: str | None = None  # short badge, e.g. "HR Team", "Employees"
    subject: str
    body_text: str
