# Workflow: Brand Standards (shared reference)

## Objective
One place stating the non-negotiable brand rules that apply across every HTML deliverable this repo produces (newsletters, landing pages, anything future). Other workflows point here instead of repeating it.

## The rule

**Every HTML deliverable must include the current logo. No exceptions, no placeholders, no text-only "logo."**

This came from direct founder feedback (2026-08-12) after a newsletter shipped without one — it read as generic and undermined the "we're the precise, well-built option" positioning both brands depend on.

## Canonical logo files

Pre-cropped, icon-only marks extracted from the full guideline sheets — use these directly, don't re-crop from the guideline PNGs each time:

- **Stallion Craftsmanship**: `brand/stallion-craftsmanship-mark.png`
- **Stallion Media**: `brand/stallion-media-mark.png`

Full guideline sheet for Craftsmanship (palette, type, usage rules): `brand/Stallion Craftsmanship Guidelines.png`. Media's equivalent sheet is no longer in the repo — `workflows/newsletter_automation.md`'s brand reference table is the sole source of truth for Media's palette/fonts/voice until a new one shows up.

## How to use them

- **Icon mark + live text**, not a flattened logo-as-image lockup. Pair the icon (32–40px) with the brand name set in real HTML using the brand's actual display font (Cormorant Garamond for Craftsmanship, Space Grotesk for Media) — crisper at every size than a raster wordmark, and the text stays selectable/accessible.
- Embed as a base64 `data:` URI for anything self-contained (emails, single-file pages) — no external image hosting dependency.
- Placement: masthead/header always. Footer too if the piece is long enough to need a visual anchor at the end (newsletters do this already).
- Favicon is a separate, site-level concern in Squarespace (Design → Logo & Favicon) — not something a page-level Code Block can set. If a brand's page lives on a site whose favicon belongs to the *other* brand, that's a known tradeoff of sharing one Squarespace site — flag it, don't silently ignore it.

## Where this is enforced today

- `tools/render_newsletter_email.py` — pulls the right mark automatically via each brand's `logo_path`. No manual step, can't be skipped.
- `site/stallion-media/squarespace-code-block.html` — mark is embedded directly in the masthead markup.
- `site/stallion-media/index.html` — mark embedded in the header, alongside the live-text wordmark.
- `site/stallion-media/founder-pitch-deck.html` — mark embedded in the persistent top-left brand chip and the title-slide centerpiece.

Every file above bakes the mark in as a base64 data URI at build time (not a live reference to the PNG), so a mark refresh means regenerating each file's embed, not just overwriting `brand/stallion-media-mark.png` and walking away. Only the newsletter tool re-embeds automatically on every run.

## Logo history

- **2026-08-12, v1 (both brands)**: icon-only marks cropped via a one-off PIL script from the original `Media Guidelines.png` / `craftsmanship Guidelines.png` sheets — a simple flat crop, not background-removed.
- **2026-08-12, v2 (current, both brands)**: replaced with cropped + background-removed icons from new founder-supplied source renders — `brand/Stallion Media LOGO.png` and `brand/Stallion Craftsmanship LOGO.png`, each a detailed icon + wordmark lockup on a flat/textured background. Extracted with `tools/extract_logo_mark.py` (flood-fill transparency from the border, wordmark band dropped), overwriting the same `brand/stallion-media-mark.png` / `brand/stallion-craftsmanship-mark.png` paths per the refresh rule below. Both brands were refreshed together specifically to keep them in sync — don't let one brand's mark drift onto an older extraction technique than the other's.

## If the brand refreshes

Run `python tools/extract_logo_mark.py "brand/<new source file>.png" --out brand/stallion-<brand>-mark.png`, tuning `--bg-tolerance` if the source background is textured (see the tool's docstring) — it detects the icon-only row band automatically and drops the wordmark, since the wordmark is always set live in HTML per the rule above. Check the printed row-band detection line: the icon should be the first (tallest) band. Preview the result composited on both a light and a dark surface before trusting it (a textured/noisy background can leave a faint fringe on dark surfaces even when tolerance is tuned well).

Then overwrite the same file path (don't rename — everything above points at this exact path), re-embed it into every file listed in "Where this is enforced today" (re-run the base64 substitution for each — the newsletter tool is the only one that reads the PNG live), and spot check each one still looks right. If only one brand's source logo changes, refresh that brand alone but re-read this section first — the two marks are meant to stay on the same extraction process even if their refresh dates drift apart.

## Exporting a slide deck (PDF / per-slide PNGs)

`tools/export_deck.py` turns a JS-carousel deck built like `site/stallion-media/founder-pitch-deck.html` into a static multi-page PDF and/or one PNG per slide:

```
python tools/export_deck.py site/stallion-media/founder-pitch-deck.html \
    --out-dir brand/stallion-media-founder-pitch-deck \
    --pdf brand/stallion-media-founder-pitch-deck.pdf \
    --width 1920
```

macOS-only (relies on `qlmanage`, the only image-rendering tool available in this repo — no headless browser is installed). It works by splitting the deck into one static HTML file per slide and screenshotting each individually, since `qlmanage` doesn't execute JavaScript and the deck's carousel is JS-driven — a direct screenshot of the deck file only ever captures slide 1. See the tool's docstring for the mechanics. Reusable for any future deck built on the same template (client-specific decks, a Craftsmanship deck, etc.), not just this one.

Exported decks live in `brand/` alongside the other permanent brand assets, named after the source deck (`<deck-name>.pdf`, `<deck-name>/slide-NN.png`). Re-export after any content or logo change to the source HTML — these are static snapshots, not live-updating.
