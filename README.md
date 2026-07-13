# AI News Intelligence Agent — Phase 1

Monitors AI-related news from **Economic Times** and **Times of India** RSS feeds, analyzes each article using GPT-4o, and returns structured AI news intelligence.

---

## Features

- Fetches articles from 6 RSS feeds (ET + TOI)
- Deduplicates by URL before sending to OpenAI
- GPT-powered intelligence: relevance, category, priority, summary, keywords, business impact, alert flag
- FastAPI with two endpoints: full pipeline and raw feed preview
- Concurrent GPT calls with configurable rate limiting

---

## Project Structure

```
ai-news-agent/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app & routes
│   ├── config.py            # Settings via .env
│   ├── feeds.py             # RSS feed URLs
│   ├── rss_collector.py     # Fetch + deduplicate articles
│   └── intelligence_agent.py# GPT analysis layer
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-...
```

### 3. Run the server

```bash
uvicorn app.main:app --reload
```

Server starts at: `http://localhost:8000`

---

## API Endpoints

### `GET /`
Health check.

```json
{"status": "running", "version": "1.0.0"}
```

---

### `GET /run`
Full pipeline — fetch RSS → deduplicate → GPT analyze → return AI intelligence.

**Response:**
```json
{
  "total_fetched": 42,
  "total_analyzed": 42,
  "ai_related_count": 18,
  "results": [
    {
      "is_ai_related": true,
      "headline": "OpenAI Launches GPT-5 with Real-Time Reasoning",
      "summary": "OpenAI has released GPT-5, a model with significantly enhanced reasoning and multi-modal capabilities. Early enterprise adopters report 40% productivity gains in complex knowledge work. The launch marks a significant shift in enterprise AI adoption.",
      "category": "LLM",
      "priority": 1,
      "keywords": ["OpenAI", "GPT-5", "LLM", "enterprise AI", "reasoning"],
      "business_impact": "Organizations using GPT-5 for knowledge work will see measurable productivity gains. Competitors must evaluate their AI strategies immediately.",
      "generate_alert": true,
      "source": "Economic Times",
      "source_category": "Technology",
      "url": "https://...",
      "published_date": "2025-06-09T10:00:00"
    }
  ]
}
```

---

### `GET /feeds`
Preview raw RSS articles without LLM analysis. Useful for debugging feeds.

```json
{
  "count": 42,
  "articles": [
    {
      "title": "...",
      "description": "...",
      "url": "...",
      "source": "Economic Times",
      "feed_category": "Technology",
      "published_date": "2025-06-09T10:00:00"
    }
  ]
}
```

---

## Priority Reference

| Priority | Topics |
|----------|--------|
| 1 (High) | AI tools, applications, use cases, enterprise adoption, agents, major announcements |
| 2 (Medium) | AI jobs, learning, certifications, leadership, workforce trends |
| 3 (Low) | LLM releases, research papers, frameworks, infrastructure, funding |

**Breaking News Override:** Major launches (OpenAI, Anthropic, Google) or significant regulation → automatically Priority 1.

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | *(required)* | Your OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o` | Model to use for analysis |

---

## Adding More Feeds

Edit `app/feeds.py` and add entries to the `RSS_FEEDS` list:

```python
{
    "source": "Your Source Name",
    "category": "Category",
    "url": "https://example.com/rss.xml",
}
```

---

## Phase 2 Roadmap

- PostgreSQL for article storage and history
- React dashboard for browsing intelligence
- Email / Slack alerts for Priority 1 news
- Scheduled background polling (every 30 minutes)
- Website integration embed
