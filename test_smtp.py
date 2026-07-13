"""
Standalone SMTP connectivity test for Outlook/Office365.
Run this BEFORE testing the full share feature:

    python test_smtp.py your-own-email@example.com

This sends a plain test email to confirm SMTP_USER/SMTP_PASSWORD work
before wiring it into the actual /share endpoint.
"""

import sys
import smtplib
from email.mime.text import MIMEText
from config import settings

if len(sys.argv) < 2:
    print("Usage: python test_smtp.py <recipient-email>")
    raise SystemExit(1)

recipient = sys.argv[1]

print(f"SMTP_HOST     = {settings.smtp_host}")
print(f"SMTP_PORT     = {settings.smtp_port}")
print(f"SMTP_USER     = {settings.smtp_user}")
print(f"SMTP_PASSWORD = {'*' * len(settings.smtp_password)} (len={len(settings.smtp_password)})")

print("\nConnecting...")
try:
    server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
    server.set_debuglevel(1)  # prints the full SMTP conversation — useful for diagnosing auth errors
    server.starttls()
    print("Logging in...")
    server.login(settings.smtp_user, settings.smtp_password)
    print("Login OK. Sending test email...")

    msg = MIMEText("This is a test email from the AI News Intelligence Agent SMTP setup.")
    msg["Subject"] = "SMTP test — AI Intelligence Daily"
    msg["From"] = settings.smtp_user
    msg["To"] = recipient

    server.sendmail(settings.smtp_user, [recipient], msg.as_string())
    server.quit()
    print(f"\nSuccess — test email sent to {recipient}. Check the inbox (and spam folder).")

except smtplib.SMTPAuthenticationError as e:
    print(f"\nAUTH FAILED: {e}")
    print("\nLikely causes:")
    print("- Wrong password (need App Password if MFA is enabled on this account)")
    print("- SMTP AUTH is disabled for this mailbox in Microsoft 365 admin center")
    print("- Security Defaults or Conditional Access is blocking basic auth tenant-wide")
except Exception as e:
    print(f"\nFAILED: {e}")
