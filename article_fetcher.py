"""
Article Fetcher
Visits each article URL and extracts the full body text.
Handles Economic Times and Times of India HTML structures.
"""

import requests
import logging
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# CSS selectors to find article body for each publication
SELECTORS = {
    "Economic Times": [
        "div.artText",
        "div[class*='artText']",
        "div.article_content",
        "div[class*='article-body']",
        "div[class*='articleBody']",
        "section[class*='article']",
    ],
    "Times of India": [
        "div[class*='_s30J']",
        "div.Normal",
        "div[class*='article-body']",
        "div[class*='articleContent']",
        "div[itemprop='articleBody']",
        "div[class*='main-content']",
    ],
    "default": [
        "div[itemprop='articleBody']",
        "article",
        "div[class*='article-body']",
        "div[class*='content-body']",
        "div[class*='story-body']",
        "main",
    ]
}


def fetch_full_article(url: str, source: str = "") -> str:
    """
    Fetches the full article text from a given URL.
    Returns extracted text, or empty string if it fails.
    """
    try:
        resp = requests.get(url, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove noise elements
        for tag in soup(["script", "style", "nav", "header", "footer",
                          "aside", "figure", "figcaption", "iframe",
                          "button", "form", "noscript", "ads", "advertisement"]):
            tag.decompose()

        # Try source-specific selectors first, then defaults
        selectors = SELECTORS.get(source, []) + SELECTORS["default"]
        for selector in selectors:
            container = soup.select_one(selector)
            if container:
                paragraphs = container.find_all("p")
                if paragraphs:
                    text = " ".join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 40)
                    if len(text) > 300:
                        logger.info(f"Fetched full article ({len(text)} chars) from {url}")
                        return text

        # Fallback: grab all <p> tags from the page
        all_p = soup.find_all("p")
        text = " ".join(p.get_text(strip=True) for p in all_p if len(p.get_text(strip=True)) > 40)
        if len(text) > 300:
            logger.info(f"Fetched article via fallback ({len(text)} chars) from {url}")
            return text

        logger.warning(f"Could not extract article body from {url}")
        return ""

    except Exception as e:
        logger.error(f"Failed to fetch article {url}: {e}")
        return ""