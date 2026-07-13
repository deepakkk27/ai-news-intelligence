"""
Email Sender
Sends a share email for one article: headline, short summary (no business
impact, no other insights — just enough to make the reader want to click
through), and a link to the full generated newsletter page.

Uses plain SMTP (smtplib) — works with Gmail (with an App Password),
Outlook/Office365, or any standard SMTP provider. Configure via .env:
SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD.
"""

import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import List
from config import settings

logger = logging.getLogger(__name__)


def _build_email_html(headline: str, summary: str, article_link: str, source: str = "") -> str:
    return f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; color: #1a1a1a;">
      <div style="background: #1a7a4a; color: #fff; padding: 14px 20px; font-weight: bold; font-size: 16px;">
        AI Intelligence Daily
      </div>
      <div style="padding: 24px 20px; border: 1px solid #e5e7eb; border-top: none;">
        {f'<div style="font-size:12px;color:#6b7280;margin-bottom:8px;text-transform:uppercase;letter-spacing:0.5px;">{source}</div>' if source else ''}
        <h2 style="margin: 0 0 12px; font-size: 22px; line-height: 1.3; color: #0d0d0d;">
          {headline}
        </h2>
        <p style="font-size: 15px; line-height: 1.6; color: #374151; margin: 0 0 24px;">
          {summary}
        </p>
        <a href="{article_link}"
           style="display: inline-block; background: #1a7a4a; color: #fff; text-decoration: none;
                  padding: 10px 22px; border-radius: 50px; font-size: 14px; font-weight: 600;">
          Read full article &rarr;
        </a>
      </div>
      <div style="padding: 14px 20px; font-size: 12px; color: #9ca3af; text-align: center;">
        Sent via AI News Intelligence Agent
      </div>
    </div>
    """


def send_article_email(to_emails: List[str], headline: str, summary: str, article_link: str, source: str = "") -> dict:
    """
    Sends the share email to one or more recipients.
    Returns {"sent": [...], "failed": [{"email": ..., "error": ...}]}.
    """
    if not settings.smtp_user or not settings.smtp_password:
        raise RuntimeError(
            "SMTP is not configured — set SMTP_USER and SMTP_PASSWORD in .env before sharing by email."
        )

    sent, failed = [], []

    html_body = _build_email_html(headline, summary, article_link, source)

    try:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
    except Exception as e:
        logger.error(f"SMTP connection/login failed: {e}")
        raise RuntimeError(f"Could not connect to email server: {e}")

    for email in to_emails:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = headline
            msg["From"] = f"{settings.smtp_from_name} <{settings.smtp_user}>"
            msg["To"] = email
            msg.attach(MIMEText(html_body, "html"))

            server.sendmail(settings.smtp_user, [email], msg.as_string())
            sent.append(email)
            logger.info(f"Shared article by email to {email}: {headline[:50]}")
        except Exception as e:
            logger.error(f"Failed to send article email to {email}: {e}")
            failed.append({"email": email, "error": str(e)})

    try:
        server.quit()
    except Exception:
        pass

    return {"sent": sent, "failed": failed}
