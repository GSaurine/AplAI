"""Output parsing with a JSON-first, regex-fallback strategy.

Frontier models reliably return the requested JSON object. Small local
models (Ollama) often don't, so every parse_* function falls back to a
line-oriented regex extraction of the "compact" prompt format and flags the
result as degraded rather than raising, so a full-auto pipeline run doesn't
hard-fail on a weak model.
"""

import json
import re

from apps.api.ai_providers.base import (
    EmailDraftDTO,
    JobListingDTO,
    ProfileExtractionDTO,
    ScoreResultDTO,
    SuggestedAnswerDTO,
)
from apps.api.job_sources.application_form import ApplicationQuestion

_JSON_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)
_JSON_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)


def _extract_json(text: str) -> dict | None:
    match = _JSON_OBJECT_RE.search(text)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def _line_value(text: str, label: str) -> str | None:
    match = re.search(rf"^{label}\s*:\s*(.+)$", text, re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else None


def _csv_list(value: str | None) -> list[str]:
    if not value or value.strip().lower() in ("none", "n/a", "unknown"):
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_score_response(text: str) -> ScoreResultDTO:
    data = _extract_json(text)
    if data is not None:
        try:
            return ScoreResultDTO(**data)
        except (TypeError, ValueError):
            pass

    score_raw = _line_value(text, "SCORE")
    score = int(re.sub(r"\D", "", score_raw)) if score_raw and re.search(r"\d", score_raw) else 0
    return ScoreResultDTO(
        fit_score=max(0, min(100, score)),
        rationale_text=_line_value(text, "WHY") or "Model did not return a structured rationale.",
        matched_skills=_csv_list(_line_value(text, "MATCHED")),
        missing_skills=_csv_list(_line_value(text, "MISSING")),
        parse_degraded=True,
    )


def parse_email_response(text: str) -> EmailDraftDTO:
    data = _extract_json(text)
    if data is not None:
        try:
            return EmailDraftDTO(**data)
        except (TypeError, ValueError):
            pass

    subject = _line_value(text, "SUBJECT") or "Application"
    body_match = re.search(r"^BODY\s*:?\s*\n(.+)", text, re.IGNORECASE | re.DOTALL | re.MULTILINE)
    body = body_match.group(1).strip() if body_match else text.strip()
    return EmailDraftDTO(subject=subject, body_text=body, parse_degraded=True)


def parse_cv_response(text: str) -> ProfileExtractionDTO:
    data = _extract_json(text)
    if data is not None:
        try:
            return ProfileExtractionDTO(**data)
        except (TypeError, ValueError):
            pass

    years_raw = _line_value(text, "YEARS")
    years = float(re.sub(r"[^\d.]", "", years_raw)) if years_raw and re.search(r"\d", years_raw) else None
    return ProfileExtractionDTO(
        full_name=_line_value(text, "NAME"),
        email=_line_value(text, "EMAIL"),
        phone=_line_value(text, "PHONE"),
        headline=_line_value(text, "HEADLINE"),
        skills=_csv_list(_line_value(text, "SKILLS")),
        years_experience=years,
        # Weak local models can't reliably produce nested work_experience/
        # education JSON via the compact prompt, so those are left empty
        # here rather than guessed at.
        parse_degraded=True,
    )


def parse_job_response(text: str) -> JobListingDTO:
    data = _extract_json(text)
    if data is not None:
        try:
            return JobListingDTO(**data)
        except (TypeError, ValueError):
            # Valid JSON, but the wrong shape for JobListingDTO -- most often
            # the model legitimately reporting "no job posting here" as
            # {"title": null, "company": null, ...}. That's still a
            # structured answer, not garbled text, so coerce it to empty
            # fields (the caller checks for these) rather than falling
            # through to the regex fallback below, which would otherwise
            # dump this raw JSON into description_text.
            try:
                return JobListingDTO(
                    title=data.get("title") or "",
                    company=data.get("company") or "",
                    location=data.get("location"),
                    description_text=data.get("description_text") or "",
                    salary_min=data.get("salary_min"),
                    salary_max=data.get("salary_max"),
                )
            except (TypeError, ValueError):
                pass

    # No usable TITLE/COMPANY lines either -- leave them empty rather than
    # inventing "Untitled role @ Unknown company" placeholders. The caller
    # (ingest_manual_job) treats an empty title/company as a failed
    # extraction and surfaces a clear error instead of saving a blank job.
    return JobListingDTO(
        title=_line_value(text, "TITLE") or "",
        company=_line_value(text, "COMPANY") or "",
        location=_line_value(text, "LOCATION"),
        description_text=_line_value(text, "DESCRIPTION") or text.strip(),
    )


def _find_answer_for_label(label: str, by_label: dict[str, str]) -> str | None:
    """Exact match first; falls back to substring matching in either
    direction, since models sometimes echo back a label with extra
    surrounding text (e.g. "First Name (required: True)") despite being
    asked not to."""
    if label in by_label:
        return by_label[label]
    for returned_label, answer in by_label.items():
        if label in returned_label or returned_label in label:
            return answer
    return None


def parse_application_questions_response(
    text: str, questions: list[ApplicationQuestion]
) -> list[SuggestedAnswerDTO]:
    """Always returns exactly one SuggestedAnswerDTO per input question, in
    the same order -- regardless of how many the model actually answered --
    so the UI can zip results 1:1 with the form fields it's showing."""
    match = _JSON_ARRAY_RE.search(text)
    if match:
        try:
            parsed = json.loads(match.group(0))
            by_label = {
                str(item.get("label", "")).strip(): str(item.get("suggested_answer", "")).strip()
                for item in parsed
                if isinstance(item, dict)
            }
            return [
                SuggestedAnswerDTO(label=q.label, suggested_answer=_find_answer_for_label(q.label, by_label) or "")
                for q in questions
            ]
        except (json.JSONDecodeError, TypeError, AttributeError):
            pass

    answer_lines = re.findall(r"^ANSWER\s*:\s*(.*)$", text, re.IGNORECASE | re.MULTILINE)
    return [
        SuggestedAnswerDTO(
            label=q.label,
            suggested_answer=(answer_lines[i].strip() if i < len(answer_lines) else ""),
            parse_degraded=True,
        )
        for i, q in enumerate(questions)
    ]
