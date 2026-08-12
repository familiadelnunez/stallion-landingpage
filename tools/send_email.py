"""Send an HTML email via Gmail SMTP with an App Password. Generic sender, not
newsletter-specific.

Uses SMTP + an App Password instead of the Gmail API/OAuth -- no Google Cloud
Console consent screen needed. Requires 2-Step Verification enabled on the
sending Google account, then an App Password generated at
https://myaccount.google.com/apppasswords. Put the values in .env as
GMAIL_ADDRESS and GMAIL_APP_PASSWORD.

Usage:
    python tools/send_email.py --to "a@x.com,b@x.com" --subject "..." --html PATH/email.html [--dry-run]

--dry-run writes the full MIME message to a .eml file instead of sending --
use this on every new run before ever sending for real.
"""

import argparse
import os
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
MAX_RETRIES = 3


def build_message(from_addr: str, to_addrs: list, subject: str, html: str) -> MIMEMultipart:
    text = BeautifulSoup(html, "html.parser").get_text("\n")
    text = "\n".join(line.strip() for line in text.split("\n") if line.strip())

    message = MIMEMultipart("alternative")
    message["From"] = from_addr
    message["To"] = ", ".join(to_addrs)
    message["Subject"] = subject
    message.attach(MIMEText(text, "plain"))
    message.attach(MIMEText(html, "html"))
    return message


def _credentials() -> tuple:
    address = os.getenv("GMAIL_ADDRESS")
    app_password = os.getenv("GMAIL_APP_PASSWORD")
    if not address or not app_password:
        raise FileNotFoundError(
            "GMAIL_ADDRESS and/or GMAIL_APP_PASSWORD not set in .env. See "
            "workflows/newsletter_automation.md for how to generate an App Password."
        )
    return address, app_password


def send(to_addrs: list, subject: str, html: str):
    address, app_password = _credentials()
    message = build_message(address, to_addrs, subject, html)

    last_exc = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30) as server:
                server.login(address, app_password)
                server.sendmail(address, to_addrs, message.as_string())
            return
        except smtplib.SMTPAuthenticationError:
            print(
                "Gmail rejected the login -- check GMAIL_ADDRESS/GMAIL_APP_PASSWORD in .env "
                "and that 2-Step Verification is on for that account. Not retrying."
            )
            raise
        except (smtplib.SMTPException, OSError) as exc:
            last_exc = exc
            if attempt < MAX_RETRIES:
                wait = 2 ** attempt
                print(f"SMTP error ({exc}), retrying in {wait}s (attempt {attempt}/{MAX_RETRIES})...")
                time.sleep(wait)
                continue
            raise
    raise last_exc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--to", required=True, help="Comma-separated recipient list")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--html", required=True, help="Path to the rendered HTML email")
    parser.add_argument("--dry-run", action="store_true", help="Write .eml instead of sending")
    args = parser.parse_args()

    to_addrs = [a.strip() for a in args.to.split(",") if a.strip()]
    with open(args.html) as f:
        html = f.read()

    if args.dry_run:
        from_addr = os.getenv("GMAIL_ADDRESS", "unset@example.com")
        message = build_message(from_addr, to_addrs, args.subject, html)
        out_path = os.path.join(os.path.dirname(args.html) or ".", "dry-run-email.eml")
        with open(out_path, "w") as f:
            f.write(message.as_string())
        print(f"DRY RUN -- not sent. Wrote MIME message to {out_path}")
        return

    print(f"Sending to {len(to_addrs)} recipient(s): {', '.join(to_addrs)}")
    send(to_addrs, args.subject, html)
    print("Sent.")


if __name__ == "__main__":
    main()
