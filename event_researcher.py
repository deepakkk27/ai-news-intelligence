"""
Event Researcher
Searches the web (free, no API key) for other outlets covering the same news
event, then scrapes the top results to gather full-text context. This
compensates for Economic Times / Times of India blocking direct scraping —
other publications (Reuters, NDTV, Business Standard, etc.) often cover the
same story without a paywall block.

Uses the free `ddgs` (DuckDuckGo Search) package — no API key, no account,
no billing required. Package was formerly called `duckduckgo-search`.
"""

import logging
import asyncio
from ddgs import DDGS
from ddgs.exceptions import DDGSException, RatelimitException, TimeoutException
from article_fetcher import fetch_full_article

logger = logging.getLogger(__name__)

# How many other sources to search for and try to scrape per article
MAX_SEARCH_RESULTS = 4
# Minimum combined character length worth keeping
MIN_BRIEF_LENGTH = 200

# Domains to skip in search results — avoid re-hitting the same blocked sources,
# and skip low-value aggregators/social sites that rarely have full article text
SKIP_DOMAINS = [
    "economictimes.indiatimes.com",
    "timesofindia.indiatimes.com",
    "twitter.com", "x.com", "reddit.com", "facebook.com",
    "youtube.com", "linkedin.com", "pinterest.com",
]


def _is_skippable(url: str) -> bool:
    return any(domain in url for domain in SKIP_DOMAINS)


def _search_sync(query: str, max_results: int) -> list:
    """Blocking DDG search call — run in a thread pool from async code."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results, safesearch="moderate"))
        return results
    except (DDGSException, RatelimitException, TimeoutException) as e:
        logger.warning(f"DuckDuckGo search failed for '{query[:50]}': {e}")
        return []
    except Exception as e:
        logger.warning(f"Unexpected search error for '{query[:50]}': {e}")
        return []


async def research_event(headline: str, description: str, source: str = "") -> str:
    """
    Searches the web for other outlets covering this same event, scrapes the
    top non-paywalled results, and returns a combined plain-text research brief.
    Returns empty string if nothing useful was found.
    """
    query = headline.strip()
    if len(query) > 120:
        query = query[:120]

    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(None, _search_sync, query, MAX_SEARCH_RESULTS + 2)

    if not results:
        logger.info(f"No search results found for: {headline[:50]}")
        return ""

    candidate_urls = [
        r["href"] for r in results
        if r.get("href") and not _is_skippable(r["href"])
    ][:MAX_SEARCH_RESULTS]

    if not candidate_urls:
        logger.info(f"No usable alternate sources found for: {headline[:50]}")
        return ""

    scrape_tasks = [
        loop.run_in_executor(None, fetch_full_article, url, "")
        for url in candidate_urls
    ]
    scraped_texts = await asyncio.gather(*scrape_tasks, return_exceptions=True)

    brief_parts = []
    for url, text in zip(candidate_urls, scraped_texts):
        if isinstance(text, Exception) or not text or len(text) < 150:
            continue
        brief_parts.append(f"[Source: {url}]\n{text[:2500]}")

    if not brief_parts:
        logger.info(f"Found {len(candidate_urls)} alternate links but none scraped successfully for: {headline[:50]}")
        return ""

    combined = "\n\n---\n\n".join(brief_parts)
    logger.info(
        f"Research brief built from {len(brief_parts)}/{len(candidate_urls)} alternate "
        f"sources ({len(combined)} chars) for: {headline[:50]}"
    )
    return combined