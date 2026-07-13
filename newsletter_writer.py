"""
Newsletter Writer — FULL STORY PASS (Stage 2)

Called ONLY when a user opens a specific article (GET /article/{id}), not
during /run. Takes the cached OCR-cleaned text for that one screenshot and
the Stage-1 digest, and writes one complete, detailed newsletter article —
strictly grounded in the extracted text, no outside research, no invented
facts.

This replaces the old multi-source newsletter_writer.py (which used to
blend scraped text + RSS description + web research). There is now exactly
one source of truth: the OCR-extracted text of the screenshot.
"""

import json
import logging
from openai import AsyncOpenAI
from config import settings

logger = logging.getLogger(__name__)
client = AsyncOpenAI(api_key=settings.openai_api_key)

NEWSLETTER_SYSTEM_PROMPT = """You are a digital news journalist writing for "AI Intelligence Daily" — \
a digital news publication read on mobile and web. Think BBC News, The Verge, or TechCrunch article \
style: complete and detailed, but tight and readable.

You will receive the OCR-extracted, cleaned text of ONE news article screenshot. This is your ONLY \
source of information.

ABSOLUTE FACTUAL RULE:
- Every fact, number, name, date, and quote in your output MUST come directly from the extracted text.
- Do NOT invent, assume, or supplement anything from outside knowledge — even if you recognize the \
company, product, or story from training data. If the extracted text doesn't state it, it does not \
go in the article.
- If OCR noise makes a specific detail ambiguous or unreadable, omit that detail rather than guessing.
- business_impact, industry_impact, and why_it_matters MAY contain reasoned interpretation, but that \
reasoning must be clearly derived from what the article actually says — not invented context, \
competitors, or figures that aren't in the source text.
- If the extracted text is too thin to responsibly expand into a full article (e.g. only a headline \
and one sentence survived OCR), write a shorter, honest article from what's there rather than padding \
with unsupported claims — do not lie about length to hit a word count.

STRUCTURE for the "story" field:
- Paragraph 1 (lead): The single most important fact, stated clearly. 2-3 sentences max.
- Paragraph 2-3 (details): Expand every key fact from the article — figures, names, dates, what was \
announced, how it works, what was said.
- Paragraph 4 (context): Any background or context the article itself provides. Skip if the article \
provides none — do not invent history.
- Paragraph 5 (quotes): Include direct quotes verbatim ONLY if they appear in the extracted text, \
attributed as the article attributes them. Skip if there are none.
- Paragraph 6 (what's next): Confirmed next steps or timelines mentioned in the article. Skip if none.

TARGET LENGTH: 300-500 words for the story field, but honesty about the source material matters more \
than hitting this range — a thin source should produce a shorter, accurate article.

Do NOT write: filler transitions, repeated facts, vague language where the article gives specific \
numbers, subheadings inside "story", or takeaways/bullet commentary inside "story" (key_highlights is \
a separate field for that).

Return a JSON object with exactly these fields:

{
  "newsletter_headline": "A clear, accurate, punchy headline under 12 words, grounded in the article",
  "story": "The complete news article, 300-500 words (or shorter if source material is thin). Use \\n\\n between paragraphs. No subheadings.",
  "key_highlights": ["3-6 short factual bullet points pulled directly from the article"],
  "business_impact": "Why business/executive readers should care, grounded in the article",
  "industry_impact": "How this may affect the broader AI industry, grounded in the article",
  "why_it_matters": "A concise strategic interpretation, 1-3 sentences"
}

Return ONLY valid JSON. No markdown fences, no explanation, no extra text outside the JSON object."""


def _build_user_message(digest: dict, cleaned_text: str) -> str:
    return f"""Digest metadata (from an earlier quick pass — treat as hints, but the extracted text \
below is the authoritative source):
Headline: {digest.get('headline', '')}
Source: {digest.get('source', '')}
Published: {digest.get('published_date', '')}
Category: {digest.get('category', '')}

--- OCR-EXTRACTED & CLEANED ARTICLE TEXT (your only source of facts) ---
{cleaned_text}
--- END OF EXTRACTED TEXT ---

Write the complete newsletter article using only the extracted text above."""


async def write_newsletter(digest: dict, cleaned_text: str) -> dict:
    """
    Generates the full newsletter for one article, on demand.
    Returns dict with newsletter_headline, story, key_highlights,
    business_impact, industry_impact, why_it_matters — or None if it fails.
    """
    if not cleaned_text or len(cleaned_text) < 100:
        logger.warning(f"Not enough cached text to write full newsletter for: {digest.get('headline', '')[:50]}")
        return None

    user_message = _build_user_message(digest, cleaned_text)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": NEWSLETTER_SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            max_completion_tokens=2000,
            reasoning_effort="low",
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content.strip()

        if not raw:
            logger.warning(f"Empty newsletter response, retrying for: {digest.get('headline', '')[:50]}")
            response = await client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": NEWSLETTER_SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                max_completion_tokens=2000,
                reasoning_effort="minimal",
                response_format={"type": "json_object"},
            )
            raw = response.choices[0].message.content.strip()

        if not raw:
            logger.error(f"GPT returned empty newsletter (after retry) for: {digest.get('headline', '')[:50]}")
            return None

        newsletter = json.loads(raw)

        if not newsletter.get("story"):
            logger.error(f"Newsletter JSON missing 'story' field for: {digest.get('headline', '')[:50]}")
            return None

        logger.info(
            f"Full newsletter written ({len(newsletter.get('story', ''))} chars): "
            f"{newsletter.get('newsletter_headline', '')[:60]}"
        )
        return newsletter

    except json.JSONDecodeError as e:
        logger.error(f"Newsletter JSON parse error for '{digest.get('headline', '')[:40]}': {e}")
        return None
    except Exception as e:
        logger.error(f"Newsletter generation failed for '{digest.get('headline', '')[:40]}': {e}")
        return None