"""Read the active newsletter recipient list from a Google Sheet's CSV export.

Uses the sheet's public CSV export link instead of the Sheets API/OAuth --
no Google Cloud Console consent screen needed. Requires the sheet's sharing
setting to be "Anyone with the link" -> Viewer (Share button, top right of
the sheet).

Expected sheet layout: a header row, then a required "email" column and an
optional "status" column. Rows where status is set to anything other than
blank/"active" (case-insensitive) are skipped, so a recipient can be paused
without deleting the row.

Usage:
    python tools/get_recipients.py --sheet-id SHEET_ID [--gid 0]

Prints a JSON list of active email addresses to stdout.
"""

import argparse
import csv
import io
import json
import sys

import requests

EXPORT_URL_TEMPLATE = "https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"


def get_recipients(sheet_id: str, gid: str = "0") -> list:
    url = EXPORT_URL_TEMPLATE.format(sheet_id=sheet_id, gid=gid)
    resp = requests.get(url, timeout=30)
    if resp.status_code != 200 or "text/html" in resp.headers.get("Content-Type", ""):
        raise RuntimeError(
            f"Couldn't fetch the sheet as CSV (status {resp.status_code}). "
            "Check the sheet is shared as 'Anyone with the link' -> Viewer, "
            "and that the sheet ID/gid are correct."
        )

    rows = list(csv.reader(io.StringIO(resp.text)))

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
    parser.add_argument("--gid", default="0", help="Sheet/tab gid (default 0, the first tab)")
    args = parser.parse_args()

    recipients = get_recipients(args.sheet_id, args.gid)
    print(f"Found {len(recipients)} active recipient(s)", file=sys.stderr)
    print(json.dumps(recipients))


if __name__ == "__main__":
    main()
