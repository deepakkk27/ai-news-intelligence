from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from screenshot_collector import list_screenshots, mark_processed, load_digest_cache, save_to_digest_cache
from onedrive_sync import sync_new_screenshots
from email_sender import send_article_email
from ocr_processor import extract_text_from_image, OCRUnavailableError
from text_cleaner import clean_ocr_text, looks_sufficient
from intelligence_agent import process_articles
from newsletter_writer import write_newsletter
from article_page import render_article_page
import article_store as store
from config import settings
import logging
import os
import asyncio

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="AI News Intelligence Agent", version="4.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=FileResponse)
def serve_dashboard():
    path = os.path.join(os.getcwd(), "dashboard.html")
    if not os.path.exists(path):
        return JSONResponse(status_code=404, content={"error": f"dashboard.html not found at {path}"})
    return FileResponse(path, media_type="text/html")


def _ocr_and_clean(shot: dict) -> dict:
    """
    Runs synchronously in a thread pool executor per screenshot.
    Returns shot dict enriched with cleaned_text, or an _error key.
    """
    filename = shot["filename"]
    path = shot["path"]
    try:
        raw_text = extract_text_from_image(path)
    except OCRUnavailableError as e:
        logger.error(f"OCR failed for {filename}: {e}")
        shot["_error"] = f"ocr_failed: {e}"
        return shot

    cleaned = clean_ocr_text(raw_text)
    if not looks_sufficient(cleaned):
        logger.warning(f"Insufficient cleaned text for {filename} ({len(cleaned)} chars)")
        shot["_error"] = "insufficient_text_after_cleaning"
        return shot

    shot["cleaned_text"] = cleaned
    return shot


@app.get("/run")
async def run_pipeline():
    """
    Full pipeline, run eagerly for every new screenshot (both stages, in
    parallel across articles):
    1. Scan news_screenshots/ for new, unprocessed images
    2. OCR each new image (PaddleOCR -> EasyOCR -> Tesseract fallback)
    3. Clean extracted text (strip ads/nav/share/footer noise)
    4. GPT digest pass: relevance filter (AI news only) + short
       headline/summary/business_impact/priority, for the feed card
    5. GPT full-newsletter pass: complete end-to-end story, generated
       CONCURRENTLY with step 4 finishing for every AI-related article —
       so by the time /run returns, every article's full story is already
       written and GET /article/{id} just serves it instantly, with no
       10-15s wait on click.
    6. Persist digest + cleaned text + full newsletter per article to disk,
       so previously-found articles keep showing up on future /run calls
       and after server restarts, instead of disappearing.
    7. Rebuild the in-memory store from the full cache (old + new) and
       return the accumulated AI-news feed.

    Screenshots already in the cache are NOT re-OCR'd or re-sent to GPT —
    only genuinely new files in the folder incur that cost.
    """
    logger.info("Pipeline started (screenshot/OCR mode, full newsletters generated eagerly)")

    onedrive_summary = sync_new_screenshots()
    if onedrive_summary.get("enabled"):
        logger.info(
            f"OneDrive sync: {onedrive_summary['downloaded']} new, "
            f"{onedrive_summary['skipped']} already local, {onedrive_summary['errors']} errors"
        )

    shots = list_screenshots(only_new=True)
    logger.info(f"Found {len(shots)} new screenshot(s) to process")

    ocr_failures = []
    new_ai_digests = []

    if shots:
        loop = asyncio.get_event_loop()
        ocr_tasks = [loop.run_in_executor(None, _ocr_and_clean, shot) for shot in shots]
        ocr_results = await asyncio.gather(*ocr_tasks)

        ocr_failures = [s for s in ocr_results if s.get("_error")]
        for f in ocr_failures:
            logger.warning(f"Skipping screenshot due to OCR/cleaning failure: {f['filename']} — {f['_error']}")

        usable_shots = [s for s in ocr_results if "cleaned_text" in s]
        logger.info(f"{len(usable_shots)}/{len(shots)} new screenshots produced usable text")

        if usable_shots:
            digest_inputs = [
                {"cleaned_text": s["cleaned_text"], "filename": s["filename"]}
                for s in usable_shots
            ]
            digests = await process_articles(digest_inputs)
            shot_by_filename = {s["filename"]: s for s in usable_shots}

            ai_digests_with_shots = []
            for digest in digests:
                filename = digest.get("_source_filename", "")
                if not digest.get("is_ai_related"):
                    logger.info(f"Not AI-related or failed extraction: {filename} ({digest.get('_error', 'n/a')})")
                    # Still mark as processed so we don't keep re-spending
                    # OCR+GPT on a screenshot that isn't AI news every run.
                    shot = shot_by_filename.get(filename, {})
                    if shot.get("file_hash"):
                        mark_processed(shot["file_hash"], filename)
                    continue

                digest.pop("_source_filename", None)
                shot = shot_by_filename.get(filename, {})
                ai_digests_with_shots.append((digest, shot))

            # Generate the full newsletter for every AI-related article
            # concurrently, right now, instead of waiting for a reader to
            # click into it later.
            newsletter_tasks = [
                write_newsletter(digest, shot.get("cleaned_text", ""))
                for digest, shot in ai_digests_with_shots
            ]
            newsletters = await asyncio.gather(*newsletter_tasks) if newsletter_tasks else []

            for (digest, shot), newsletter in zip(ai_digests_with_shots, newsletters):
                filename = shot.get("filename", "")
                article_id = shot.get("file_hash", filename)

                if newsletter is None:
                    logger.warning(f"Full newsletter generation failed for: {digest.get('headline', '')[:50]}")

                save_to_digest_cache(article_id, digest, shot.get("cleaned_text", ""), newsletter)
                mark_processed(article_id, filename, article_id)
                new_ai_digests.append(digest)

    # Rebuild the in-memory store from the full persisted cache (old + new)
    # so previously-found articles remain visible and their article IDs
    # keep working for GET /article/{id}.
    store.clear()
    cache = load_digest_cache()
    for article_id, entry in cache.items():
        store.save_entry(article_id, entry["digest"], entry.get("cleaned_text", ""), entry.get("newsletter"))

    all_digests = []
    for article_id, entry in cache.items():
        d = dict(entry["digest"])
        d["article_id"] = article_id
        all_digests.append(d)

    logger.info(
        f"New AI-related articles this run: {len(new_ai_digests)}. "
        f"Total AI-related articles in feed: {len(all_digests)}"
    )

    return {
        "onedrive_sync": onedrive_summary,
        "new_screenshots_found": len(shots),
        "ocr_failures": len(ocr_failures),
        "new_ai_related_count": len(new_ai_digests),
        "total_ai_related_count": len(all_digests),
        "results": all_digests,
    }


