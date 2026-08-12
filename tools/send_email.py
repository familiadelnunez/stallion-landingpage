"""Send an HTML email via Gmail. Generic sender, not newsletter-specific.

Usage:
    python tools/send_email.py --to "a@x.com,b@x.com" --subject "..." --html PATH/email.html [--dry-run]

--dry-run writes the full MIME message to a .eml file instead of sending --
use this on every new run before ever sending for real.
"""

import argparse
import base64
import os
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from bs4 import BeautifulSoup
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from google_auth import get_credentials

MAX_RETRIES = 3


def build_message(to_addrs: list, subject: str, html: str) -> MIMEMultipart:
    text = BeautifulSoup(html, "html.parser").get_text("\n")
    text = "\n".join(line.strip() for line in text.split("\n") if line.strip())

    message = MIMEMultipart("alternative")
    message["To"] = ", ".join(to_addrs)
    message["Subject"] = subject
    message.attach(MIMEText(text, "plain"))
    message.attach(MIMEText(html, "html"))
    return message


def send(to_addrs: list, subject: str, html: str):
    message = build_message(to_addrs, subject, html)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")

    creds = get_credentials()
    service = build("gmail", "v1", credentials=creds)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            service.users().messages().send(userId="me", body={"raw": raw}).execute()
            return
        except HttpError as exc:
            status = exc.resp.status if exc.resp else None
            if status in (429, 403):
                print(
                    "Gmail quota/permission error -- not retrying automatically. "
                    f"Status {status}: {exc}"
                )
                raise
            if status and status >= 500 and attempt < MAX_RETRIES:
                wait = 2 ** attempt
                print(f"Gmail {status}, retrying in {wait}s (attempt {attempt}/{MAX_RETRIES})...")
                time.sleep(wait)
                continue
            raise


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
        message = build_message(to_addrs, args.subject, html)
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
