import asyncio

from google import genai
from google.genai import types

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


class GoogleProviderTimeoutError(RuntimeError):
    pass


class GoogleProvider(AIProvider):
    name = "google"
    supports_json_mode = True
    capability_tier = "frontier"
    max_context_tokens = 1_000_000

    # Belt-and-suspenders: the SDK's own http_options.timeout should bound
    # each HTTP attempt, but we also wrap the whole call so a request that
    # gets stuck retrying (e.g. on transient rate limiting) can never hang
    # the app indefinitely -- it surfaces a clear error instead.
    _REQUEST_TIMEOUT_SECONDS = 60

    def __init__(self, api_key: str, model: str = "gemini-2.0-flash"):
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=self._REQUEST_TIMEOUT_SECONDS * 1000),
        )
        self.model = model

    async def _complete(self, prompt: str) -> str:
        try:
            response = await asyncio.wait_for(
                self._client.aio.models.generate_content(model=self.model, contents=prompt),
                timeout=self._REQUEST_TIMEOUT_SECONDS,
            )
        except TimeoutError as exc:
            raise GoogleProviderTimeoutError(
                f"Google's API didn't respond within {self._REQUEST_TIMEOUT_SECONDS}s "
                "(this can happen when the free tier is rate-limited) -- try again in a moment."
            ) from exc
        return response.text or ""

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
        return parse_application_questions_response(await self._complete(prompt), questions)

    async def health_check(self) -> bool:
        try:
            await self._client.aio.models.list()
            return True
        except Exception:
            return False
