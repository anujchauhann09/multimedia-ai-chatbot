from dataclasses import dataclass

from backend.app.core.config import get_settings

settings = get_settings()

# sensible defaults — tune via env if needed
DEFAULT_CHUNK_SIZE: int = 500      # characters
DEFAULT_CHUNK_OVERLAP: int = 100   # characters


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int   # position within the document
    text: str


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[TextChunk]:
    """
    split *text* into overlapping fixed-size character chunks

    returns an ordered list of TextChunk objects.
    empty or whitespace-only text returns an empty list
    """
    text = text.strip()
    if not text:
        return []

    chunks: list[TextChunk] = []
    start = 0
    index = 0

    while start < len(text):
        end = start + chunk_size
        chunk_text_slice = text[start:end].strip()
        if chunk_text_slice:
            chunks.append(TextChunk(chunk_index=index, text=chunk_text_slice))
            index += 1
        start += chunk_size - overlap  # slide window with overlap

    return chunks
