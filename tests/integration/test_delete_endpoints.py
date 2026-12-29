import io
import uuid
from pathlib import Path

import docx
import pytest
from fastapi.testclient import TestClient

from apps.api.db import session as db_session
from apps.api.db.models.profile import CVDocument
from apps.api.main import app
from tests.fakes import FakeAIProvider


def _make_docx_bytes(lines: list[str]) -> bytes:
    document = docx.Document()
    for line in lines:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


@pytest.fixture
def client(monkeypatch):
    async def fake_get_provider_for_task(session, task):
        return FakeAIProvider()

    monkeypatch.setattr("apps.api.routers.profile.get_provider_for_task", fake_get_provider_for_task)
    monkeypatch.setattr("apps.api.routers.jobs.get_provider_for_task", fake_get_provider_for_task)
    monkeypatch.setattr("apps.api.routers.applications.get_provider_for_task", fake_get_provider_for_task)

    with TestClient(app) as test_client:
        yield test_client


def _upload_cv(client, profile_id) -> dict:
    cv_bytes = _make_docx_bytes(["Ada Lovelace", "Python, Math"])
    resp = client.post(
        f"/api/profile/{profile_id}/cv",
        files={
            "file": (
                "cv.docx",
                cv_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert resp.status_code == 201
    return resp.json()


async def _file_path_for_cv(cv_document_id: str) -> Path:
    factory = db_session.get_session_factory()
    async with factory() as session:
        cv_document = await session.get(CVDocument, uuid.UUID(cv_document_id))
        return Path(cv_document.file_path)


def test_delete_cv_document_removes_db_row(client):
    profile = client.post("/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com"}).json()
    cv_document = _upload_cv(client, profile["id"])

    resp = client.delete(f"/api/profile/{profile['id']}/cv/{cv_document['id']}")
    assert resp.status_code == 204
    assert client.get(f"/api/profile/{profile['id']}/cv").json() == []


def test_delete_cv_document_404_for_wrong_profile(client):
    profile = client.post("/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com"}).json()
    cv_document = _upload_cv(client, profile["id"])

    resp = client.delete(f"/api/profile/00000000-0000-0000-0000-000000000000/cv/{cv_document['id']}")
    assert resp.status_code == 404
    assert client.get(f"/api/profile/{profile['id']}/cv").json() != []


async def test_cv_file_is_removed_from_disk_on_delete(client):
    profile = client.post("/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com"}).json()
    cv_document = _upload_cv(client, profile["id"])
    on_disk_path = await _file_path_for_cv(cv_document["id"])
    assert on_disk_path.exists()

    client.delete(f"/api/profile/{profile['id']}/cv/{cv_document['id']}")

    assert not on_disk_path.exists()


def test_delete_profile_cascades_applications(client):
    profile = client.post("/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com"}).json()
    _upload_cv(client, profile["id"])
    job = client.post("/api/jobs/paste", json={"text_or_url": "Some job needing Python skills"}).json()
    application = client.post(
        "/api/applications", json={"job_listing_id": job["id"], "user_profile_id": profile["id"]}
    ).json()
    client.post(f"/api/applications/{application['id']}/score")

    resp = client.delete(f"/api/profile/{profile['id']}")
    assert resp.status_code == 204

    assert client.get("/api/profile").json() is None
    assert client.get(f"/api/applications/{application['id']}").status_code == 404


def test_delete_ai_provider_removes_config(client):
    provider = client.post("/api/ai-providers", json={"provider": "ollama", "default_model": "llama3.1"}).json()

    resp = client.delete(f"/api/ai-providers/{provider['id']}")
    assert resp.status_code == 204
    assert client.get("/api/ai-providers").json() == []


def test_delete_ai_provider_404_for_unknown_id(client):
    resp = client.delete("/api/ai-providers/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
