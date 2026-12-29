"""Shared shape for an ATS's application-form question schema, independent
of which ATS it came from."""

from typing import Literal

from pydantic import BaseModel

QuestionFieldType = Literal["text", "textarea", "select", "file"]


class ApplicationQuestion(BaseModel):
    label: str
    required: bool
    field_type: QuestionFieldType
    options: list[str] = []  # populated for "select" fields
