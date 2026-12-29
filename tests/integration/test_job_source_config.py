from fastapi.testclient import TestClient

from apps.api.main import app


def test_create_and_read_masks_key():
    with TestClient(app) as client:
        resp = client.post(
            "/api/job-sources/config",
            json={"source": "adzuna", "app_id": "myappid", "app_key": "supersecretkey123", "default_country": "pt"},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["app_id"] == "myappid"
        assert body["app_key_preview"] is not None
        assert "supersecretkey123" not in resp.text


def test_upsert_updates_existing_row_for_same_source():
    with TestClient(app) as client:
        client.post(
            "/api/job-sources/config",
            json={"source": "adzuna", "app_id": "first", "app_key": "key1", "default_country": "us"},
        )
        resp = client.post(
            "/api/job-sources/config",
            json={"source": "adzuna", "app_id": "second", "app_key": "key2", "default_country": "gb"},
        )
        assert resp.status_code == 201
        assert resp.json()["app_id"] == "second"
        assert resp.json()["default_country"] == "gb"

        listed = client.get("/api/job-sources/config").json()
        assert len(listed) == 1


def test_delete_config():
    with TestClient(app) as client:
        created = client.post(
            "/api/job-sources/config",
            json={"source": "adzuna", "app_id": "x", "app_key": "y", "default_country": "us"},
        ).json()

        resp = client.delete(f"/api/job-sources/config/{created['id']}")
        assert resp.status_code == 204
        assert client.get("/api/job-sources/config").json() == []
