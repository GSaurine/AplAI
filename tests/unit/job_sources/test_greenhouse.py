import httpx
import pytest

from apps.api.job_sources.greenhouse import (
    GreenhouseConnectionError,
    _normalize_question,
    fetch_application_questions,
)


class TestNormalizeQuestion:
    def test_text_field(self):
        q = _normalize_question({"label": "Email", "required": True, "fields": [{"type": "input_text", "values": []}]})
        assert q.field_type == "text"
        assert q.required is True

    def test_file_field(self):
        q = _normalize_question(
            {"label": "Resume/CV", "required": True, "fields": [{"type": "input_file", "values": []}]}
        )
        assert q.field_type == "file"

    def test_select_field_extracts_option_labels(self):
        q = _normalize_question(
            {
                "label": "Country",
                "required": True,
                "fields": [{"type": "multi_value_single_select", "values": [{"label": "USA", "value": 1}, {"label": "Canada", "value": 2}]}],
            }
        )
        assert q.field_type == "select"
        assert q.options == ["USA", "Canada"]

    def test_unknown_type_defaults_to_text(self):
        q = _normalize_question({"label": "Mystery", "required": False, "fields": [{"type": "some_new_type", "values": []}]})
        assert q.field_type == "text"


class TestFetchApplicationQuestions:
    async def test_excludes_demographic_questions(self, monkeypatch):
        payload = {
            "questions": [{"label": "Email", "required": True, "fields": [{"type": "input_text", "values": []}]}],
            "location_questions": [{"label": "City", "required": False, "fields": [{"type": "input_text", "values": []}]}],
            "demographic_questions": [
                {"label": "What is your race?", "required": False, "fields": [{"type": "multi_value_single_select", "values": []}]}
            ],
        }

        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return payload

        async def fake_get(self, url, params=None):
            return FakeResponse()

        monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

        questions = await fetch_application_questions("acme", "123")
        labels = [q.label for q in questions]
        assert "Email" in labels
        assert "City" in labels
        assert not any("race" in label.lower() for label in labels)

    async def test_raises_clear_error_on_http_failure(self, monkeypatch):
        async def fake_get(self, url, params=None):
            request = httpx.Request("GET", url)
            response = httpx.Response(404, request=request)
            raise httpx.HTTPStatusError("not found", request=request, response=response)

        monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

        with pytest.raises(GreenhouseConnectionError):
            await fetch_application_questions("nonexistent", "1")
