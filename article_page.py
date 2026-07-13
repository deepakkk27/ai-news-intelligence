ARTICLE_PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{headline} — AI Intelligence Daily</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;0,800;1,700&family=Source+Serif+4:ital,wght@0,400;0,600;1,400&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {{
      --green: #1a7a4a;
      --green-light: #e8f5ee;
      --green-mid: #c5e8d4;
      --black: #0d0d0d;
      --ink: #1a1a1a;
      --muted: #6b7280;
      --border: #d1d5db;
      --bg: #fafaf8;
      --paper: #ffffff;
      --rule: #1a7a4a;
    }}

    * {{ box-sizing: border-box; margin: 0; padding: 0; }}

    body {{
      background: var(--bg);
      color: var(--ink);
      font-family: 'Source Serif 4', Georgia, serif;
      font-size: 17px;
      line-height: 1.75;
    }}

    .topbar {{
      background: var(--green);
      color: #fff;
      padding: 10px 32px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-family: 'Inter', sans-serif;
      font-size: 13px;
    }}

    .topbar-brand {{ font-weight: 700; font-size: 15px; letter-spacing: 0.5px; }}

    .topbar a {{
      color: rgba(255,255,255,0.85);
      text-decoration: none;
      display: flex;
      align-items: center;
      gap: 6px;
      font-weight: 500;
      transition: color 0.15s;
    }}

    .topbar a:hover {{ color: #fff; }}

    .masthead {{
      border-bottom: 3px solid var(--rule);
      padding: 28px 32px 20px;
      text-align: center;
    }}

    .masthead-title {{
      font-family: 'Playfair Display', Georgia, serif;
      font-size: 36px;
      font-weight: 800;
      letter-spacing: -0.5px;
      color: var(--black);
    }}

    .masthead-title span {{ color: var(--green); }}

    .masthead-tagline {{
      font-family: 'Inter', sans-serif;
      font-size: 12px;
      font-weight: 500;
      letter-spacing: 2px;
      text-transform: uppercase;
      color: var(--muted);
      margin-top: 4px;
    }}

    .masthead-rule {{ height: 1px; background: var(--border); margin: 16px 0 0; }}

    .article-wrap {{
      max-width: 740px;
      margin: 0 auto;
      padding: 40px 24px 80px;
    }}

    .article-category {{
      font-family: 'Inter', sans-serif;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 1.5px;
      text-transform: uppercase;
      color: var(--green);
      margin-bottom: 16px;
      display: flex;
      align-items: center;
      gap: 10px;
    }}

    .article-category::before {{
      content: '';
      display: block;
      width: 32px;
      height: 3px;
      background: var(--green);
      border-radius: 2px;
    }}

    .article-headline {{
      font-family: 'Playfair Display', Georgia, serif;
      font-size: 38px;
      font-weight: 800;
      line-height: 1.2;
      letter-spacing: -0.5px;
      color: var(--black);
      margin-bottom: 20px;
    }}

    .byline {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 10px;
      padding: 16px 0;
      border-top: 2px solid var(--black);
      border-bottom: 1px solid var(--border);
      margin-bottom: 36px;
      font-family: 'Inter', sans-serif;
      font-size: 13px;
    }}

    .byline-left {{ display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }}

    .byline-source {{
      color: var(--muted);
      display: flex;
      align-items: center;
      gap: 5px;
    }}

    .source-dot {{
      width: 5px; height: 5px;
      border-radius: 50%;
      background: var(--green);
      display: inline-block;
    }}

    .byline-date {{
      color: var(--ink);
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 5px;
    }}

    .priority-pill {{
      font-family: 'Inter', sans-serif;
      font-size: 11px;
      font-weight: 700;
      padding: 4px 12px;
      border-radius: 50px;
      background: var(--green-light);
      color: var(--green);
      letter-spacing: 0.3px;
    }}

    .priority-pill.alert {{ background: #fff0f0; color: #c0392b; }}

    /* ── THE STORY ── */
    .story {{
      font-family: 'Source Serif 4', Georgia, serif;
      font-size: 18px;
      line-height: 1.75;
      color: var(--ink);
    }}

    .story p {{
      margin-bottom: 16px;
    }}

    .story .subheading {{
      font-family: 'Playfair Display', Georgia, serif;
      font-size: 21px;
      font-weight: 700;
      color: var(--black);
      margin: 36px 0 14px;
      padding-bottom: 8px;
      border-bottom: 2px solid var(--green-mid);
    }}

    .keywords-section {{
      margin-top: 40px;
      padding-top: 20px;
      border-top: 1px solid var(--border);
    }}

    .keywords-label {{
      font-family: 'Inter', sans-serif;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 1px;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 10px;
    }}

    .keywords {{ display: flex; gap: 8px; flex-wrap: wrap; }}

    .keyword {{
      font-family: 'Inter', sans-serif;
      font-size: 12px;
      font-weight: 600;
      color: var(--green);
      background: var(--green-light);
      padding: 4px 12px;
      border-radius: 50px;
    }}

    footer {{
      border-top: 3px solid var(--green);
      padding: 24px 32px;
      text-align: center;
      font-family: 'Inter', sans-serif;
      font-size: 12px;
      color: var(--muted);
      background: var(--paper);
    }}

    footer strong {{ color: var(--green); }}

    @media (max-width: 600px) {{
      .article-headline {{ font-size: 28px; }}
      .masthead-title {{ font-size: 26px; }}
      .topbar {{ padding: 10px 16px; }}
      .article-wrap {{ padding: 24px 16px 60px; }}
      .byline {{ flex-direction: column; align-items: flex-start; gap: 8px; }}
      .story {{ font-size: 16px; }}
    }}
  </style>
</head>
<body>

<div class="topbar">
  <span class="topbar-brand">AI Intelligence Daily</span>
  <a href="/">&larr; Back to News Feed</a>
</div>

<div class="masthead">
  <div class="masthead-title">AI <span>Intelligence</span> Daily</div>
  <div class="masthead-tagline">Powered by GPT-5 Mini &middot; Screenshot-Sourced News</div>
  <div class="masthead-rule"></div>
</div>

<div class="article-wrap">

  <div class="article-category">{category}</div>

  <h1 class="article-headline">{headline}</h1>

  <div class="byline">
    <div class="byline-left">
      <span class="byline-source"><span class="source-dot"></span> {source}</span>
      <span class="priority-pill {alert_class}">{priority_label}</span>
    </div>
    <span class="byline-date">{published_date}</span>
  </div>

  <div class="story">
    {story_html}
  </div>

  <div class="keywords-section">
    <div class="keywords-label">Topics</div>
    <div class="keywords">
      {keywords_html}
    </div>
  </div>

</div>

<footer>
  <strong>AI Intelligence Daily</strong> &mdash; Generated by AI News Intelligence Agent &middot; Sourced from {source} &middot; For informational purposes only.
</footer>

</body>
</html>"""


def _render_story_html(story_text: str) -> str:
    """
    Converts the raw story text (with \\n\\n paragraph breaks and optional
    **Subheading** lines) into HTML paragraphs and subheadings.
    """
    if not story_text:
        return "<p>No content available.</p>"

    blocks = [b.strip() for b in story_text.split("\n\n") if b.strip()]
    html_parts = []

    for block in blocks:
        # Detect a subheading written as **Text** on its own line/block
        stripped = block.strip()
        if stripped.startswith("**") and stripped.endswith("**") and len(stripped) < 100:
            heading_text = stripped.strip("*").strip()
            html_parts.append(f'<div class="subheading">{heading_text}</div>')
        else:
            # Handle any remaining single newlines within a paragraph block
            block_with_breaks = block.replace("\n", "<br>")
            html_parts.append(f"<p>{block_with_breaks}</p>")

    return "\n".join(html_parts)


def render_article_page(intelligence: dict, newsletter: dict) -> str:
    """Render the full HTML page for a single-story newsletter article."""

    story_html = _render_story_html((newsletter or {}).get("story", ""))

    keywords_html = "".join(
        f'<span class="keyword">{k}</span>'
        for k in intelligence.get("keywords", [])
    )

    p = intelligence.get("priority", 3)
    priority_labels = {1: "Priority 1 — High Impact", 2: "Priority 2 — Career", 3: "Priority 3 — Ecosystem"}
    priority_label = priority_labels.get(p, f"Priority {p}")
    alert_class = "alert" if intelligence.get("generate_alert") else ""

    event_dt = (newsletter or {}).get("event_datetime")
    raw_date = event_dt if event_dt else intelligence.get("published_date", "")
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(raw_date)
        formatted_date = dt.strftime("%d %B %Y, %I:%M %p IST")
    except Exception:
        formatted_date = raw_date or "Date unavailable"

    return ARTICLE_PAGE_TEMPLATE.format(
        headline=(newsletter or {}).get("newsletter_headline", intelligence.get("headline", "")),
        category=intelligence.get("category", "AI News"),
        source=intelligence.get("source", ""),
        published_date=formatted_date,
        priority_label=priority_label,
        alert_class=alert_class,
        story_html=story_html,
        keywords_html=keywords_html,
    )