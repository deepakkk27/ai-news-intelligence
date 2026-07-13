"""
OCR Processor
Extracts raw text from a news-article screenshot.

Fallback chain (configurable in config.py via OCR_ENGINE_ORDER):
    1. PaddleOCR   - best accuracy for dense article layouts, GPU optional
    2. EasyOCR     - good general-purpose fallback, pure PyTorch
    3. Tesseract   - always-available last resort (needs system binary)

Each engine is loaded lazily and only once per process (module-level cache),
since model init is expensive. If an engine's dependency isn't installed,
or it fails at runtime, we log a warning and fall through to the next one.
"""

import logging
from functools import lru_cache
from typing import Optional

from config import OCR_ENGINE_ORDER

logger = logging.getLogger(__name__)


class OCRUnavailableError(Exception):
    """Raised when no OCR engine could process the image."""


# ---------------------------------------------------------------------------
# Engine loaders (lazy + cached so we only pay model-load cost once)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _get_paddle_engine():
    from paddleocr import PaddleOCR
    return PaddleOCR(use_angle_cls=True, lang="en", show_log=False)


@lru_cache(maxsize=1)
def _get_easyocr_engine():
    import easyocr
    return easyocr.Reader(["en"], gpu=False)


def _run_paddle(image_path: str) -> str:
    engine = _get_paddle_engine()
    result = engine.ocr(image_path, cls=True)
    lines = []
    for page in result or []:
        for entry in page or []:
            # entry format: [box, (text, confidence)]
            text = entry[1][0]
            if text:
                lines.append(text)
    return "\n".join(lines)


def _run_easyocr(image_path: str) -> str:
    reader = _get_easyocr_engine()
    result = reader.readtext(image_path, detail=0, paragraph=True)
    return "\n".join(result)


def _run_tesseract(image_path: str) -> str:
    import pytesseract
    from PIL import Image
    image = Image.open(image_path)
    return pytesseract.image_to_string(image)


_ENGINE_DISPATCH = {
    "paddleocr": _run_paddle,
    "easyocr": _run_easyocr,
    "tesseract": _run_tesseract,
}


def extract_text_from_image(image_path: str) -> str:
    """
    Runs OCR on a single image, trying engines in the configured fallback
    order. Returns the raw extracted text (unclean). Raises
    OCRUnavailableError only if every configured engine fails.
    """
    last_error: Optional[Exception] = None

    for engine_name in OCR_ENGINE_ORDER:
        runner = _ENGINE_DISPATCH.get(engine_name)
        if runner is None:
            logger.warning(f"Unknown OCR engine '{engine_name}' in config, skipping")
            continue

        try:
            text = runner(image_path)
            if text and len(text.strip()) > 20:
                logger.info(
                    f"OCR succeeded with '{engine_name}' for {image_path} "
                    f"({len(text)} chars)"
                )
                return text
            logger.warning(
                f"OCR engine '{engine_name}' returned too little text for "
                f"{image_path}, trying next engine"
            )
        except ImportError as e:
            logger.warning(f"OCR engine '{engine_name}' not installed ({e}), trying next")
            last_error = e
        except Exception as e:
            logger.error(f"OCR engine '{engine_name}' failed on {image_path}: {e}")
            last_error = e

    raise OCRUnavailableError(
        f"All OCR engines failed for {image_path}. Last error: {last_error}"
    )
