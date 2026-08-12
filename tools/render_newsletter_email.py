"""Render copy.json + generated images into a self-contained HTML newsletter email.

Pure templating -- no network calls, nothing to dry-run. Images are embedded as
base64 data: URIs (v1 approach -- simplest, no hosting needed; tradeoff is that
some clients like Outlook desktop block data: URIs, see workflows/newsletter_automation.md).

Usage:
    python tools/render_newsletter_email.py --copy PATH/copy.json \
        --images PATH/img1.png,PATH/img2.png --brand craftsmanship|media --out PATH/email.html

Quality bar (see workflows/newsletter_automation.md): every newsletter should
include the brand logo (handled automatically here), a stats block, and at
least one image beyond the hero -- images[1:] are interleaved between body
sections rather than dumped all at the end.
"""

import argparse
import base64
import json
import mimetypes
import os
from string import Template

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "templates", "newsletter_email.html")
BRAND_DIR = os.path.join(os.path.dirname(__file__), "..", "brand")

BRANDS = {
    "craftsmanship": {
        "brand_name": "Stallion Craftsmanship",
        "tagline": "Premium Property Care &middot; Bakersfield, California",
        "bg_color": "#F3EEE3",
        "surface_color": "#F4EEE4",  # Ivory
        "heading_color": "#261A14",  # Espresso
        "text_color": "#3A2A1E",
        "muted_color": "#6B4226",  # Saddle
        "rule_color": "#D8C8AE",  # Limestone
        "accent_color": "#B88746",  # Bronze
        "accent_text_color": "#F4EEE4",
        "display_font": "'Cormorant Garamond', Georgia, 'Times New Roman', serif",
        "body_font": "'Manrope', 'Segoe UI', Helvetica, Arial, sans-serif",
        "font_link_href": "https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Manrope:wght@400;500;700&display=swap",
        "logo_path": os.path.join(BRAND_DIR, "stallion-craftsmanship-mark.png"),
    },
    "media": {
        "brand_name": "Stallion Media",
        "tagline": "Automation Systems for Home-Service Companies",
        "bg_color": "#080C10",
        "surface_color": "#18222C",  # Graphite
        "heading_color": "#EEF7FA",  # Ice
        "text_color": "#D7E2E8",
        "muted_color": "#AAB5C0",  # Titanium
        "rule_color": "#2A3542",
        "accent_color": "#19D3FF",  # Signal Cyan
        "accent_text_color": "#080C10",
        "display_font": "'Space Grotesk', 'Segoe UI', Helvetica, Arial, sans-serif",
        "body_font": "'Inter', -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif",
        "font_link_href": "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700&family=Inter:wght@400;500;700&display=swap",
        "logo_path": os.path.join(BRAND_DIR, "stallion-media-mark.png"),
    },
}


