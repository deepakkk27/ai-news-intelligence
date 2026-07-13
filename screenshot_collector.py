"""
Screenshot Collector
Scans the configured screenshot folder for new, unprocessed article images
and hands them to the OCR + cleaning pipeline.

Replaces rss_collector.py as the ingestion layer. Keeps a small processed-log
JSON file so re-running the pipeline doesn't re-OCR images that were already
turned into newsletters (mirrors the old dedupe-by-URL behavior, but by file
hash here since there's no URL anymore).
"""

import os
import json
import hashlib
import logging
from typing import List, Dict

from config import settings, SUPPORTED_EXTENSIONS

logger = logging.getLogger(__name__)


def _file_hash(path: str) -> str:
    """Stable content hash so identical screenshots aren't reprocessed."""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _load_processed_log() -> Dict[str, dict]:
    path = settings.processed_log_path
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Could not read processed log at {path}: {e}")
        return {}


def _save_processed_log(log: Dict[str, dict]) -> None:
    path = settings.processed_log_path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path, "w") as f:
            json.dump(log, f, indent=2)
    except Exception as e:
        logger.error(f"Could not write processed log at {path}: {e}")


def mark_processed(file_hash: str, filename: str, article_id: str = "") -> None:
    log = _load_processed_log()
    log[file_hash] = {"filename": filename, "article_id": article_id}
    _save_processed_log(log)


# ---------------------------------------------------------------------------
# Digest cache: persists the actual digest + cleaned text for every
# already-processed screenshot, so previously-found AI articles keep
# showing up in the feed on later /run calls (and after a server restart)
# instead of disappearing once they're no longer "new".
# ---------------------------------------------------------------------------

_DIGEST_CACHE_PATH_SUFFIX = ".digest_cache.json"


def _digest_cache_path() -> str:
    folder = os.path.dirname(settings.processed_log_path) or settings.screenshot_folder
    return os.path.join(folder, _DIGEST_CACHE_PATH_SUFFIX)


def load_digest_cache() -> Dict[str, dict]:
    """Returns { article_id: {"digest": ..., "cleaned_text": ...} } for every
    screenshot that has ever been successfully processed."""
    path = _digest_cache_path()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Could not read digest cache at {path}: {e}")
        return {}


def save_to_digest_cache(article_id: str, digest: dict, cleaned_text: str, newsletter: dict = None) -> None:
    cache = load_digest_cache()
    cache[article_id] = {"digest": digest, "cleaned_text": cleaned_text, "newsletter": newsletter}
    path = _digest_cache_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path, "w") as f:
            json.dump(cache, f, indent=2)
    except Exception as e:
        logger.error(f"Could not write digest cache at {path}: {e}")


def list_screenshots(only_new: bool = True) -> List[Dict]:
    """
    Returns a list of {filename, path, file_hash} for images in the
    screenshot folder. If only_new=True, skips images already recorded
    in the processed log.
    """
    folder = settings.screenshot_folder
    if not os.path.isdir(folder):
        logger.warning(f"Screenshot folder does not exist: {folder}")
        os.makedirs(folder, exist_ok=True)
        return []

    processed_log = _load_processed_log() if only_new else {}
    results = []

    for filename in sorted(os.listdir(folder)):
        if not filename.lower().endswith(SUPPORTED_EXTENSIONS):
            continue
        path = os.path.join(folder, filename)
        if not os.path.isfile(path):
            continue

        try:
            file_hash = _file_hash(path)
        except Exception as e:
            logger.error(f"Could not hash {path}: {e}")
            continue

        if only_new and file_hash in processed_log:
            logger.debug(f"Skipping already-processed screenshot: {filename}")
            continue

        results.append({"filename": filename, "path": path, "file_hash": file_hash})

    logger.info(f"Found {len(results)} screenshot(s) to process in {folder}")
    return results