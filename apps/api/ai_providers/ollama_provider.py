
import httpx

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


class OllamaProvider(AIProvider):
    """Free, local provider. Small models don't reliably follow strict JSON
    instructions, so this always uses the compact prompt/parse path."""

    name = "ollama"
    supports_json_mode = False
    capability_tier = "local_small"

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.1", max_context_tokens: int = 8192):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.max_context_tokens = max_context_tokens

    async def _generate(self, prompt: str) -> str:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False},
            )
            response.raise_for_status()
            return response.json()["response"]

    async def score_job_fit(self, profile: ProfileContext, job: JobContext) -> ScoreResultDTO:
        prompt = render_prompt("score", self.capability_tier, profile=profile, job=job)
        return parse_score_response(await self._generate(prompt))

    async def draft_email(
        self, profile: ProfileContext, job: JobContext, contact: ContactContext | None, tone: str = "professional"
    ) -> EmailDraftDTO:
        prompt = render_prompt("email", self.capability_tier, profile=profile, job=job, contact=contact, tone=tone)
        return parse_email_response(await self._generate(prompt))

    async def parse_cv_text(self, raw_text: str) -> ProfileExtractionDTO:
        prompt = render_prompt("cv_parse", self.capability_tier, raw_text=raw_text)
        return parse_cv_response(await self._generate(prompt))

    async def extract_job_from_text(self, raw_text: str, source_url: str | None = None) -> JobListingDTO:
        prompt = render_prompt("job_extract", self.capability_tier, raw_text=raw_text, source_url=source_url)
        return parse_job_response(await self._generate(prompt))

    async def answer_application_questions(
        self, profile: ProfileContext, job: JobContext, questions: list[ApplicationQuestion]
    ) -> list[SuggestedAnswerDTO]:
        prompt = render_prompt(
            "application_questions", self.capability_tier, profile=profile, job=job, questions=questions
        )
        return parse_application_questions_response(await self._generate(prompt), questions)

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except httpx.HTTPError:
            return False
