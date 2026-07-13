"""
RSS Collection Layer
- Fetches articles from all configured feeds
- Parses into a standardized structure
- Filters out anything older than 48 hours
- Deduplicates by URL
"""

import feedparser
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
from feeds import RSS_FEEDS

logger = logging.getLogger(__name__)

# Only keep articles published within this window
MAX_AGE_HOURS = 48


def _parse_to_utc(entry) -> Optional[datetime]:
    """Convert feedparser's published_parsed (a time.struct_time, UTC) into a tz-aware datetime."""
    if hasattr(entry, "published_parsed") and entry.published_parsed:
        try:
            return datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        except Exception:
            return None
    return None


def parse_feed(feed_config: Dict) -> List[Dict]:
    """Fetch and parse a single RSS feed into standardized article dicts.
    Drops any article older than MAX_AGE_HOURS."""
    articles = []
    source = feed_config["source"]
    category = feed_config["category"]
    url = feed_config["url"]

    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
    skipped_old = 0
    skipped_undated = 0

    try:
        feed = feedparser.parse(url)
        if feed.bozo:
            logger.warning(f"Feed parse warning for {source}/{category}: {feed.bozo_exception}")

        for entry in feed.entries:
            title = entry.get("title", "").strip()
            description = entry.get("summary", entry.get("description", "")).strip()
            link = entry.get("link", "").strip()

            if not title or not link:
                continue

            published_dt = _parse_to_utc(entry)

            if published_dt is None:
                # No reliable date — skip rather than risk showing stale news
                skipped_undated += 1
                continue

            if published_dt < cutoff:
                skipped_old += 1
                continue

            articles.append({
                "title": title,
                "description": description,
                "url": link,
                "source": source,
                "feed_category": category,
                "published_date": published_dt.isoformat(),
            })

        logger.info(
            f"Fetched {len(articles)} articles from {source} / {category} "
            f"(skipped {skipped_old} older than {MAX_AGE_HOURS}h, {skipped_undated} undated)"
        )

    except Exception as e:
        logger.error(f"Failed to fetch feed {url}: {e}")

    return articles


def collect_articles() -> List[Dict]:
    """
    Collect articles from all feeds, filtered to the last MAX_AGE_HOURS hours.
    Deduplicates by URL before returning.
    """
    all_articles = []
    seen_urls = set()

    for feed_config in RSS_FEEDS:
        articles = parse_feed(feed_config)
        for article in articles:
            url = article["url"]
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_articles.append(article)
            else:
                logger.debug(f"Duplicate skipped: {url}")

    logger.info(f"Total unique articles within last {MAX_AGE_HOURS}h: {len(all_articles)}")
    return all_articles