@app.get("/article/{article_id}", response_class=HTMLResponse)
async def serve_article(article_id: str):
    """
    Serves the full newsletter, generated ahead of time by /run.
    If, for some reason, the newsletter wasn't generated yet (e.g. it
    failed during /run), this falls back to generating it on demand here
    rather than showing a broken page.
    """
    entry = store.get_entry(article_id)
    if not entry:
        raise HTTPException(
            status_code=404,
            detail="Article not found. Please run Fetch Latest News again — articles reset on each run."
        )

    if entry["newsletter"] is None:
        newsletter = await write_newsletter(entry["digest"], entry["cleaned_text"])
        if newsletter is None:
            raise HTTPException(
                status_code=502,
                detail="Could not generate the full newsletter for this article. Try again."
            )
        save_to_digest_cache(article_id, entry["digest"], entry["cleaned_text"], newsletter)
        store.save_entry(article_id, entry["digest"], entry["cleaned_text"], newsletter)
        entry = store.get_entry(article_id)

    html = render_article_page(entry["digest"], entry["newsletter"])
    return HTMLResponse(content=html)


@app.get("/screenshots")
def preview_screenshots():
    """Debug endpoint: preview which screenshots would be picked up (analogous to old /feeds)."""
    shots = list_screenshots(only_new=False)
    return {"count": len(shots), "screenshots": [s["filename"] for s in shots]}


@app.get("/debug/ocr/{filename}")
def debug_ocr(filename: str):
    """
    Debug endpoint: run OCR + cleaning on one screenshot and return both the
    raw and cleaned text, without touching GPT or the article store. Use
    this to check whether OCR is actually reading the full article body
    before worrying about the GPT relevance filter.
    """
    from config import settings
    path = os.path.join(settings.screenshot_folder, filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"No such screenshot: {path}")

    try:
        raw_text = extract_text_from_image(path)
    except OCRUnavailableError as e:
        raise HTTPException(status_code=502, detail=f"OCR failed: {e}")

    cleaned = clean_ocr_text(raw_text)

    return {
        "filename": filename,
        "raw_text_length": len(raw_text),
        "raw_text": raw_text,
        "cleaned_text_length": len(cleaned),
        "cleaned_text": cleaned,
        "looks_sufficient": looks_sufficient(cleaned),
    }


class ShareRequest(BaseModel):
    emails: list[EmailStr]


@app.post("/share/{article_id}")
def share_article(article_id: str, req: ShareRequest):
    """
    Emails the headline + short summary + a link to the full generated
    newsletter page to one or more recipients. Deliberately does NOT
    include business_impact or any other insight fields — just enough to
    get the reader to click through and read the full story.
    """
    entry = store.get_entry(article_id)
    if not entry:
        raise HTTPException(
            status_code=404,
            detail="Article not found. Please run Fetch Latest News again — articles reset on each run."
        )

    digest = entry["digest"]
    headline = digest.get("headline", "AI News Update")
    summary = digest.get("summary", "")
    source = digest.get("source", "")
    article_link = f"{settings.base_url.rstrip('/')}/article/{article_id}"

    try:
        result = send_article_email(
            to_emails=req.emails,
            headline=headline,
            summary=summary,
            article_link=article_link,
            source=source,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "article_id": article_id,
        "sent_count": len(result["sent"]),
        "failed_count": len(result["failed"]),
        "sent": result["sent"],
        "failed": result["failed"],
    }