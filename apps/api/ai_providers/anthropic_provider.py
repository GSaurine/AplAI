
from anthropic import AsyncAnthropic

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
from apps.api.ai_providers.parsing import (
    parse_application_questions_response,
    parse_cv_response,
    parse_email_response,
    parse_job_response,
    parse_score_response,
)
from apps.api.ai_providers.prompting import render_prompt
from apps.api.job_sources.application_form import ApplicationQuestion


class AnthropicProvider(AIProvider):
    name = "anthropic"
    supports_json_mode = True
    capability_tier = "frontier"
    max_context_tokens = 200_000

    def __init__(self, api_key: str, model: str = "claude-sonnet-5"):
        self._client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def _complete(self, prompt: str, max_tokens: int = 1024) -> str:
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(block.text for block in response.content if block.type == "text")

    async def score_job_fit(self, profile: ProfileContext, job: JobContext) -> ScoreResultDTO:
        prompt = render_prompt("score", self.capability_tier, profile=profile, job=job)
        return parse_score_response(await self._complete(prompt))

    async def draft_email(
        self, profile: ProfileContext, job: JobContext, contact: ContactContext | None, tone: str = "professional"
    ) -> EmailDraftDTO:
        prompt = render_prompt("email", self.capability_tier, profile=profile, job=job, contact=contact, tone=tone)
        return parse_email_response(await self._complete(prompt))

    async def parse_cv_text(self, raw_text: str) -> ProfileExtractionDTO:
        prompt = render_prompt("cv_parse", self.capability_tier, raw_text=raw_text)
        return parse_cv_response(await self._complete(prompt))

    async def extract_job_from_text(self, raw_text: str, source_url: str | None = None) -> JobListingDTO:
        prompt = render_prompt("job_extract", self.capability_tier, raw_text=raw_text, source_url=source_url)
        return parse_job_response(await self._complete(prompt))

    async def answer_application_questions(
        self, profile: ProfileContext, job: JobContext, questions: list[ApplicationQuestion]
    ) -> list[SuggestedAnswerDTO]:
        prompt = render_prompt(
            "application_questions", self.capability_tier, profile=profile, job=job, questions=questions
        )
        return parse_application_questions_response(await self._complete(prompt, max_tokens=2048), questions)

    async def health_check(self) -> bool:
        try:
            await self._client.messages.create(
                model=self.model, max_tokens=1, messages=[{"role": "user", "content": "hi"}]
            )
            return True
        except Exception:
            return False
