import pytest
from fastapi.testclient import TestClient

from apps.api.job_sources.application_form import ApplicationQuestion
from apps.api.job_sources.ats_detect import ATSMatch
from apps.api.main import app
from tests.fakes import FakeAIProvider


@pytest.fixture
def client(monkeypatch):
    async def fake_get_provider_for_task(session, task):
        return FakeAIProvider()

    monkeypatch.setattr("apps.api.routers.jobs.get_provider_for_task", fake_get_provider_for_task)
    monkeypatch.setattr("apps.api.routers.applications.get_provider_for_task", fake_get_provider_for_task)

    with TestClient(app) as test_client:
        yield test_client


def _create_application(client, job_url: str) -> dict:
    profile = client.post("/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com"}).json()
    job = client.post("/api/jobs/paste", json={"text_or_url": "Some job needing Python skills"}).json()
    # jobs/paste ignores the passed-in URL for FakeAIProvider (it always returns Fake Co),
    # so patch the stored URL directly via the DB is overkill here -- instead we create
    # the application then monkeypatch job.url isn't accessible from the API, so tests
    # that need a specific ats url construct the job listing via the job_listing_id fixture below.
    return client.post(
        "/api/applications", json={"job_listing_id": job["id"], "user_profile_id": profile["id"]}
    ).json()


def test_application_questions_for_greenhouse_job(client, monkeypatch):
    async def fake_fetch(token, job_id):
        assert token == "acme"
        assert job_id == "123"
        return [
            ApplicationQuestion(label="Email", required=True, field_type="text"),
            ApplicationQuestion(label="Resume", required=True, field_type="file"),
        ]

    monkeypatch.setattr("apps.api.services.pipeline.application_questions.fetch_application_questions", fake_fetch)
    monkeypatch.setattr(
        "apps.api.services.pipeline.application_questions.detect_ats",
        lambda url: ATSMatch(ats="greenhouse", identifiers={"token": "acme", "job_id": "123"}),
    )

    application = _create_application(client, "https://job-boards.greenhouse.io/acme/jobs/123")
    resp = client.post(f"/api/applications/{application['id']}/application-questions")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ats"] == "greenhouse"
    assert len(body["answers"]) == 2
    email_answer = next(a for a in body["answers"] if a["label"] == "Email")
    assert email_answer["suggested_answer"]  # FakeAIProvider fills something in
    resume_answer = next(a for a in body["answers"] if a["label"] == "Resume")
    assert resume_answer["suggested_answer"] == ""  # file questions are never AI-answered


def test_application_questions_for_lever_job_returns_note_only(client, monkeypatch):
    monkeypatch.setattr(
        "apps.api.services.pipeline.application_questions.detect_ats",
        lambda url: ATSMatch(ats="lever", identifiers={"site": "acme", "posting_id": "abc"}),
    )

    application = _create_application(client, "https://jobs.lever.co/acme/abc")
    resp = client.post(f"/api/applications/{application['id']}/application-questions")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ats"] == "lever"
    assert body["answers"] == []
    assert "Lever" in body["note"]


def test_application_questions_for_unrecognized_ats_returns_note_only(client, monkeypatch):
    monkeypatch.setattr("apps.api.services.pipeline.application_questions.detect_ats", lambda url: None)

    application = _create_application(client, "https://remoteok.com/remote-jobs/1")
    resp = client.post(f"/api/applications/{application['id']}/application-questions")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ats"] is None
    assert body["answers"] == []
