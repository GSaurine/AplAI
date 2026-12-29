"""Common interface every AI provider adapter implements.

Capability tiers pick which prompt template variant is used (see
`ai_providers/prompts/`): frontier/standard models get a template asking for
strict JSON output; local_small models get a shorter prompt with a looser,
regex-friendly output shape, since they don't reliably follow JSON-mode
instructions.
"""

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel

from apps.api.job_sources.application_form import ApplicationQuestion

CapabilityTier = Literal["frontier", "standard", "local_small"]


class WorkExperienceDTO(BaseModel):
    company: str
    title: str
    location: str | None = None
    start_date: str | None = None  # free-form (e.g. "2021" or "Jan 2021"); not parsed further
    end_date: str | None = None
    current: bool = False
    description: str | None = None


class EducationDTO(BaseModel):
    school: str
    degree: str | None = None
    field_of_study: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class ProfileContext(BaseModel):
    full_name: str
    email: str | None = None
    headline: str | None = None
    summary: str | None = None
    skills: list[str] = []
    years_experience: float | None = None
    raw_cv_text: str | None = None
    location: str | None = None
    phone: str | None = None
    linkedin_url: str | None = None
    work_authorization: str | None = None
    willing_to_relocate: bool | None = None
    work_experience: list[WorkExperienceDTO] = []
    education: list[EducationDTO] = []


class JobContext(BaseModel):
    title: str
    company: str
    location: str | None = None
    description_text: str


class ContactContext(BaseModel):
    name: str
    title: str | None = None


class ScoreResultDTO(BaseModel):
    fit_score: int  # 0-100
    rationale_text: str
    matched_skills: list[str] = []
    missing_skills: list[str] = []
    parse_degraded: bool = False


class EmailDraftDTO(BaseModel):
    subject: str
    body_text: str
    parse_degraded: bool = False


class ProfileExtractionDTO(BaseModel):
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    headline: str | None = None
    summary: str | None = None
    linkedin_url: str | None = None
    skills: list[str] = []
    years_experience: float | None = None
    work_experience: list[WorkExperienceDTO] = []
    education: list[EducationDTO] = []
    parse_degraded: bool = False


class JobListingDTO(BaseModel):
    title: str
    company: str
    location: str | None = None
    description_text: str
    salary_min: int | None = None
    salary_max: int | None = None


class SuggestedAnswerDTO(BaseModel):
    label: str
    # Empty string means the AI didn't have enough information in the
    # profile to answer confidently -- the UI must never treat an empty
    # suggestion as "no answer needed" and should prompt the user to fill
    # it in themselves.
    suggested_answer: str
    parse_degraded: bool = False


class AIProvider(ABC):
    name: str
    supports_json_mode: bool
    max_context_tokens: int
    capability_tier: CapabilityTier

    @abstractmethod
    async def score_job_fit(self, profile: ProfileContext, job: JobContext) -> ScoreResultDTO: ...

    @abstractmethod
    async def draft_email(
        self,
        profile: ProfileContext,
        job: JobContext,
        contact: ContactContext | None,
        tone: str = "professional",
    ) -> EmailDraftDTO: ...

    @abstractmethod
    async def parse_cv_text(self, raw_text: str) -> ProfileExtractionDTO: ...

    @abstractmethod
    async def extract_job_from_text(
        self, raw_text: str, source_url: str | None = None
    ) -> JobListingDTO: ...

    @abstractmethod
    async def answer_application_questions(
        self, profile: ProfileContext, job: JobContext, questions: list[ApplicationQuestion]
    ) -> list[SuggestedAnswerDTO]: ...

    @abstractmethod
    async def health_check(self) -> bool: ...
