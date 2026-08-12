"""Read the active newsletter recipient list from a Google Sheet.

Expected sheet layout: a header row, then a required "email" column and an
optional "status" column. Rows where status is set to anything other than
blank/"active" (case-insensitive) are skipped, so a recipient can be paused
without deleting the row.

Usage:
    python tools/get_recipients.py --sheet-id <SHEET_ID> [--range 'Sheet1!A:B']

Prints a JSON list of active email addresses to stdout.
"""

import argparse
import json
import sys

from googleapiclient.discovery import build

from google_auth import get_credentials


def get_recipients(sheet_id: str, range_name: str) -> list:
    creds = get_credentials()
    service = build("sheets", "v4", credentials=creds)
    result = service.spreadsheets().values().get(spreadsheetId=sheet_id, range=range_name).execute()
    rows = result.get("values", [])

    if not rows:
        return []

    header = [h.strip().lower() for h in rows[0]]
    if "email" not in header:
        raise ValueError(f"No 'email' column found in header row: {rows[0]}")
    email_idx = header.index("email")
    status_idx = header.index("status") if "status" in header else None

    recipients = []
    for row in rows[1:]:
        if len(row) <= email_idx or not row[email_idx].strip():
            continue
        status = row[status_idx].strip().lower() if status_idx is not None and len(row) > status_idx else ""
        if status and status != "active":
            continue
        recipients.append(row[email_idx].strip())

    return recipients


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet-id", required=True, help="Google Sheet ID")
    parser.add_argument("--range", default="Sheet1!A:B", help="A1 notation range covering email/status columns")
    args = parser.parse_args()

    recipients = get_recipients(args.sheet_id, args.range)
    print(f"Found {len(recipients)} active recipient(s)", file=sys.stderr)
    print(json.dumps(recipients))


if __name__ == "__main__":
    main()
