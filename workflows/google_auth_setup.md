# Workflow: Google OAuth Setup

## Objective
Authorize this repo's tools to read/write Google Sheets, Slides, and Drive files on the founder's behalf, so deliverables can be pushed to cloud services per the file-structure rule in `CLAUDE.md`.

## When to use
Run this once, before any tool that needs `tools/google_auth.py` (e.g. writing a lead tracker to Sheets, building a deck in Slides). Re-run only if `token.json` is deleted or revoked.

## Required inputs
- A Google Cloud project with the Sheets, Slides, and Drive APIs enabled.
- An OAuth 2.0 Client ID (Desktop app type), downloaded as `credentials.json`.

## Steps

1. **Create/select a Google Cloud project** at console.cloud.google.com.
2. **Enable APIs**: APIs & Services → Library → enable Google Sheets API, Google Slides API, Google Drive API.
3. **Configure the OAuth consent screen** (External or Internal, whichever applies): add the founder's Google account as a test user if the app is in Testing mode.
4. **Create credentials**: APIs & Services → Credentials → Create Credentials → OAuth client ID → Application type: **Desktop app**. Download the JSON.
5. **Place the file**: save the downloaded file as `credentials.json` in the repo root (it's gitignored — never commit it).
6. **Run the auth tool**:
   ```
   python tools/google_auth.py
   ```
   This opens a browser for the founder to sign in and approve access, then writes `token.json` (also gitignored). Subsequent tool runs reuse `token.json` and refresh silently.

## Tool used
`tools/google_auth.py` — exposes `get_credentials()` for any other tool to import.

## Edge cases / notes
- If scopes change (e.g. a new tool needs Gmail access), add the scope to `SCOPES` in `tools/google_auth.py` and delete `token.json` to force re-consent.
- If the OAuth consent screen is in Testing mode, tokens expire after 7 days — move to Production (or add the account as a permanent test user) once this stabilizes.
- `run_local_server(port=0)` requires a local browser session; it won't work over a headless/remote connection without port forwarding.
