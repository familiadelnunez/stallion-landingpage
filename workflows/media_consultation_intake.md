# Workflow: Media Consultation Intake

## Objective
Take a Stallion Media landing-page visitor from qualification-form submission through a booked, prepared workflow-discovery consultation — and after the meeting, turn founder notes into the required consultation summary. Built to run without a live backend: agent-run on demand or on a schedule, not real-time automation.

## Source of truth
- `brand/media-consultation-system.md` — the full funnel spec: landing-page structure, qualification form fields, qualification logic, the 9-step automation sequence, 14 pipeline stages, funnel measurements. Read this before making any qualification judgment call.
- `brand/media-workflow-discovery-meeting.md` — the 60-minute discovery meeting agenda, cross-reference matrix, root-cause questions, and the required post-meeting summary format.
- `workflows/brand_standards.md` — logo rule, applies to the landing page too.

## Architecture decision (why this looks the way it does)
No live backend exists in this repo (no server, no webhooks), so this workflow does **not** attempt real-time automation. The founder chose: Google/Squarespace Form → connected Sheet as the lead record ("simplest possible... manual follow-up"), agent-run processing instead of an instant-response engine, and a new Acuity calendar specifically for Media. Pipeline-stage tracking (the 14 stages) is a manual column in the Sheet — nothing here writes back to it automatically, since the CSV-export read technique (chosen specifically to avoid Google OAuth/Cloud Console) is read-only.

## Required inputs
- The qualification Form's response Sheet ID, shared as **"Anyone with the link" → Viewer** (same requirement as the newsletter recipient Sheet).
- A Media-specific Acuity (or Calendly) scheduling link, not shared with Craftsmanship's homeowner calendar.
- `GMAIL_ADDRESS` / `GMAIL_APP_PASSWORD` already in `.env` (reused from the newsletter setup) for acknowledgment/scheduling emails.

## Tools used
- `tools/process_new_leads.py` — fetches new form submissions (dedup'd against what's already been surfaced, tracked in `.state/leads_seen.json`), flags mechanically missing required fields. **Does not** apply the qualify/manual-review/nurture/decline judgment — that reads free-text answers and requires actual reasoning, so it's an agent step, not a tool, exactly like newsletter copywriting has no tool.
- `tools/send_email.py` — acknowledgment and scheduling-link emails (reused as-is, generic by design).
- No tool for: qualification judgment, pre-meeting research briefs, or post-meeting summaries — all three are agent-authored, per CLAUDE.md's line between deterministic execution and reasoning.

## Steps

### 1. Triage new submissions (run on demand, or on a schedule — e.g. every 30 min via `/loop`)
Run `python tools/process_new_leads.py --sheet-id <SHEET_ID>`. For each lead in the output:

- **If `missing_required_fields` is non-empty**: don't qualify yet. Flag it to the founder — incomplete data means the qualification logic can't be applied honestly.
- **If complete**: read `brand/media-consultation-system.md`'s "Qualification logic" section and apply it to the free-text fields (`Main workflow problem`, `Description of what currently happens`, company/website, team size, lead volume, etc.). Decide: **qualified**, **manual review**, or **nurture/decline** — and write down the specific reason in your response to the founder (the doc requires this; don't skip it). Never silently auto-send a decline — a misjudged real prospect is a lost deal, so surface your reasoning for the founder to see, especially for manual-review/decline calls.

