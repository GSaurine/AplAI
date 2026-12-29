"""Fetches a Greenhouse-hosted job's public application-form question
schema. Read-only and requires no API key -- see docs/job-source-guide.md
for what's verified public here versus what isn't (submission).

Deliberately drops `demographic_questions`: those are voluntary EEO
self-disclosure (race, gender, veteran/disability status) that the
candidate should always answer themselves, never something an AI suggests
or the app pre-fills.
"""

import httpx

from apps.api.job_sources.application_form import ApplicationQuestion

_BASE_URL = "https://boards-api.greenhouse.io/v1/boards"

_FIELD_TYPE_MAP = {
    "input_text": "text",
    "textarea": "text",
    "input_file": "file",
    "multi_value_single_select": "select",
    "multi_select": "select",
}


class GreenhouseConnectionError(RuntimeError):
    pass


def _normalize_question(entry: dict) -> ApplicationQuestion:
    fields = entry.get("fields") or [{}]
    primary_field = fields[0]
    raw_type = primary_field.get("type", "input_text")
    field_type = _FIELD_TYPE_MAP.get(raw_type, "text")
    options = [v.get("label", "") for v in primary_field.get("values", [])] if field_type == "select" else []

    return ApplicationQuestion(
        label=entry.get("label", "Untitled question"),
        required=bool(entry.get("required", False)),
        field_type=field_type,
        options=options,
    )


async def fetch_application_questions(board_token: str, job_id: str) -> list[ApplicationQuestion]:
    url = f"{_BASE_URL}/{board_token}/jobs/{job_id}"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(url, params={"questions": "true"})
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise GreenhouseConnectionError(
            f"Greenhouse returned {exc.response.status_code} for {board_token}/{job_id}."
        ) from exc
    except httpx.HTTPError as exc:
        raise GreenhouseConnectionError(f"Could not reach Greenhouse: {exc}") from exc

    data = response.json()
    entries = [*data.get("questions", []), *data.get("location_questions", [])]
    return [_normalize_question(entry) for entry in entries]
