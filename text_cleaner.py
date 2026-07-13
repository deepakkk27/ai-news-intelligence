"""
Text Cleaner
Cleans raw OCR output from a news-article screenshot before it is sent to
the GPT intelligence layer.

Removes: ads, subscribe prompts, navigation chrome, share-button labels,
footer boilerplate, and page metadata noise that OCR commonly picks up
from screenshots (menu bars, cookie banners, related-article rails, etc).

Keeps: headline, byline/source, date, and the main article body.
"""

import re
import logging

logger = logging.getLogger(__name__)

# Lines matching any of these patterns (case-insensitive) are dropped entirely.
NOISE_LINE_PATTERNS = [
    r"^subscribe\b", r"^sign up\b", r"^sign in\b", r"^log ?in\b",
    r"\bfree trial\b", r"\bunlock (this )?story\b", r"\bcontinue reading\b",
    r"^advertisement$", r"^ad$", r"\bsponsored\b",
    r"^share\b", r"^tweet\b", r"^whatsapp$", r"^facebook$", r"^linkedin$",
    r"^comments?$", r"^\d+ comments?$",
    r"^home\s*[|>]", r"^menu$", r"^search$",
    r"^follow us\b", r"^download (the )?app\b", r"^get the app\b",
    r"^also read[:\-]?", r"^read more[:\-]?", r"^related (articles?|stories?)\b",
    r"^trending (now|news)?$", r"^more from\b", r"^recommended for you\b",
    r"^cookie(s)? (policy|notice|settings)\b", r"\baccept cookies\b",
    r"^privacy policy$", r"^terms of (use|service)$", r"^copyright ©",
    r"^all rights reserved$", r"^\(reuters\)$" if False else r"^$",  # placeholder no-op kept simple
    r"^next story$", r"^previous story$", r"^\d+ mins? read$",
    r"^listen to this article$", r"^text size\b",
]

_COMPILED_NOISE = [re.compile(p, re.IGNORECASE) for p in NOISE_LINE_PATTERNS]

# Common OCR artifacts / stray symbols that add no value on their own
JUNK_ONLY_LINE = re.compile(r"^[\W_]{1,6}$")


def _is_noise_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if JUNK_ONLY_LINE.match(stripped):
        return True
    for pattern in _COMPILED_NOISE:
        if pattern.search(stripped):
            return True
    return False


def clean_ocr_text(raw_text: str) -> str:
    """
    Strips known noise patterns line-by-line and collapses excess
    whitespace. Returns clean text ready for the AI intelligence layer.
    """
    if not raw_text:
        return ""

    lines = raw_text.splitlines()
    kept = []

    for line in lines:
        if _is_noise_line(line):
            continue
        # Collapse repeated whitespace within a line
        cleaned_line = re.sub(r"\s{2,}", " ", line.strip())
        kept.append(cleaned_line)

    # Collapse consecutive duplicate lines (OCR sometimes repeats headline/nav)
    deduped = []
    for line in kept:
        if deduped and deduped[-1].lower() == line.lower():
            continue
        deduped.append(line)

    cleaned = "\n".join(deduped).strip()
    logger.info(f"Cleaned OCR text: {len(raw_text)} -> {len(cleaned)} chars")
    return cleaned


def looks_sufficient(cleaned_text: str, min_chars: int = 200) -> bool:
    """Quick sanity check that enough article content survived cleaning."""
    return bool(cleaned_text) and len(cleaned_text) >= min_chars
