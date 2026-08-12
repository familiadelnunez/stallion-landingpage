# Workflow: Newsletter Automation

## Objective
Turn a topic into a researched, on-brand, illustrated HTML newsletter and send it to the active recipient list.

## When to use
The founder gives a topic (and which brand it's for). Run this end to end, but never send to the real list without an explicit go-ahead.

## Required inputs
- **Topic** (free text)
- **Brand**: `craftsmanship` or `media` — determines voice, palette, and audience (see reference table below). Ask if it isn't obvious from the topic.
- **Recipient source**: a Google Sheet ID (and range, default `Sheet1!A:B`) with an `email` column and optional `status` column.

## Brand reference (so this file is self-sufficient — no need to re-open the guideline images)

| | Stallion Craftsmanship | Stallion Media |
|---|---|---|
| Audience | Homeowners, investors, property/building maintenance decision-makers | Construction / home-service company owners |
| Voice | Clear, calm, capable — neighborly without being casual | Precise, intelligent, responsive, measurable |
| Palette | Espresso `#261A14`, Saddle `#6B4226`, Limestone `#D8C8AE`, Bronze `#B88746`, Ivory `#F4EEE4` | Obsidian `#080C10`, Graphite `#18222C`, Titanium `#AAB5C0`, Signal Cyan `#19D3FF`, Ice `#EEF7FA` |
| Display font | Cormorant Garamond | Space Grotesk |
| Body font | Manrope | Inter |

Source of truth: `brand/craftsmanship Guidelines.png` and `brand/Media Guidelines.png`. Re-check those if a palette/font ever seems to have drifted from this table.

## Tools used (in order)
1. `tools/research_topic.py` — Perplexity research
2. **No tool** — the agent reads `research.json` and the brand reference above, and writes `copy.json` directly (this is the one creative step; see schema below)
3. `tools/generate_image.py` — one call per entry in `copy.json`'s `image_prompts`
4. `tools/render_newsletter_email.py` — builds the final HTML
5. `tools/get_recipients.py` — pulls the active recipient list from the Sheet
6. `tools/send_email.py` — sends (always `--dry-run` first)

## `copy.json` schema (step 2's output, read by steps 3 and 4)
```json
{
  "brand": "craftsmanship",
  "topic": "...", "subject": "...", "preheader": "...", "headline": "...",
  "intro_html": "<p>...</p>",
  "sections": [{"heading": "...", "body_html": "<p>...</p>"}],
  "cta": {"text": "...", "url": "..."},
  "footer_note": "...",
  "image_prompts": [{"prompt": "...", "alt_text": "...", "aspect_ratio": "16:9"}]
}
```
`image_prompts` defaults to one entry (a hero image) unless there's a clear reason for more. `intro_html`/`sections[].body_html` should be simple HTML fragments (`<p>`, `<strong>`, `<em>`, `<a>`) — no markdown, no raw text.

## Steps
1. Run `python tools/research_topic.py "<topic>" --out .tmp/newsletter/<run-id>/research.json`.
2. Read the research, write `.tmp/newsletter/<run-id>/copy.json` in the chosen brand's voice, citing/reflecting what the research actually found — don't invent facts or stats research.json doesn't support.
3. For each entry in `image_prompts`, run `python tools/generate_image.py "<prompt>" --out .tmp/newsletter/<run-id>/images/N.png --aspect-ratio <ratio>`.
4. Run `python tools/render_newsletter_email.py --copy .tmp/newsletter/<run-id>/copy.json --images <comma-separated image paths> --brand <brand> --out .tmp/newsletter/<run-id>/email.html`.
5. Open `email.html` in a browser and read it before going further.
6. Run `python tools/get_recipients.py --sheet-id <SHEET_ID>` to get the active list.
7. Run `python tools/send_email.py --to "<recipients>" --subject "<copy.json subject>" --html .tmp/newsletter/<run-id>/email.html --dry-run` and check the `.eml` output.
8. Only after explicit founder confirmation, re-run step 7 without `--dry-run`.

## Edge cases / notes
- **Kie.ai polling timeout**: `generate_image.py` prints the `taskId` on timeout. Don't regenerate blindly — that spends credits twice. Check the task later, or increase `--timeout`.
- **Perplexity citations**: treat as a starting point, not ground truth — spot-check anything that will be stated as fact in the newsletter.
- **Image aspect ratio**: the email column is ~536px wide. `16:9` or `4:3` read well; `9:16` will look small and awkward — avoid it here.
- **First-ever send**: adding the `gmail.send` scope to `tools/google_auth.py` means `token.json` must be deleted once so the next `get_credentials()` call re-consents with the new scope.
- **Image embedding**: images are inlined as base64 `data:` URIs (simplest, no hosting needed). Some clients (notably Outlook desktop) block `data:` images. If that becomes a real problem, the fix is a CID (`multipart/related`) upgrade to `render_newsletter_email.py`/`send_email.py` — not built yet.
- **Recipient status column**: rows with `status` set to anything other than blank/`active` are skipped by `get_recipients.py` — use this to pause someone without deleting their row.
