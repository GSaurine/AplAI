import uuid
from typing import Literal

from pydantic import BaseModel


class ApplicationCreate(BaseModel):
    job_listing_id: uuid.UUID
    user_profile_id: uuid.UUID
    mode: Literal["semi_auto", "full_auto"] = "semi_auto"


class ApplicationRead(BaseModel):
    id: uuid.UUID
    job_listing_id: uuid.UUID
    user_profile_id: uuid.UUID
    status: str
    mode: str
    last_status_change_at: str


class ScoreResultRead(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    job_listing_id: uuid.UUID
    provider: str
    model_name: str
    fit_score: int
    rationale_text: str
    matched_skills: list[str]
    missing_skills: list[str]
    parse_degraded: bool


class ApplicationEventRead(BaseModel):
    id: uuid.UUID
    from_status: str | None = None
    to_status: str
    actor: str
    note: str | None = None


class DraftCoverLetterRequest(BaseModel):
    # Which of the user's configured AI providers should write this cover
    # letter. Omit/null to use the normal task-routed/default provider.
    ai_provider_id: uuid.UUID | None = None


class EmailDraftRead(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    subject: str
    body_text: str
    provider: str
    model_name: str
    status: str


class ApplicationQuestionAnswer(BaseModel):
    label: str
    required: bool
    field_type: str
    options: list[str] = []
    # Always a preview suggestion to review, never auto-submitted anywhere.
    # Empty string means the AI didn't have enough profile info to answer.
    suggested_answer: str
    parse_degraded: bool = False


class ApplicationQuestionsResponse(BaseModel):
    ats: Literal["greenhouse", "lever"] | None
    answers: list[ApplicationQuestionAnswer] = []
    note: str | None = None
