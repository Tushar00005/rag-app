"""
Text cleaning and chunking. Splits page text into overlapping, meaningfully
sized chunks suitable for embedding, while retaining the source page number.
"""
import re
from dataclasses import dataclass
from typing import List, Tuple

from app.config.settings import get_settings

settings = get_settings()


@dataclass
class Chunk:
    content: str
    page_number: int


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_pages(pages: List[Tuple[int, str]], chunk_size: int = None, overlap: int = None) -> List[Chunk]:
    """
    Splits each page's text into chunks of approximately `chunk_size` characters
    with `overlap` characters shared between consecutive chunks, breaking on
    sentence/paragraph boundaries where possible.
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP

    chunks: List[Chunk] = []

    for page_number, raw_text in pages:
        text = clean_text(raw_text)
        if not text:
            continue

        sentences = re.split(r"(?<=[.!?])\s+", text)
        current = ""

        for sentence in sentences:
            if len(current) + len(sentence) + 1 <= chunk_size:
                current = f"{current} {sentence}".strip()
            else:
                if current:
                    chunks.append(Chunk(content=current, page_number=page_number))
                    # Start next chunk with overlap from the tail of the previous one
                    tail = current[-overlap:] if overlap > 0 else ""
                    current = f"{tail} {sentence}".strip()
                else:
                    # Single sentence longer than chunk_size: hard-split it
                    for i in range(0, len(sentence), chunk_size):
                        chunks.append(Chunk(content=sentence[i:i + chunk_size], page_number=page_number))
                    current = ""

        if current:
            chunks.append(Chunk(content=current, page_number=page_number))

    return chunks
