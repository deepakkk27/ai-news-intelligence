"""
Article Store
In-memory store for the screenshot pipeline. Phase 2 will replace this
with a PostgreSQL table.

Both the digest (Stage 1) and the full newsletter (Stage 2) are generated
together at /run time now, so each store entry is complete from the start
— there's no more "generate on first read" step.
"""

from typing import Optional

# In-memory store: { article_id: {"digest": ..., "cleaned_text": ..., "newsletter": ...} }
_store: dict = {}


def save_entry(article_id: str, digest: dict, cleaned_text: str, newsletter: Optional[dict]) -> str:
    """Save the complete entry (digest + cached OCR text + full newsletter) for an article."""
    _store[article_id] = {
        "digest": digest,
        "cleaned_text": cleaned_text,
        "newsletter": newsletter,
    }
    return article_id


def get_entry(article_id: str) -> Optional[dict]:
    """Retrieve the full store entry (digest + cleaned_text + newsletter) by ID."""
    return _store.get(article_id)


def clear():
    """Clear all stored articles (called at start of each /run before rebuilding)."""
    _store.clear()


def count() -> int:
    return len(_store)


def all_digests() -> list:
    return [entry["digest"] for entry in _store.values()]