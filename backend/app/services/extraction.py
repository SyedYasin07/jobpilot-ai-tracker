import io
from pathlib import Path

import docx
import filetype
from pypdf import PdfReader

from app.core.config import settings
from app.services.errors import PayloadTooLargeError, ValidationError

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
ALLOWED_PDF_MIMES = {PDF_MIME}
ALLOWED_DOCX_MIMES = {DOCX_MIME, "application/zip"}


def _clean_text(text: str) -> str:
    # Strip NUL bytes which PostgreSQL TEXT columns reject
    cleaned = text.replace("\x00", "")
    lines = [line.strip() for line in cleaned.splitlines()]
    return "\n".join(line for line in lines if line)


def _extract_pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        parts = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise ValidationError("Unable to parse PDF file") from exc
    return _clean_text("\n".join(parts))


def _extract_docx_text(content: bytes) -> str:
    try:
        document = docx.Document(io.BytesIO(content))
        parts = [p.text for p in document.paragraphs if p.text]
        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                )
                if row_text:
                    parts.append(row_text)
    except Exception as exc:
        raise ValidationError("Unable to parse DOCX file") from exc
    return _clean_text("\n".join(parts))


def validate_and_extract_resume(
    *,
    filename: str,
    content: bytes,
) -> tuple[str, str]:
    if not content:
        raise ValidationError("Uploaded file is empty")

    if len(content) > settings.MAX_RESUME_SIZE_BYTES:
        raise PayloadTooLargeError(
            f"Resume exceeds maximum allowed size of {settings.MAX_RESUME_SIZE_BYTES} bytes"
        )

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError("Only PDF and DOCX resume files are supported")

    kind = filetype.guess(content)
    detected_mime = kind.mime if kind is not None else ""

    if ext == ".pdf":
        if detected_mime not in ALLOWED_PDF_MIMES:
            raise ValidationError("File content does not match a valid PDF")
        return PDF_MIME, _extract_pdf_text(content)

    if detected_mime not in ALLOWED_DOCX_MIMES:
        raise ValidationError("File content does not match a valid DOCX")
    return DOCX_MIME, _extract_docx_text(content)
