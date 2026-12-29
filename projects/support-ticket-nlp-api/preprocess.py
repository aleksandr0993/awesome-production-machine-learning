"""Text normalization for ticket routing."""

from __future__ import annotations

import re

MAX_TEXT_LENGTH = 2000
_WHITESPACE = re.compile(r"\s+")
_NON_TEXT = re.compile(r"[^a-z0-9\s]")


def normalize_text(text: str) -> str:
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("text must not be empty")
    if len(cleaned) > MAX_TEXT_LENGTH:
        raise ValueError(f"text exceeds {MAX_TEXT_LENGTH} characters")
    cleaned = _NON_TEXT.sub(" ", cleaned)
    cleaned = _WHITESPACE.sub(" ", cleaned).strip()
    if not cleaned:
        raise ValueError("text must contain letters or digits")
    return cleaned
