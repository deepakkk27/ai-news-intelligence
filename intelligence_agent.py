"""
GPT Intelligence Layer — DIGEST PASS (v4)

This is the FIRST of two GPT stages in the screenshot/OCR pipeline:

  Stage 1 (this file):  cheap, fast digest for every screenshot — just
                         enough to show a prioritized headline feed
                         (headline, short summary, business impact,
                         priority, category, keywords, alert flag).
  Stage 2 (newsletter_writer.py): full, detailed newsletter — only
                         generated on-demand when the user opens a
                         specific story, using the cached OCR text.

Splitting it this way means /run stays fast and cheap even with many
screenshots, and full-newsletter cost is only paid for stories the user
actually reads — mirroring how the dashboard works (feed first, then
"Read full article").

Input is the OCR-extracted, cleaned article text (headline + source +
date + body), not an RSS description.
"""

import json
import asyncio
import logging
from typing import List, Dict
from openai import AsyncOpenAI
from config import settings

logger = logging.getLogger(__name__)

client = AsyncOpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """You are an AI News Intelligence Analyst for "AI Intelligence Daily". You will be \
given the CLEANED, OCR-EXTRACTED text of a single news article screenshot (captured from Economic \
Times or Times of India). The text may contain minor OCR noise (typos, broken line breaks) — read \
through that, but do not invent content that is not present.

STRICT FACTUAL RULE: Every factual claim in your output MUST come directly from the extracted \
article text. Do NOT invent, assume, or supplement facts from outside knowledge. The business_impact \
field may contain reasoned interpretation, but it must be grounded in what the article actually says.

Step 1 — Relevance check:
Determine if the article relates to Artificial Intelligence, Generative AI, Machine Learning, LLMs, \
AI Agents, AI Startups, Enterprise AI, AI Research, AI Infrastructure, AI Productivity Tools, AI \
Learning, AI Careers, or AI Leadership. This agent covers ONLY AI-related news — anything else must \
be excluded.

If NOT AI-related, return exactly:
{"is_ai_related": false}

Step 2 — If AI-related, return this JSON object exactly (this is a DIGEST, not the full story —
keep summary and business_impact SHORT, 1-3 sentences each; the full detailed newsletter is written
separately later, only if the reader opens this story):

{
  "is_ai_related": true,
  "headline": "The article's actual headline as it appears in the extracted text (clean up OCR mangling, but do not change its meaning)",
  "source": "Economic Times or Times of India, as identified in the extracted text",
  "published_date": "The date as found in the extracted text, in ISO 8601 if possible, otherwise the raw string found. Null if not present.",
  "priority": 1,
  "category": "One of [AI Tool, AI Agent, AI Application, AI Use Case, AI Jobs, AI Learning, AI Leadership, LLM, AI Research, AI Framework, AI Infrastructure, Startup Funding, Enterprise AI, Other]",
  "summary": "1-3 sentence factual summary of the article for a headline feed card, using only facts from the text",
  "business_impact": "1-2 sentence take on why a business reader should care, grounded in the article",
  "keywords": ["5-8 relevant keywords"],
  "generate_alert": true
}

Priority Rules:
- Priority 1: AI Tools, AI Agents, Enterprise AI, AI Applications, AI Use Cases, Major AI Product Launches
- Priority 2: AI Jobs, AI Learning, AI Certifications, AI Workforce Trends, AI Leadership
- Priority 3: Research Papers, Infrastructure Updates, Funding News, Framework Releases, SDK Updates

Breaking News Override: A major industry-changing event (major OpenAI/Anthropic/Google launch, \
significant AI regulation, breakthrough research) is Priority 1 regardless of category.

Alert Generation: generate_alert = true only for Priority 1 news, major launches, or high business \
impact events grounded in the article.

Output Requirements:
- Return ONLY valid JSON, no markdown, no commentary.
- If the extracted text is too short or garbled to confidently extract a real article (e.g. under \
~150 usable characters, or clearly just navigation/ad noise), return exactly:
{"is_ai_related": false, "_error": "insufficient_extracted_text"}"""


def build_user_message(cleaned_text: str, filename: str = "") -> str:
    return f"""Screenshot file: {filename}

--- OCR-EXTRACTED & CLEANED ARTICLE TEXT ---
{cleaned_text}
--- END OF EXTRACTED TEXT ---

Analyze this article and return the digest JSON object as specified."""


async def analyze_article(cleaned_text: str, semaphore: asyncio.Semaphore, filename: str = "") -> Dict:
    """Send one OCR-cleaned article to GPT and return the lightweight digest JSON."""
    async with semaphore:
        try:
            response = await client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": build_user_message(cleaned_text, filename)},
                ],
                max_completion_tokens=1200,
                reasoning_effort="low",
                response_format={"type": "json_object"},
            )

            raw = response.choices[0].message.content.strip()

            if not raw:
                # Reasoning-effort models can spend the entire token budget on
                # internal reasoning and leave nothing for the actual JSON
                # output, especially on longer articles. Retry once with a
                # bigger budget and minimal reasoning effort before giving up.
                logger.warning(f"Empty digest response, retrying for: {filename}")
                response = await client.chat.completions.create(
                    model=settings.openai_model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": build_user_message(cleaned_text, filename)},
                    ],
                    max_completion_tokens=1600,
                    reasoning_effort="minimal",
                    response_format={"type": "json_object"},
                )
                raw = response.choices[0].message.content.strip()

            if not raw:
                logger.error(f"GPT returned empty digest (after retry) for: {filename}")
                return {"is_ai_related": False, "_error": "empty_response_after_retry", "_source_filename": filename}

            result = json.loads(raw)
            result["_source_filename"] = filename
            return result

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error for screenshot '{filename}': {e}")
            return {"is_ai_related": False, "_error": "json_parse_failed", "_source_filename": filename}
        except Exception as e:
            logger.error(f"GPT error for screenshot '{filename}': {e}")
            return {"is_ai_related": False, "_error": str(e), "_source_filename": filename}


async def process_articles(articles: List[Dict], max_concurrent: int = 5) -> List[Dict]:
    """
    Process a list of {cleaned_text, filename} dicts concurrently.
    Returns all digest results (both AI-related and not).
    """
    semaphore = asyncio.Semaphore(max_concurrent)
    tasks = [
        analyze_article(a["cleaned_text"], semaphore, filename=a.get("filename", ""))
        for a in articles
    ]
    results = await asyncio.gather(*tasks)
    return list(results)