### 2. Act on the triage result
- **Qualified** → draft and send (via `send_email.py`) an acknowledgment + the Media Acuity link, in the brand's voice (`workflows/newsletter_automation.md`'s brand reference table applies here too — Media's voice is "precise, intelligent, responsive, measurable").
- **Manual review** → notify the founder directly with the reason (several locations, custom integration ask, decision-maker won't attend, etc.) — don't send a scheduling link.
- **Nurture/decline** → log the reason for the founder; send a polite decline only if asked to.
- In every case: tell the founder to update the Sheet's pipeline-stage column by hand (stage 2 "Under review" → 3 "Qualified - scheduling sent", etc.) — this workflow doesn't write back to the Sheet.

### 3. Pre-meeting preparation (on request, once a consultation is scheduled)
Per `brand/media-workflow-discovery-meeting.md`'s "What Stallion should bring" section: build a company research brief (WebFetch their site, note their public inquiry path/customer journey), a preliminary system inventory from what's visible publicly plus form answers, and flag open questions/assumptions. Save as `.tmp/leads/<company-slug>/consultation-brief.md`. This is prep material, not something sent to the prospect.

### 4. The consultation itself
Purely human — Zoom or in-person, following the 60-minute agenda in `brand/media-workflow-discovery-meeting.md`. Nothing to automate here; the brief from step 3 is the founder's reference during the call.

### 5. Post-meeting summary (on request, within one business day per the doc's own deadline)
From the founder's raw notes, draft the required consultation summary in the exact format `brand/media-workflow-discovery-meeting.md` specifies: business objective, present-state workflow, confirmed bottleneck, evidence reviewed, missing evidence/assumptions, baseline metrics, recommended first workflow, systems/people affected, risks/consent/compliance questions, recommended engagement path, next action/owner/date. This is a summary, **not** a proposal — don't let it drift into scope/pricing language.

## One-time setup (founder does this manually — no API access exists for any of it)

**1. Landing page.** New Squarespace page (e.g. `/media`) → add a **Code Block** → paste the full contents of `site/stallion-media/squarespace-code-block.html`. Everything is self-contained (styles, fonts, the logo as a base64 image) — nothing else to configure on that block.

**2. Qualification form — its own separate page** (e.g. `/media-consultation`), using a native Squarespace **Form Block** with these exact fields (matches `brand/media-consultation-system.md`'s "Qualification form" section, and the label keywords `process_new_leads.py` looks for):

| Field | Type |
|---|---|
| Decision-maker name | Short answer |
| Company | Short answer |
| Website | Short answer |
| Industry | Short answer |
| Service area and locations | Short answer |
| Work email | Email |
| Mobile phone | Phone |
| Preferred meeting type | Multiple choice: Zoom / In person |
| Office team size | Short answer |
| Field team size | Short answer |
| Approximate monthly leads | Short answer |
| Average completed-job value range | Short answer |
| Current CRM / scheduling / phone / estimating / invoicing / marketing systems | Short answer (one field, or split per system if you want cleaner data) |
| Main workflow problem | Multiple choice — use the same 7 situation-selector options from the landing page, plus "Other" |
| Description of what currently happens | Paragraph |
| Approximate open estimates or uncontacted leads | Short answer |
| Desired improvement and target timeline | Paragraph |
| Other decision-makers who should attend | Short answer |
| Consent to be contacted about this inquiry | Checkbox, required, with disclosure text |

**3. Connect storage.** In the Form Block's settings → **Storage**, connect **Google Sheets** if your plan supports it (this is what lets `process_new_leads.py` read submissions). If it's not available, fall back to email notification — triage becomes fully manual, which is still consistent with what you chose.

**4. Wire up the CTAs.** Once page 2 exists, go back into the Code Block from step 1 and replace every `href="#consultation-form"` and the final CTA's `href="#"` with the real URL of that page.

**5. Acuity for Media.** Recommend adding a new **Appointment Type** ("Media Workflow Consultation," Zoom + in-person options) inside the *same* Acuity account already running `stallioncraftsmanship.as.me` — gives Media its own distinct booking link without paying for a second subscription. A fully separate Acuity account is possible too if you'd rather keep them completely apart; costs more, otherwise no functional difference for this workflow.

**6. Favicon caveat.** Squarespace favicons are site-wide (Design → Logo & Favicon), not per-page. If Media stays as a page on Craftsmanship's existing site, the browser tab icon will remain Craftsmanship's bronze mark for both — a real tradeoff of sharing one site. Only a separate Squarespace site gets Media its own favicon.

## Pipeline stages (manual tracking column in the Sheet)
1. New assessment · 2. Under review · 3. Qualified - scheduling sent · 4. Consultation scheduled · 5. Consultation completed · 6. Evidence requested · 7. Solution presentation scheduled · 8. Proposal sent · 9. Decision pending · 10. Won · 11. Nurture · 12. Lost or disqualified · 13. Implementation · 14. Monthly management.

## Edge cases / notes
- **Sheet not shared / wrong gid**: `process_new_leads.py` fails clearly, same error shape as `get_recipients.py`.
- **Re-surfacing a lead on purpose**: `--reset` clears `.state/leads_seen.json` (e.g. after testing, or if state got corrupted). Normal runs should never need this — it'll re-report every historical lead.
- **`.state/` is gitignored, not `.tmp/`**: it holds lead PII (names, emails, phone numbers) so it's never committed, but unlike `.tmp/` it isn't disposable — deleting it just means old leads get re-surfaced on the next run, not lost data (the Sheet is still the source of truth).
- **Never put credentials in the Sheet, in lead notes, or in chat** — the sales doc says this explicitly (step 9), and it matches this repo's own `.env`-only secrets rule.
- **Squarespace Form → Google Sheets storage** may require a paid plan tier. If unavailable, the fallback is email notification per submission with no automated triage — still fits "manual follow-up," just without `process_new_leads.py` in the loop. See the setup notes for how to check.
- **Don't invent qualification reasons.** If a free-text answer is ambiguous, say so and ask the founder rather than guessing toward "qualified" — the cost of over-qualifying (wasted consultation) is much lower than the cost of wrongly discouraging a real prospect, but neither should be silent.
