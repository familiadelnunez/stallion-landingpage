# Workflow: Google OAuth Setup

**Status: not currently required by anything in this repo.** The newsletter automation originally used this for Sheets (recipients) and Gmail (sending), but both were switched to simpler no-OAuth paths — a public CSV export link for the Sheet, and Gmail SMTP with an App Password for sending (see `workflows/newsletter_automation.md`) — because the Google Cloud Console OAuth consent screen setup is disproportionately painful for a single-user tool. Only come back to this workflow if a future tool genuinely needs to *write* to Sheets/Slides/Drive (read-only or send-only needs usually don't).

## Objective
Authorize this repo's tools to read/write Google Sheets, Slides, and Drive files, and to send Gmail, on the founder's behalf, so deliverables can be pushed to cloud services per the file-structure rule in `CLAUDE.md`.

## When to use
Run this once, before any tool that needs `tools/google_auth.py` (e.g. writing a lead tracker to Sheets, building a deck in Slides, sending the newsletter). Re-run only if `token.json` is deleted, revoked, or a new scope is added to `SCOPES`.

## Required inputs
- A Google Cloud project with the Sheets, Slides, Drive, and **Gmail** APIs enabled.
- An OAuth 2.0 Client ID (Desktop app type), downloaded as `credentials.json`.

## Steps

1. **Create/select a Google Cloud project** at console.cloud.google.com.
2. **Enable APIs**: APIs & Services → Library → enable Google Sheets API, Google Slides API, Google Drive API, and **Gmail API**. Each one needs to be enabled individually — search the Library for each name and click Enable.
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
- If scopes change (e.g. a new tool needs another API), add the scope to `SCOPES` in `tools/google_auth.py` and delete `token.json` to force re-consent. `gmail.send` is already in `SCOPES` as of the newsletter automation feature.
- If the OAuth consent screen is in Testing mode, tokens expire after 7 days — move to Production (or add the account as a permanent test user) once this stabilizes.
- `run_local_server(port=0)` requires a local browser session; it won't work over a headless/remote connection without port forwarding.
