"""
Extracts raw text (with page numbers where applicable) from PDF, DOCX and TXT files.
Returns a list of (page_number, text) tuples so downstream chunking can retain
page-level citation information.
"""
import io
from typing import List, Tuple

from PyPDF2 import PdfReader
from docx import Document as DocxDocument


class TextExtractionError(Exception):
    pass


def extract_text(file_bytes: bytes, file_ext: str) -> List[Tuple[int, str]]:
    try:
        if file_ext == "pdf":
            return _extract_pdf(file_bytes)
        elif file_ext == "docx":
            return _extract_docx(file_bytes)
        elif file_ext == "txt":
            return _extract_txt(file_bytes)
        else:
            raise TextExtractionError(f"No extractor available for file type '.{file_ext}'")
    except TextExtractionError:
        raise
    except Exception as exc:
        raise TextExtractionError(f"Failed to extract text: {exc}") from exc


def _extract_pdf(file_bytes: bytes) -> List[Tuple[int, str]]:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append((i, text))
    if not pages:
        raise TextExtractionError("No extractable text found in PDF (it may be a scanned/image-only document).")
    return pages


def _extract_docx(file_bytes: bytes) -> List[Tuple[int, str]]:
    doc = DocxDocument(io.BytesIO(file_bytes))
    full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    if not full_text.strip():
        raise TextExtractionError("No extractable text found in DOCX document.")
    # DOCX has no reliable page boundaries without a rendering engine; treat as one page.
    return [(1, full_text)]


def _extract_txt(file_bytes: bytes) -> List[Tuple[int, str]]:
    try:
        text = file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1")
    if not text.strip():
        raise TextExtractionError("Text file is empty.")
    return [(1, text)]
