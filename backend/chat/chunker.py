"""
Lightweight text chunker using tiktoken for token-aware splitting.

Strategy: RecursiveCharacterTextSplitter-style but pure Python + tiktoken.
No heavy LangChain dependency required.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List

import tiktoken

# ── Default tokenizer (matches GPT-4o / GPT-4o-mini) ─────────────────────────
_ENCODER = tiktoken.get_encoding("cl100k_base")


@dataclass
class Chunk:
    text: str
    token_count: int
    index: int
    source: str = ""
    metadata: dict = field(default_factory=dict)


def count_tokens(text: str) -> int:
    return len(_ENCODER.encode(text))


def _split_by_separators(text: str, separators: List[str]) -> List[str]:
    """Split text using a priority list of separators (recursive descent)."""
    if not separators:
        return [text]

    sep = separators[0]
    pattern = re.escape(sep)
    parts = re.split(f"({pattern})", text)

    # Re-attach separators to the preceding chunk
    chunks: List[str] = []
    current = ""
    for part in parts:
        if part == sep:
            current += part
        else:
            if current:
                chunks.append(current)
            current = part
    if current:
        chunks.append(current)

    return [c for c in chunks if c.strip()]


def chunk_text(
    text: str,
    max_tokens: int = 300,
    overlap_tokens: int = 50,
    source: str = "",
) -> List[Chunk]:
    """
    Split *text* into chunks of at most *max_tokens* with *overlap_tokens*
    context carried forward. Uses paragraph → sentence → word fallback.

    Returns a list of Chunk objects ready for embedding.
    """
    separators = ["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " ", ""]
    raw_chunks = _split_by_separators(text, separators[:3])

    chunks: List[Chunk] = []
    buffer = ""
    buffer_tokens = 0
    idx = 0

    for piece in raw_chunks:
        piece_tokens = count_tokens(piece)

        # If a single piece exceeds max_tokens, split it word by word
        if piece_tokens > max_tokens:
            words = piece.split(" ")
            for word in words:
                word_tokens = count_tokens(word + " ")
                if buffer_tokens + word_tokens > max_tokens:
                    if buffer.strip():
                        chunks.append(
                            Chunk(
                                text=buffer.strip(),
                                token_count=buffer_tokens,
                                index=idx,
                                source=source,
                            )
                        )
                        idx += 1
                        # Keep overlap: roll back last overlap_tokens worth of words
                        buffer = _trim_to_token_limit(buffer, overlap_tokens) + " "
                        buffer_tokens = count_tokens(buffer)
                buffer += word + " "
                buffer_tokens += word_tokens
        elif buffer_tokens + piece_tokens > max_tokens:
            if buffer.strip():
                chunks.append(
                    Chunk(
                        text=buffer.strip(),
                        token_count=buffer_tokens,
                        index=idx,
                        source=source,
                    )
                )
                idx += 1
                buffer = _trim_to_token_limit(buffer, overlap_tokens) + "\n"
                buffer_tokens = count_tokens(buffer)
            buffer += piece
            buffer_tokens += piece_tokens
        else:
            buffer += piece
            buffer_tokens += piece_tokens

    if buffer.strip():
        chunks.append(
            Chunk(
                text=buffer.strip(),
                token_count=buffer_tokens,
                index=idx,
                source=source,
            )
        )

    return chunks


def _trim_to_token_limit(text: str, max_tokens: int) -> str:
    """Return the last *max_tokens* worth of tokens from *text*."""
    tokens = _ENCODER.encode(text)
    return _ENCODER.decode(tokens[-max_tokens:])


def chunk_pdf_bytes(pdf_bytes: bytes, source: str = "upload.pdf") -> List[Chunk]:
    """
    Extract text from a PDF (bytes) and chunk it.
    Requires: pip install pypdf
    """
    try:
        from pypdf import PdfReader
        import io

        reader = PdfReader(io.BytesIO(pdf_bytes))
        pages = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages.append(f"[Page {i + 1}]\n{page_text}")
        full_text = "\n\n".join(pages)
        return chunk_text(full_text, source=source)
    except ImportError:
        raise ImportError("Install pypdf: pip install pypdf")


def chunk_url_content(url: str, max_tokens: int = 300) -> List[Chunk]:
    """
    Fetch a webpage and chunk its main text content.
    Requires: pip install trafilatura
    """
    try:
        import trafilatura

        downloaded = trafilatura.fetch_url(url)
        text = trafilatura.extract(downloaded) or ""
        return chunk_text(text, max_tokens=max_tokens, source=url)
    except ImportError:
        raise ImportError("Install trafilatura: pip install trafilatura")
