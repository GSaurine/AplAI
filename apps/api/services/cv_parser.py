"""Extracts plain text from an uploaded CV file (PDF or DOCX).

This only extracts raw text -- turning that text into structured profile
fields (name, skills, etc.) is an AI task, handled by
`AIProvider.parse_cv_text` in the pipeline, not here.
"""

import io

import docx
from pypdf import PdfReader

SUPPORTED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class UnsupportedCVFormat(ValueError):
    pass


def extract_text(file_bytes: bytes, mime_type: str) -> str:
    if mime_type == "application/pdf":
        return _extract_pdf_text(file_bytes)
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return _extract_docx_text(file_bytes)
    raise UnsupportedCVFormat(f"Unsupported CV mime type: {mime_type}")


def _extract_pdf_text(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def _extract_docx_text(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()
