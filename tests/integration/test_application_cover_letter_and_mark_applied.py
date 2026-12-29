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
    # draft-cover-letter now routes through get_provider_for_task_or_override, which
    # calls get_provider_for_task from within provider_selection.py itself -- patch it
    # there too so the module-internal call picks up the fake.
    monkeypatch.setattr(
        "apps.api.services.pipeline.provider_selection.get_provider_for_task", fake_get_provider_for_task
    )

    with TestClient(app) as test_client:
        yield test_client


def _create_application(client) -> dict:
    profile = client.post("/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com"}).json()
    job = client.post("/api/jobs/paste", json={"text_or_url": "Some job needing Python skills"}).json()
    return client.post(
        "/api/applications", json={"job_listing_id": job["id"], "user_profile_id": profile["id"]}
    ).json()


def test_draft_cover_letter_creates_draft_and_advances_status(client):
    application = _create_application(client)

    resp = client.post(f"/api/applications/{application['id']}/draft-cover-letter")
    assert resp.status_code == 200
    draft = resp.json()
    assert draft["subject"]
    assert draft["body_text"]
    assert draft["provider"] == "fake"

    updated = client.get(f"/api/applications/{application['id']}").json()
    assert updated["status"] == "drafted"

    events = client.get(f"/api/applications/{application['id']}/events").json()
    assert [e["to_status"] for e in events] == ["discovered", "drafted"]


def test_draft_cover_letter_uses_explicit_provider_override(client, monkeypatch):
    # build_provider is the real, un-monkeypatched factory here (the fixture
    # only fakes the task-routed lookup) -- fake it too so the override path
    # doesn't try to build a real OllamaProvider and hit the network.
    def fake_build_provider(config):
        fake = FakeAIProvider()
        fake.model = config.default_model
        return fake

    monkeypatch.setattr("apps.api.services.pipeline.provider_selection.build_provider", fake_build_provider)

    application = _create_application(client)
    client.post("/api/ai-providers", json={"provider": "ollama", "default_model": "llama3.1", "is_default": True})
    other = client.post("/api/ai-providers", json={"provider": "ollama", "default_model": "mistral"}).json()

    resp = client.post(
        f"/api/applications/{application['id']}/draft-cover-letter",
        json={"ai_provider_id": other["id"]},
    )
    assert resp.status_code == 200
    assert resp.json()["model_name"] == "mistral"


def test_draft_cover_letter_rejects_an_unknown_provider_override(client):
    application = _create_application(client)

    resp = client.post(
        f"/api/applications/{application['id']}/draft-cover-letter",
        json={"ai_provider_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert resp.status_code == 400


def test_mark_applied_transitions_to_sent(client):
    application = _create_application(client)
    client.post(f"/api/applications/{application['id']}/draft-cover-letter")

    resp = client.post(f"/api/applications/{application['id']}/mark-applied")
    assert resp.status_code == 200
    assert resp.json()["status"] == "sent"

    events = client.get(f"/api/applications/{application['id']}/events").json()
    assert events[-1]["to_status"] == "sent"
    assert events[-1]["actor"] == "user"


def test_mark_applied_is_a_no_op_once_already_sent(client):
    application = _create_application(client)
    client.post(f"/api/applications/{application['id']}/mark-applied")
    events_after_first = client.get(f"/api/applications/{application['id']}/events").json()

    resp = client.post(f"/api/applications/{application['id']}/mark-applied")
    assert resp.status_code == 200
    assert resp.json()["status"] == "sent"

    events_after_second = client.get(f"/api/applications/{application['id']}/events").json()
    assert len(events_after_second) == len(events_after_first)
