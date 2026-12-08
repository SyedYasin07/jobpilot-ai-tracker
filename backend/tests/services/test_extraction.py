import io

import docx
import pytest
from pypdf import PdfWriter

from app.core.config import settings
from app.services.errors import PayloadTooLargeError, ValidationError
from app.services.extraction import (
    DOCX_MIME,
    PDF_MIME,
    validate_and_extract_resume,
)


def make_valid_pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def make_valid_docx_bytes(text: str = "Senior Python Engineer\nFastAPI") -> bytes:
    document = docx.Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Skill"
    table.rows[0].cells[1].text = "PostgreSQL"
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def test_extract_valid_pdf() -> None:
    pdf_bytes = make_valid_pdf_bytes()
    mime, extracted = validate_and_extract_resume(
        filename="resume.pdf", content=pdf_bytes
    )
    assert mime == PDF_MIME
    assert isinstance(extracted, str)


def test_extract_valid_docx() -> None:
    docx_bytes = make_valid_docx_bytes()
    mime, extracted = validate_and_extract_resume(
        filename="resume.docx", content=docx_bytes
    )
    assert mime == DOCX_MIME
    assert "Senior Python Engineer" in extracted
    assert "Skill | PostgreSQL" in extracted


def test_reject_empty_file() -> None:
    with pytest.raises(ValidationError, match="empty"):
        validate_and_extract_resume(filename="resume.pdf", content=b"")


def test_reject_oversized_file(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "MAX_RESUME_SIZE_BYTES", 10)
    with pytest.raises(PayloadTooLargeError):
        validate_and_extract_resume(filename="resume.pdf", content=b"x" * 20)


def test_reject_unsupported_extension() -> None:
    with pytest.raises(ValidationError, match="PDF and DOCX"):
        validate_and_extract_resume(filename="resume.txt", content=b"hello world")


def test_reject_spoofed_pdf_magic_bytes() -> None:
    with pytest.raises(ValidationError, match="valid PDF"):
        validate_and_extract_resume(
            filename="fake.pdf", content=b"not actually a pdf file"
        )


def test_reject_spoofed_docx_magic_bytes() -> None:
    with pytest.raises(ValidationError, match="valid DOCX"):
        validate_and_extract_resume(
            filename="fake.docx", content=b"not actually a docx file"
        )
