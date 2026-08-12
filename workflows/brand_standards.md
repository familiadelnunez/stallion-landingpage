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

Full guideline sheets (palette, type, usage rules, source of truth if a mark ever needs re-cropping): `brand/craftsmanship Guidelines.png`, `brand/Media Guidelines.png`.

## How to use them

- **Icon mark + live text**, not a flattened logo-as-image lockup. Pair the icon (32–40px) with the brand name set in real HTML using the brand's actual display font (Cormorant Garamond for Craftsmanship, Space Grotesk for Media) — crisper at every size than a raster wordmark, and the text stays selectable/accessible.
- Embed as a base64 `data:` URI for anything self-contained (emails, single-file pages) — no external image hosting dependency.
- Placement: masthead/header always. Footer too if the piece is long enough to need a visual anchor at the end (newsletters do this already).
- Favicon is a separate, site-level concern in Squarespace (Design → Logo & Favicon) — not something a page-level Code Block can set. If a brand's page lives on a site whose favicon belongs to the *other* brand, that's a known tradeoff of sharing one Squarespace site — flag it, don't silently ignore it.

## Where this is enforced today

- `tools/render_newsletter_email.py` — pulls the right mark automatically via each brand's `logo_path`. No manual step, can't be skipped.
- `site/stallion-media/squarespace-code-block.html` — mark is embedded directly in the masthead markup.

## If the brand refreshes

Re-crop the new mark from the updated guideline sheet, overwrite the same file path (don't rename — everything above points at these exact paths), and spot check anything already using it still looks right.
