import httpx

from apps.api.job_sources.adzuna import AdzunaConnector
from apps.api.job_sources.base import JobSearchQuery, SourceConfig

SAMPLE_ENTRY = {
    "id": "12345",
    "title": "Backend Engineer",
    "company": {"display_name": "Acme Corp"},
    "location": {"display_name": "London, UK"},
    "description": "Build things with Python.",
    "redirect_url": "https://www.adzuna.co.uk/land/ad/12345",
    "salary_min": 50000,
    "salary_max": 70000,
    "created": "2026-07-01T12:00:00Z",
}


def test_normalize_maps_all_fields():
    connector = AdzunaConnector()
    listing = connector._normalize(SAMPLE_ENTRY)

    assert listing.source == "adzuna"
    assert listing.source_job_id == "12345"
    assert listing.title == "Backend Engineer"
    assert listing.company == "Acme Corp"
    assert listing.location == "London, UK"
    assert listing.description_text == "Build things with Python."
    assert listing.url == "https://www.adzuna.co.uk/land/ad/12345"
    assert listing.salary_min == 50000
    assert listing.salary_max == 70000
    assert listing.posted_at is not None


def test_normalize_handles_missing_optional_fields():
    connector = AdzunaConnector()
    listing = connector._normalize({"title": "Some Role"})

    assert listing.company == "Unknown company"
    assert listing.location is None
    assert listing.salary_min is None
    assert listing.salary_max is None
    assert listing.posted_at is None


class TestCountryOverride:
    async def test_query_country_overrides_saved_default(self, monkeypatch):
        requested_urls = []

        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {"results": []}

        async def fake_get(self, url, params=None):
            requested_urls.append(url)
            return FakeResponse()

        monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

        connector = AdzunaConnector()
        config = SourceConfig(api_key="key", extra={"app_id": "id", "country": "us"})
        await connector.fetch_listings(JobSearchQuery(country="pt"), config)

        assert requested_urls[0].endswith("/jobs/pt/search/1")

    async def test_falls_back_to_saved_default_when_query_has_no_country(self, monkeypatch):
        requested_urls = []

        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {"results": []}

        async def fake_get(self, url, params=None):
            requested_urls.append(url)
            return FakeResponse()

        monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

        connector = AdzunaConnector()
        config = SourceConfig(api_key="key", extra={"app_id": "id", "country": "gb"})
        await connector.fetch_listings(JobSearchQuery(), config)

        assert requested_urls[0].endswith("/jobs/gb/search/1")
