from fastapi.testclient import TestClient

from apps.api.job_sources.base import JobSourceConnector, NormalizedJobListing
from apps.api.main import app


class FakeSearchConnector(JobSourceConnector):
    source_name = "fake_open"
    requires_api_key = False

    async def fetch_listings(self, query, config):
        return [
            NormalizedJobListing(
                source="fake_open",
                source_job_id="1",
                title="Backend Engineer",
                company="Acme",
                description_text="Build things",
                url="https://example.com/jobs/1",
            )
        ]


def test_search_jobs_endpoint_returns_normalized_results(monkeypatch):
    monkeypatch.setattr(
        "apps.api.services.pipeline.discover.CONNECTORS", {"fake_open": FakeSearchConnector}
    )

    with TestClient(app) as client:
        resp = client.post("/api/jobs/search", json={"keywords": "engineer"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["errors"] == []
        assert len(body["jobs"]) == 1
        assert body["jobs"][0]["title"] == "Backend Engineer"
        assert body["jobs"][0]["source"] == "fake_open"
