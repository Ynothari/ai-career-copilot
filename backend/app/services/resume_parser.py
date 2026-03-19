from __future__ import annotations

import io
import os

from docx import Document
from pypdf import PdfReader

from utils.text_cleaning import normalize_text


class UnsupportedResumeFormat(ValueError):
    pass


def _ext_from_filename(filename: str) -> str:
    _, ext = os.path.splitext(filename.lower())
    return ext


def parse_resume_to_text(*, filename: str, content_type: str, data: bytes) -> str:
    ext = _ext_from_filename(filename)
    if ext == ".pdf" or "pdf" in (content_type or "").lower():
        text = _parse_pdf(data)
    elif ext in {".docx", ".doc"} or "word" in (content_type or "").lower():
        if ext != ".docx":
            raise UnsupportedResumeFormat("Only .docx is supported for Word files.")
        text = _parse_docx(data)
    else:
        raise UnsupportedResumeFormat("Unsupported file type. Upload a PDF or DOCX resume.")

    text = normalize_text(text)
    if len(text.strip()) < 200:
        raise ValueError("Resume text is too short after extraction.")
    return text


def _parse_pdf(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        parts.append(page_text)
    return "\n".join(parts)


def _parse_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    parts: list[str] = []
    for p in doc.paragraphs:
        if p.text:
            parts.append(p.text)
    return "\n".join(parts)

