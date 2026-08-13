# Workflow: Newsletter Automation

## Objective
Turn a topic into a researched, on-brand, illustrated HTML newsletter and send it to the active recipient list.

## When to use
The founder gives a topic (and which brand it's for). Run this end to end, but never send to the real list without an explicit go-ahead.

## Required inputs
- **Topic** (free text)
- **Brand**: `craftsmanship` or `media` — determines voice, palette, and audience (see reference table below). Ask if it isn't obvious from the topic.
- **Recipient source**: a Google Sheet with an `email` column and optional `status` column, shared as **"Anyone with the link" → Viewer**. Read via its public CSV export link, not the Sheets API — no Google Cloud Console/OAuth needed. Note the sheet's data is link-readable (not access-controlled) as a result; fine for an email list, not for anything more sensitive.
- **Sender**: a Gmail address + App Password in `.env` (`GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`) — sent via SMTP, not the Gmail API. Requires 2-Step Verification on that Google account; generate the App Password at https://myaccount.google.com/apppasswords. This sidesteps the Google Cloud Console OAuth consent screen entirely, which is fiddly enough to not be worth it for a single sending account.

## Brand reference (so this file is self-sufficient — no need to re-open the guideline images)

| | Stallion Craftsmanship | Stallion Media |
|---|---|---|
| Audience | Homeowners, investors, property/building maintenance decision-makers | Construction / home-service company owners |
| Voice | Clear, calm, capable — neighborly without being casual | Precise, intelligent, responsive, measurable |
| Palette | Espresso `#261A14`, Saddle `#6B4226`, Limestone `#D8C8AE`, Bronze `#B88746`, Ivory `#F4EEE4` | Obsidian `#080C10`, Graphite `#18222C`, Titanium `#AAB5C0`, Signal Cyan `#19D3FF`, Ice `#EEF7FA` |
| Display font | Cormorant Garamond | Space Grotesk |
| Body font | Manrope | Inter |

Source of truth: `brand/Stallion Craftsmanship Guidelines.png` for Craftsmanship's palette/type/usage rules. Media's equivalent full guideline sheet (`Media Guidelines.png`) is no longer in the repo — this table is the sole source of truth for Media's palette/fonts/voice until a new guideline sheet shows up; if one does, re-check this table against it. Clean icon-only logo marks are already extracted at `brand/stallion-craftsmanship-mark.png` and `brand/stallion-media-mark.png` — `render_newsletter_email.py` embeds these in the masthead and footer automatically per brand; no need to touch the guideline images for that.

## Quality bar — non-negotiable

Founder feedback after the first newsletter (2026-08-12): it looked bland and generic, and a company selling automation/premium property care in a competitive market cannot afford to look like it has a small budget. Every newsletter from here forward must clear this bar before it goes out, dry-run or real:

- **Logo always present.** The masthead and footer both render the brand's logo mark automatically — never ship a version with the logo missing or a placeholder. Full rule: `workflows/brand_standards.md`.
- **Fact-check every stat before it ships.** Founder feedback (2026-08-12): the stat grid format is good, but don't trust Perplexity's synthesis paragraph on its own. For each number going into `copy.json`'s `stats` array, open the actual source URL from `search_results` (WebFetch it) and confirm the number is really stated there, in that context — not paraphrased, not a different number from a different section. Drop any stat you can't directly verify against its source rather than shipping it on faith. This applies to numbers used in body sections too, not just the stat grid.
- **At least 2 images, ideally 3.** One hero image plus at least one more interleaved into the body (`render_newsletter_email.py` warns if fewer than 2 image paths are passed — don't ignore that warning). Thin, text-only newsletters read as low-effort.
- **A stats/data block.** Mine `research.json` for at least 2–3 concrete, sourced numbers (not just the first stat found) and populate `copy.json`'s `stats` array. If the research genuinely doesn't support 2+ solid numbers, that's a sign the research topic itself was too narrow — consider a broader `research_topic.py` call rather than shipping with one thin stat.
- **Real depth, not filler.** Aim for 3–4 substantive body sections. Each should say something specific — a real mechanism, a real number, a real implication — not generic statements that could apply to any company in the space. If a section could be published by a competitor with the brand name swapped, rewrite it.
- **A pull-quote.** Use `copy.json`'s `pull_quote` field for the single most memorable line in the piece — gives the layout a visual anchor beyond a wall of paragraphs.

This isn't about maximalism for its own sake — it's about not reading as a bargain-bin operation in an industry where the whole pitch is "we're the precise, well-built option." Push the design and the information density every time.

## Tools used (in order)
1. `tools/research_topic.py` — Perplexity research
2. **No tool** — the agent reads `research.json` and the brand reference above, and writes `copy.json` directly (this is the one creative step; see schema below)
3. `tools/generate_image.py` — one call per entry in `copy.json`'s `image_prompts`
4. `tools/render_newsletter_email.py` — builds the final HTML
5. `tools/get_recipients.py` — pulls the active recipient list from the Sheet's CSV export (no OAuth)
6. `tools/send_email.py` — sends via Gmail SMTP + App Password, not OAuth (always `--dry-run` first)

## `copy.json` schema (step 2's output, read by steps 3 and 4)
```json
{
  "brand": "craftsmanship",
  "topic": "...", "subject": "...", "preheader": "...", "headline": "...",
  "intro_html": "<p>...</p>",
  "stats": [{"number": "$8.71", "label": "returned per $1 spent on CRM", "source": "Nucleus Research"}],
  "sections": [{"heading": "...", "body_html": "<p>...</p>"}],
  "pull_quote": {"text": "...", "attribution": "..."},
  "cta": {"text": "...", "url": "..."},
  "footer_note": "...",
  "image_prompts": [{"prompt": "...", "alt_text": "...", "aspect_ratio": "16:9"}]
}
```
Per the quality bar above: `image_prompts` should have at least 2 entries (index 0 renders as the hero; the rest interleave one-per-section, in order), `stats` should have 2–3 entries, and `pull_quote` should always be filled in. `intro_html`/`sections[].body_html` should be simple HTML fragments (`<p>`, `<strong>`, `<em>`, `<a>`) — no markdown, no raw text.

## Steps
1. Run `python tools/research_topic.py "<topic>" --out .tmp/newsletter/<run-id>/research.json`.
2. Read the research thoroughly (not just the first paragraph), write `.tmp/newsletter/<run-id>/copy.json` in the chosen brand's voice, citing/reflecting what the research actually found — don't invent facts or stats research.json doesn't support. Meet the quality bar above: 2–3 stats, 3–4 real sections, a pull-quote, and at least 2 `image_prompts`.
3. For each entry in `image_prompts` (at least 2), run `python tools/generate_image.py "<prompt>" --out .tmp/newsletter/<run-id>/images/N.png --aspect-ratio <ratio>`. Vary the prompts so the images don't look like duplicates of each other.
4. Run `python tools/render_newsletter_email.py --copy .tmp/newsletter/<run-id>/copy.json --images <comma-separated image paths, hero first> --brand <brand> --out .tmp/newsletter/<run-id>/email.html`. Heed the tool's warning if fewer than 2 image paths are passed.
5. Open `email.html` in a browser and read it before going further.
6. Run `python tools/get_recipients.py --sheet-id <SHEET_ID>` to get the active list — pass the value of `NEWSLETTER_RECIPIENTS_SHEET_ID` from `.env` explicitly (the tool doesn't read `.env` itself).
7. Run `python tools/send_email.py --to "<recipients>" --subject "<copy.json subject>" --html .tmp/newsletter/<run-id>/email.html --dry-run` and check the `.eml` output.
8. Only after explicit founder confirmation, re-run step 7 without `--dry-run`.

## Edge cases / notes
- **Kie.ai polling timeout**: `generate_image.py` prints the `taskId` on timeout. Don't regenerate blindly — that spends credits twice. Check the task later, or increase `--timeout`.
- **Kie.ai garbled text**: Nano Banana frequently renders fake, unreadable text/labels on anything resembling a UI/dashboard mockup, even when the prompt explicitly says no text. Prefer abstract/illustrative prompts (shapes, motifs, iconography) over literal "screenshot of an app" prompts, and always look at the generated image before using it — regenerate with a more abstract prompt if it happened.
- **Logo marks**: `render_newsletter_email.py` pulls from `brand/stallion-craftsmanship-mark.png` / `brand/stallion-media-mark.png` automatically per brand — these are pre-cropped icon-only marks extracted from the guideline PNGs. If a brand refresh changes the mark, re-crop and overwrite these files rather than pointing the tool at the full guideline sheet.
- **Perplexity citations**: treat as a starting point, not ground truth — spot-check anything that will be stated as fact in the newsletter.
- **Image aspect ratio**: the email column is ~536px wide. `16:9` or `4:3` read well; `9:16` will look small and awkward — avoid it here.
- **Image embedding**: images are inlined as base64 `data:` URIs (simplest, no hosting needed). Some clients (notably Outlook desktop) block `data:` images. If that becomes a real problem, the fix is a CID (`multipart/related`) upgrade to `render_newsletter_email.py`/`send_email.py` — not built yet.
- **Recipient status column**: rows with `status` set to anything other than blank/`active` are skipped by `get_recipients.py` — use this to pause someone without deleting their row.
- **SMTP auth failures**: `send_email.py` will raise clearly if `GMAIL_ADDRESS`/`GMAIL_APP_PASSWORD` are missing or Gmail rejects the login — double check 2-Step Verification is actually on and the App Password wasn't revoked/regenerated since being pasted into `.env`.
- **Sheet not shared**: `get_recipients.py` fails clearly if the CSV export comes back as an HTML page (usually means the sheet's share setting isn't "Anyone with the link").
- **`tools/google_auth.py` is no longer used by this workflow** (dropped in favor of SMTP + CSV export to avoid the Google Cloud Console OAuth consent screen). It's still available for future tools that need to *write* to Sheets/Slides/Drive, if that's ever needed.
