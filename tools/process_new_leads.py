"""Fetch new Stallion Media qualification-form submissions and flag which
have missing required fields. Does NOT apply the qualify/manual-review/
nurture/decline judgment call -- that requires reading free-text answers
and weighing fit, which is the agent's job (see
workflows/media_consultation_intake.md), not this tool's. This tool only
does the mechanical part: fetch, dedup against what's already been
surfaced, flag missing fields.

Reads the qualification form's response Sheet via its public CSV export
link (same no-OAuth technique as get_recipients.py) -- works whether that
Sheet is a native Google Form response sheet or a Squarespace Form Block
connected to Google Sheets storage. Requires "Anyone with the link" ->
Viewer sharing on the Sheet.

Usage:
    python tools/process_new_leads.py --sheet-id SHEET_ID [--gid 0] [--reset]

Prints a JSON array of new (not previously surfaced) leads to stdout, each
with its raw fields plus a `missing_required_fields` list. Tracks what's
already been surfaced in .state/leads_seen.json (gitignored -- holds lead
PII, not committed) so re-running only reports genuinely new submissions.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import sys

import requests

EXPORT_URL_TEMPLATE = "https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
DEFAULT_STATE_FILE = os.path.join(".state", "leads_seen.json")

# Keyword-matched against header names (case-insensitive substring match),
# since the exact Squarespace/Google Form field labels are whatever the
# founder typed when building the form -- see workflows/media_consultation_intake.md
# for the recommended exact labels.
REQUIRED_FIELD_KEYWORDS = [
    "name",
    "company",
    "website",
    "email",
    "phone",
    "meeting type",
    "workflow problem",
    "currently happens",
]


def fetch_rows(sheet_id: str, gid: str) -> list:
    url = EXPORT_URL_TEMPLATE.format(sheet_id=sheet_id, gid=gid)
    resp = requests.get(url, timeout=30)
    if resp.status_code != 200 or "text/html" in resp.headers.get("Content-Type", ""):
        raise RuntimeError(
            f"Couldn't fetch the sheet as CSV (status {resp.status_code}). "
            "Check the sheet is shared as 'Anyone with the link' -> Viewer, "
            "and that the sheet ID/gid are correct."
        )
    return list(csv.reader(io.StringIO(resp.text)))


def load_state(state_file: str) -> set:
    if not os.path.exists(state_file):
        return set()
    with open(state_file) as f:
        return set(json.load(f))


def save_state(state_file: str, seen_ids: set):
    os.makedirs(os.path.dirname(state_file), exist_ok=True)
    with open(state_file, "w") as f:
        json.dump(sorted(seen_ids), f, indent=2)


def row_identifier(row_dict: dict) -> str:
    email = next((v for k, v in row_dict.items() if "email" in k.lower() and v.strip()), None)
    if email:
        return email.strip().lower()
    # Fall back to a hash of the whole row if no email column matched.
    return hashlib.sha256(json.dumps(row_dict, sort_keys=True).encode()).hexdigest()[:16]


def find_missing_fields(row_dict: dict) -> list:
    headers_lower = {k.lower(): v for k, v in row_dict.items()}
    missing = []
    for keyword in REQUIRED_FIELD_KEYWORDS:
        matched_value = None
        for header, value in headers_lower.items():
            if keyword in header:
                matched_value = value
                break
        if matched_value is None or not matched_value.strip():
            missing.append(keyword)
    return missing


def process(sheet_id: str, gid: str, state_file: str) -> list:
    rows = fetch_rows(sheet_id, gid)
    if not rows:
        return []

    header = rows[0]
    seen_ids = load_state(state_file)
    new_leads = []

    for raw_row in rows[1:]:
        row_dict = {header[i]: (raw_row[i] if i < len(raw_row) else "") for i in range(len(header))}
        if not any(v.strip() for v in row_dict.values()):
            continue

        identifier = row_identifier(row_dict)
        if identifier in seen_ids:
            continue

        new_leads.append(
            {
                "id": identifier,
                "fields": row_dict,
                "missing_required_fields": find_missing_fields(row_dict),
            }
        )
        seen_ids.add(identifier)

    save_state(state_file, seen_ids)
    return new_leads


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet-id", required=True, help="Google Sheet ID (Form response sheet)")
    parser.add_argument("--gid", default="0", help="Sheet/tab gid (default 0, the first tab)")
    parser.add_argument("--state-file", default=DEFAULT_STATE_FILE, help="Where to track already-surfaced leads")
    parser.add_argument("--reset", action="store_true", help="Clear tracked state before running (re-surfaces everything)")
    args = parser.parse_args()

    if args.reset and os.path.exists(args.state_file):
        os.remove(args.state_file)

    new_leads = process(args.sheet_id, args.gid, args.state_file)
    print(f"{len(new_leads)} new lead(s) since last run", file=sys.stderr)
    print(json.dumps(new_leads, indent=2))


if __name__ == "__main__":
    main()
