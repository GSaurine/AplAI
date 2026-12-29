from fastapi.testclient import TestClient

from apps.api.main import app


def _create_provider(client, model="llama3.1"):
    resp = client.post("/api/ai-providers", json={"provider": "ollama", "default_model": model})
    assert resp.status_code == 201
    return resp.json()


def test_first_provider_added_becomes_default():
    with TestClient(app) as client:
        provider = _create_provider(client)
        assert provider["is_default"] is True


def test_second_provider_added_is_not_default():
    with TestClient(app) as client:
        first = _create_provider(client, "llama3.1")
        second = _create_provider(client, "llama3.2")
        assert first["is_default"] is True
        assert second["is_default"] is False


def test_set_default_switches_default_and_unsets_others():
    with TestClient(app) as client:
        first = _create_provider(client, "llama3.1")
        second = _create_provider(client, "llama3.2")

        resp = client.post(f"/api/ai-providers/{second['id']}/set-default")
        assert resp.status_code == 200
        assert resp.json()["is_default"] is True

        providers = {p["id"]: p for p in client.get("/api/ai-providers").json()}
        assert providers[first["id"]]["is_default"] is False
        assert providers[second["id"]]["is_default"] is True


def test_deleting_the_default_provider_promotes_another():
    with TestClient(app) as client:
        first = _create_provider(client, "llama3.1")
        second = _create_provider(client, "llama3.2")
        assert first["is_default"] is True

        resp = client.delete(f"/api/ai-providers/{first['id']}")
        assert resp.status_code == 204

        remaining = client.get("/api/ai-providers").json()
        assert len(remaining) == 1
        assert remaining[0]["id"] == second["id"]
        assert remaining[0]["is_default"] is True


def test_create_provider_accepts_capability_tier_override():
    with TestClient(app) as client:
        resp = client.post(
            "/api/ai-providers", json={"provider": "ollama", "default_model": "llama3.1", "capability_tier": "frontier"}
        )
        assert resp.status_code == 201
        assert resp.json()["capability_tier"] == "frontier"
