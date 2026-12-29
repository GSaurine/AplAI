from apps.api.job_sources.base import JobSearchQuery, JobSourceConnector, NormalizedJobListing
from apps.api.services.pipeline.discover import discover_jobs


class FakeOpenConnector(JobSourceConnector):
    """Simulates a connector needing no credentials (like RemoteOK) --
    always runs."""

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


class FakeKeyedConnector(JobSourceConnector):
    """Simulates a connector needing credentials (like Adzuna) -- should be
    skipped unless a JobSourceConfig row exists for it."""

    source_name = "fake_keyed"
    requires_api_key = True

    async def fetch_listings(self, query, config):
        return [
            NormalizedJobListing(
                source="fake_keyed",
                source_job_id="2",
                title="Frontend Engineer",
                company="Acme",
                description_text="Build UIs",
                url="https://example.com/jobs/2",
            )
        ]


class FailingConnector(JobSourceConnector):
    source_name = "failing"
    requires_api_key = False

    async def fetch_listings(self, query, config):
        raise RuntimeError("simulated connector failure")


async def test_discover_jobs_skips_keyed_connector_without_config(session, monkeypatch):
    monkeypatch.setattr(
        "apps.api.services.pipeline.discover.CONNECTORS",
        {"fake_open": FakeOpenConnector, "fake_keyed": FakeKeyedConnector},
    )

    jobs, errors = await discover_jobs(session, JobSearchQuery(keywords="engineer"))

    assert errors == []
    assert [j.source for j in jobs] == ["fake_open"]


async def test_discover_jobs_dedupes_repeated_search(session, monkeypatch):
    monkeypatch.setattr("apps.api.services.pipeline.discover.CONNECTORS", {"fake_open": FakeOpenConnector})

    first_jobs, _ = await discover_jobs(session, JobSearchQuery(keywords="engineer"))
    second_jobs, _ = await discover_jobs(session, JobSearchQuery(keywords="engineer"))

    assert len(first_jobs) == 1
    assert len(second_jobs) == 1
    assert first_jobs[0].id == second_jobs[0].id


async def test_discover_jobs_reports_connector_errors_without_failing_others(session, monkeypatch):
    monkeypatch.setattr(
        "apps.api.services.pipeline.discover.CONNECTORS",
        {"fake_open": FakeOpenConnector, "failing": FailingConnector},
    )

    jobs, errors = await discover_jobs(session, JobSearchQuery(keywords="engineer"))

    assert [j.source for j in jobs] == ["fake_open"]
    assert len(errors) == 1
    assert errors[0].source == "failing"
