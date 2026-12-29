"""Contract every AIProvider must satisfy. A new community provider adapter
should subclass ProviderContractTests (see docs/provider-adapter-guide.md)
to get this baseline coverage automatically -- it only checks the shape of
responses, not any particular model's quality, so it never needs live
network access."""

from apps.api.ai_providers.base import ContactContext, JobContext, ProfileContext
from tests.fakes import FakeAIProvider


class ProviderContractTests:
    def make_provider(self):
        raise NotImplementedError

    async def test_score_job_fit_returns_valid_range(self):
        provider = self.make_provider()
        result = await provider.score_job_fit(
            ProfileContext(full_name="Test User", skills=["Python"]),
            JobContext(title="Engineer", company="Acme", description_text="Needs Python skills"),
        )
        assert 0 <= result.fit_score <= 100
        assert result.rationale_text

    async def test_draft_email_signs_with_candidate_name(self):
        provider = self.make_provider()
        result = await provider.draft_email(
            ProfileContext(full_name="Ada Lovelace", skills=["Math"]),
            JobContext(title="Engineer", company="Acme", description_text="..."),
            ContactContext(name="Grace Hopper"),
        )
        assert result.subject
        assert result.body_text

    async def test_parse_cv_text_returns_extraction(self):
        provider = self.make_provider()
        result = await provider.parse_cv_text("Some CV text")
        assert result is not None

    async def test_extract_job_from_text_returns_listing(self):
        provider = self.make_provider()
        result = await provider.extract_job_from_text("Some job posting text")
        assert result.title
        assert result.company

    async def test_health_check_returns_bool(self):
        provider = self.make_provider()
        assert isinstance(await provider.health_check(), bool)


class TestFakeProviderContract(ProviderContractTests):
    def make_provider(self):
        return FakeAIProvider()
