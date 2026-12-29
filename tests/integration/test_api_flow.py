import pytest
from fastapi.testclient import TestClient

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


def test_profile_job_score_flow(client):
    profile_resp = client.post(
        "/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com", "skills": ["Python"]}
    )
    assert profile_resp.status_code == 201
    profile = profile_resp.json()

    paste_resp = client.post("/api/jobs/paste", json={"text_or_url": "Some job needing Python skills"})
    assert paste_resp.status_code == 201
    job = paste_resp.json()
    assert job["title"] == "Fake Role"

    # Re-pasting the exact same text should dedupe to the same listing, not create a second one.
    repaste_resp = client.post("/api/jobs/paste", json={"text_or_url": "Some job needing Python skills"})
    assert repaste_resp.status_code == 200
    assert repaste_resp.json()["id"] == job["id"]

    application_resp = client.post(
        "/api/applications", json={"job_listing_id": job["id"], "user_profile_id": profile["id"]}
    )
    assert application_resp.status_code == 201
    application = application_resp.json()
    assert application["status"] == "discovered"

    score_resp = client.post(f"/api/applications/{application['id']}/score")
    assert score_resp.status_code == 200
    score = score_resp.json()
    assert score["fit_score"] == 80

    application_after = client.get(f"/api/applications/{application['id']}").json()
    assert application_after["status"] == "scored"

    events = client.get(f"/api/applications/{application['id']}/events").json()
    assert [e["to_status"] for e in events] == ["discovered", "scored"]
