import io

import docx
import pytest
from fastapi.testclient import TestClient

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

    with TestClient(app) as test_client:
        yield test_client


def _create_profile(client) -> dict:
    resp = client.post("/api/profile", json={"full_name": "Ada Lovelace", "email": "ada@example.com"})
    assert resp.status_code == 201
    return resp.json()


def test_upload_cv_extracts_text_and_backfills_raw_cv_text(client):
    profile = _create_profile(client)
    cv_bytes = _make_docx_bytes(["Ada Lovelace", "Mathematician and writer"])

    resp = client.post(
        f"/api/profile/{profile['id']}/cv",
        files={
            "file": (
                "cv.docx",
                cv_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert resp.status_code == 201
    cv_document = resp.json()
    assert cv_document["parse_status"] == "success"
    assert "Mathematician" in cv_document["parsed_text"]

    profile_after = client.get("/api/profile").json()
    assert "Mathematician" in profile_after["raw_cv_text"]


def test_autofill_returns_extraction_without_persisting_to_profile(client):
    profile = _create_profile(client)
    cv_bytes = _make_docx_bytes(["Ada Lovelace", "Python, Math"])
    cv_document = client.post(
        f"/api/profile/{profile['id']}/cv",
        files={
            "file": (
                "cv.docx",
                cv_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    ).json()

    resp = client.post(f"/api/profile/{profile['id']}/cv/{cv_document['id']}/autofill")
    assert resp.status_code == 200
    extraction = resp.json()
    assert extraction["full_name"] == "Fake Name"  # from FakeAIProvider.parse_cv_text
    assert extraction["skills"] == ["Python"]

    # The endpoint is preview-only -- it must not have written anything to the profile.
    profile_after = client.get("/api/profile").json()
    assert profile_after["full_name"] == "Ada Lovelace"
    assert profile_after["skills"] == []


def test_autofill_404s_for_cv_belonging_to_a_different_profile(client):
    profile_a = _create_profile(client)
    cv_bytes = _make_docx_bytes(["some cv text"])
    cv_document = client.post(
        f"/api/profile/{profile_a['id']}/cv",
        files={
            "file": (
                "cv.docx",
                cv_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    ).json()

    resp = client.post(f"/api/profile/00000000-0000-0000-0000-000000000000/cv/{cv_document['id']}/autofill")
    assert resp.status_code == 404
