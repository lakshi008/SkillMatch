"""Resume text extraction, entirely in memory.

Privacy contract (see docs/PRIVACY.md): bytes arrive in the request, are parsed here into
text, skills are extracted, and the bytes and text go out of scope when the request ends.
Nothing is written to disk, stored in the database, or passed to the logger.
"""

from __future__ import annotations

import io

from pypdf import PdfReader

PDF_TYPES = {"application/pdf"}
DOCX_TYPES = {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"}
MAX_CHARS = 30_000


class ResumeParseError(ValueError):
    pass


def extract_resume_text(data: bytes, filename: str = "", content_type: str = "") -> str:
    name = filename.lower()
    if content_type in PDF_TYPES or name.endswith(".pdf") or data[:4] == b"%PDF":
        try:
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages[:10])
        except Exception as exc:
            raise ResumeParseError("Could not read this PDF. Try exporting it again.") from exc
    elif content_type in DOCX_TYPES or name.endswith(".docx") or data[:2] == b"PK":
        try:
            from docx import Document

            doc = Document(io.BytesIO(data))
            parts = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
            text = "\n".join(parts)
        except Exception as exc:
            raise ResumeParseError("Could not read this DOCX file.") from exc
    else:
        raise ResumeParseError("Upload a PDF or DOCX file.")
    text = text.strip()
    if not text:
        raise ResumeParseError(
            "No text found. If this is a scanned PDF, enter your skills manually instead."
        )
    return text[:MAX_CHARS]
