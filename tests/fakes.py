"""A fake AIProvider used across unit/integration tests so nothing in the
test suite makes a real network call to Ollama/Claude/GPT, and no real email
is ever sent."""


from apps.api.ai_providers.base import (
    AIProvider,
    ContactContext,
    EmailDraftDTO,
    JobContext,
    JobListingDTO,
    ProfileContext,
    ProfileExtractionDTO,
    ScoreResultDTO,
    SuggestedAnswerDTO,
)
from apps.api.job_sources.application_form import ApplicationQuestion


class FakeAIProvider(AIProvider):
    name = "fake"
    supports_json_mode = True
    capability_tier = "frontier"
    max_context_tokens = 100_000
    model = "fake-model"

    def __init__(self, healthy: bool = True):
        self._healthy = healthy

    async def score_job_fit(self, profile: ProfileContext, job: JobContext) -> ScoreResultDTO:
        matched = [s for s in profile.skills if s.lower() in job.description_text.lower()]
        return ScoreResultDTO(
            fit_score=80 if matched else 20,
            rationale_text=f"Fake score for {job.title} at {job.company}.",
            matched_skills=matched,
            missing_skills=[],
        )

    async def draft_email(
        self, profile: ProfileContext, job: JobContext, contact: ContactContext | None, tone: str = "professional"
    ) -> EmailDraftDTO:
        return EmailDraftDTO(
            subject=f"Application for {job.title}",
            body_text=f"Dear {contact.name if contact else 'Hiring Team'}, ... {profile.full_name}",
        )

    async def parse_cv_text(self, raw_text: str) -> ProfileExtractionDTO:
        return ProfileExtractionDTO(full_name="Fake Name", skills=["Python"])

    async def extract_job_from_text(self, raw_text: str, source_url: str | None = None) -> JobListingDTO:
        return JobListingDTO(title="Fake Role", company="Fake Co", description_text=raw_text[:200])

    async def answer_application_questions(
        self, profile: ProfileContext, job: JobContext, questions: list[ApplicationQuestion]
    ) -> list[SuggestedAnswerDTO]:
        return [
            SuggestedAnswerDTO(
                label=q.label,
                suggested_answer=(q.options[0] if q.options else f"Fake answer for {q.label}"),
            )
            for q in questions
        ]

    async def health_check(self) -> bool:
        return self._healthy
