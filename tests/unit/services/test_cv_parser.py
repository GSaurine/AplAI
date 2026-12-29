import io

import docx
import pytest

from apps.api.services.cv_parser import UnsupportedCVFormat, extract_text


def test_extract_docx_text_round_trip():
    document = docx.Document()
    document.add_paragraph("Ada Lovelace")
    document.add_paragraph("Python, SQL, FastAPI")
    buffer = io.BytesIO()
    document.save(buffer)

    text = extract_text(
        buffer.getvalue(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert "Ada Lovelace" in text
    assert "Python, SQL, FastAPI" in text


def test_unsupported_mime_type_raises():
    with pytest.raises(UnsupportedCVFormat):
        extract_text(b"not a real file", "image/png")
