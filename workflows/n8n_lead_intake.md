# Workflow: n8n Lead Intake (design, not yet deployed)

## Objective
Turn `tools/process_new_leads.py` from "runs when someone remembers to call it" into "runs every 15 minutes on its own," without giving up the guardrails already established in `workflows/media_consultation_intake.md` — especially that qualification judgment is never auto-decided and never silently auto-declines a real prospect.

## Status
**Design only.** No n8n instance exists yet. This doc is the blueprint to execute against once one is stood up — don't build ahead of it being requested.

## Source of truth
- `workflows/media_consultation_intake.md` — the lifecycle this workflow accelerates. Read it first; this doc only changes *when* triage runs, not the qualification logic or the human-in-the-loop rule.
- `brand/media-consultation-system.md` — the qualification logic itself, fed verbatim into the Anthropic node's system prompt (see Step 3).
- `tools/process_new_leads.py` — reused as-is via Execute Command, not reimplemented.

## Why this shape (wrap, don't rebuild)
Two options exist: (a) call the existing Python tool from n8n via an **Execute Command** node, or (b) reimplement the fetch/dedup/missing-field logic natively in n8n's HTTP Request + Code nodes. Chose (a) — it reuses everything already tested (the CSV-export no-OAuth read, `.state/leads_seen.json` dedup, `REQUIRED_FIELD_KEYWORDS` checks) with zero rewrite risk. Option (b) is a fine later upgrade if this ever needs to move to n8n Cloud (which can't shell out to a local Python script), not a first-version concern.

## Prerequisite (founder does this — outside agent reach)
Self-host n8n on a machine with this repo checked out and the venv set up (Docker: `docker run -it --rm -p 5678:5678 -v ~/.n8n:/home/node/.n8n n8nio/n8n`, or the equivalent). The Execute Command node needs filesystem access to `tools/process_new_leads.py` and the venv's Python, so n8n has to run somewhere that can see this checkout — not n8n Cloud for this version.

## The workflow

```
[Schedule Trigger: every 15 min]
        |
[Execute Command: venv/bin/python tools/process_new_leads.py --sheet-id <SHEET_ID>]
        |
[Code node: JSON.parse(stdout) -> split into items, one per lead]
        |
[IF: missing_required_fields.length > 0]
   |-- true  -> [Send Email/Slack: "incomplete lead, needs manual follow-up" + which fields]
   |-- false -> [Anthropic Chat node: draft verdict + reason, see Step 3]
                     |
              [Notify founder with the draft verdict + reason; wait for confirm]
                     |
              [Route by confirmed verdict: qualified / manual-review / nurture-decline]
```

### 1. Schedule Trigger
Every 15 minutes. Matches the polling cadence already suggested in `media_consultation_intake.md` ("every 30 min via `/loop`") — tightened slightly since n8n makes the cost of frequent polling near-zero.

### 2. Execute Command
```
cd "/Users/christiannunez/Stallion 1 " && venv/bin/python tools/process_new_leads.py --sheet-id <NEWSLETTER... use the Media consultation Sheet ID, not the newsletter one>
```
Stdout is the same JSON array `process_new_leads.py` already prints — a list of `{id, fields, missing_required_fields}`. State (`​.state/leads_seen.json`) persists on disk exactly as it does today, so re-runs still only report genuinely new submissions.

### 3. Code node — split into items
Parse stdout as JSON, emit one n8n item per lead so the rest of the workflow processes them independently.

### 4. IF — missing required fields
- **True** (incomplete): don't qualify. Send a notification (email or Slack, whichever channel you want tonight) naming which fields are missing, same as the manual process today.
- **False** (complete): proceed to qualification.

### 5. Anthropic Chat node — draft, not decide
System prompt: the qualification-logic section of `brand/media-consultation-system.md`, pasted in verbatim. User message: the lead's `fields` (company, website, team size, lead volume, the free-text workflow-problem and currently-happens answers, etc.). Ask it to return a verdict (`qualified` / `manual-review` / `nurture-decline`) **and** the specific reason, in the same reasoning style already required of the agent in `media_consultation_intake.md` Step 1.

**This node drafts. It does not act.** Its output goes to a notification for founder confirmation — never straight to an outbound email — because the existing rule ("never silently auto-send a decline," "don't invent qualification reasons, ask if ambiguous") applies just as much to an LLM node inside n8n as it does to the agent today. Promoting this to fully autonomous is a real future option, but only after watching its verdicts agree with yours for a while.

### 6. Notify + wait for confirm
Whatever channel is fastest for you tonight (email to yourself, Slack DM, etc.) showing the lead's fields + the drafted verdict/reason, with a simple way to confirm or override.

### 7. Route on confirmed verdict
- **Qualified** → n8n **Send Email** node (SMTP, reuse `GMAIL_ADDRESS`/`GMAIL_APP_PASSWORD` already in `.env` — no new credential to set up) sends the acknowledgment + the Media Acuity link.
- **Manual review** → notify founder directly with the reason, no scheduling link sent.
- **Nurture/decline** → log the reason; only send a decline email if explicitly confirmed.
- In every case: still a manual step to update the Sheet's pipeline-stage column by hand, same as today — see the note below on why write-back isn't in scope for v1.

## Deliberately out of scope for v1
- **Pipeline-stage write-back.** Doable with n8n's Google Sheets node, but that node needs real Google OAuth credentials (n8n's guided credential setup is friendlier than raw Google Cloud Console, but it's still the OAuth flow this repo has otherwise avoided). Everything above stays read-only against the Sheet via the same CSV-export technique already in use — no Google auth anywhere in v1. Add write-back later only if the manual column update becomes a real bottleneck.
- **Fully autonomous qualification.** Step 5 always stops for a human confirm in v1. Don't remove that gate without an explicit go-ahead.

## Required inputs (once you're ready to wire this up)
- A running n8n instance reachable from this machine, with the repo checked out at the same path Execute Command references.
- The Media consultation qualification-form response Sheet ID (same one `process_new_leads.py` already expects), shared "Anyone with the link" → Viewer.
- `GMAIL_ADDRESS` / `GMAIL_APP_PASSWORD` — already in `.env`, reused as-is.
- An Anthropic API key, for the Step 5 node — not currently in `.env`; add it there if this gets built, never inline in the n8n node.

## Edge cases / notes
- **Execute Command node needs the exact repo path** (`/Users/christiannunez/Stallion 1 ` — mind the trailing space) and the venv's Python, not system Python, or the `dotenv`/`requests` imports will fail the same way they did outside the venv earlier this session.
- **`.state/leads_seen.json` is still the source of dedup truth.** If n8n and a manual `process_new_leads.py` run ever race, whichever runs last still won't double-report — the state file is shared, not per-trigger.
- **If the founder ever wants this on n8n Cloud** (no local filesystem access), Step 2 needs to become native HTTP Request + Code node logic instead of Execute Command — see "Why this shape" above for the tradeoff.