def image_to_data_uri(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    mime = mime or "image/png"
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def render_hero_image(path: str, alt_text: str) -> str:
    data_uri = image_to_data_uri(path)
    return f"""<tr>
            <td style="padding:20px 32px 0;">
              <img src="{data_uri}" alt="{alt_text}" width="556" style="width:100%; max-width:556px; height:auto; display:block; border-radius:4px;">
            </td>
          </tr>"""


def render_inline_image(path: str, alt_text: str) -> str:
    data_uri = image_to_data_uri(path)
    return f"""<img src="{data_uri}" alt="{alt_text}" width="556" style="width:100%; max-width:556px; height:auto; display:block; border-radius:4px; margin:20px 0;">"""


def render_stats(stats: list) -> str:
    if not stats:
        return ""
    n = len(stats)
    width_pct = 100 // n
    cells = []
    for stat in stats:
        cells.append(
            f"""<td width="{width_pct}%" valign="top" style="padding:18px 14px; border-right:1px solid $rule_color;">
                <div style="font-family:$display_font; font-size:26px; font-weight:700; color:$accent_color;">{stat['number']}</div>
                <div style="font-family:$body_font; font-size:13px; color:$text_color; margin-top:6px; line-height:1.4;">{stat['label']}</div>
                <div style="font-family:$body_font; font-size:11px; color:$muted_color; margin-top:8px;">{stat.get('source', '')}</div>
              </td>"""
        )
    # remove the trailing border-right on the last cell
    cells[-1] = cells[-1].replace("border-right:1px solid $rule_color;", "")
    row = "".join(cells)
    return f"""<tr>
            <td style="padding:24px 32px 0;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid $rule_color; border-radius:6px;">
                <tr>{row}</tr>
              </table>
            </td>
          </tr>"""


def render_pull_quote(pull_quote: dict) -> str:
    if not pull_quote:
        return ""
    attribution = pull_quote.get("attribution", "")
    attribution_html = (
        f'<div style="margin-top:12px; font-family:$body_font; font-size:12px; color:$muted_color;">{attribution}</div>'
        if attribution
        else ""
    )
    return f"""<tr>
            <td style="padding:28px 32px 0;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-left:3px solid $accent_color;">
                <tr>
                  <td style="padding:4px 0 4px 20px; font-family:$display_font; font-size:19px; font-style:italic; line-height:1.45; color:$heading_color;">
                    &ldquo;{pull_quote['text']}&rdquo;
                    {attribution_html}
                  </td>
                </tr>
              </table>
            </td>
          </tr>"""


def render_sections(sections: list, inline_images: list, image_prompts: list) -> str:
    """inline_images are images[1:] (images[0] is the hero), interleaved one
    per section after sections[0], sections[1], ... image_prompts (also
    offset by the hero) supplies alt text."""
    blocks = []
    for i, section in enumerate(sections):
        blocks.append(
            f"""<h2 style="margin:22px 0 8px; font-family:$display_font; font-size:19px; color:$heading_color; font-weight:700;">{section['heading']}</h2>
<div style="font-family:$body_font; font-size:16px; line-height:1.6; color:$text_color;">{section['body_html']}</div>"""
        )
        if i < len(inline_images):
            alt = image_prompts[i]["alt_text"] if i < len(image_prompts) else section["heading"]
            blocks.append(render_inline_image(inline_images[i], alt))
    return "\n".join(blocks)


def render(copy: dict, image_paths: list, brand_key: str) -> str:
    if brand_key not in BRANDS:
        raise ValueError(f"Unknown brand '{brand_key}'. Choose one of: {list(BRANDS)}")
    brand = BRANDS[brand_key]

    with open(TEMPLATE_PATH) as f:
        template = Template(f.read())

    image_prompts = copy.get("image_prompts", [])
    hero_html = ""
    if image_paths:
        hero_alt = image_prompts[0]["alt_text"] if image_prompts else copy.get("headline", "")
        hero_html = render_hero_image(image_paths[0], hero_alt)

    inline_images = image_paths[1:]
    inline_prompts = image_prompts[1:]
    sections_raw = render_sections(copy.get("sections", []), inline_images, inline_prompts)

    stats_raw = render_stats(copy.get("stats", []))
    pull_quote_raw = render_pull_quote(copy.get("pull_quote"))

    # These blocks carry their own $token references (colors/fonts), so
    # substitute them through the brand mapping before the final template pass.
    sections_html = Template(sections_raw).safe_substitute(**brand)
    stats_html = Template(stats_raw).safe_substitute(**brand)
    pull_quote_html = Template(pull_quote_raw).safe_substitute(**brand)

    values = {
        **brand,
        "logo_data_uri": image_to_data_uri(brand["logo_path"]),
        "preheader": copy.get("preheader", ""),
        "headline": copy.get("headline", ""),
        "intro_html": copy.get("intro_html", ""),
        "sections_html": sections_html,
        "stats_html": stats_html,
        "pull_quote_html": pull_quote_html,
        "hero_image_html": hero_html,
        "cta_text": copy.get("cta", {}).get("text", "Learn more"),
        "cta_url": copy.get("cta", {}).get("url", "#"),
        "footer_note": copy.get("footer_note", ""),
    }
    return template.substitute(**values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--copy", required=True, help="Path to copy.json")
    parser.add_argument("--images", default="", help="Comma-separated image file paths, in order (first = hero)")
    parser.add_argument("--brand", required=True, choices=list(BRANDS), help="Brand palette to render with")
    parser.add_argument("--out", required=True, help="Output HTML path")
    args = parser.parse_args()

    with open(args.copy) as f:
        copy = json.load(f)

    image_paths = [p.strip() for p in args.images.split(",") if p.strip()]

    if len(image_paths) < 2:
        print(
            f"WARNING: only {len(image_paths)} image(s) provided. The newsletter quality "
            "bar (workflows/newsletter_automation.md) calls for a hero image plus at least "
            "one more -- consider generating another before sending."
        )

    html = render(copy, image_paths, args.brand)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        f.write(html)

    print(f"Rendered {args.brand} newsletter to {args.out}")


if __name__ == "__main__":
    main()
