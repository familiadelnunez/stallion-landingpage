"""Render copy.json + generated images into a self-contained HTML newsletter email.

Pure templating -- no network calls, nothing to dry-run. Images are embedded as
base64 data: URIs (v1 approach -- simplest, no hosting needed; tradeoff is that
some clients like Outlook desktop block data: URIs, see workflows/newsletter_automation.md).

Usage:
    python tools/render_newsletter_email.py --copy PATH/copy.json \
        --images PATH/img1.png,PATH/img2.png --brand craftsmanship|media --out PATH/email.html
"""

import argparse
import base64
import json
import mimetypes
import os
from string import Template

TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "templates", "newsletter_email.html")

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
    },
}


def image_to_data_uri(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    mime = mime or "image/png"
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def render_image_row(path: str, alt_text: str) -> str:
    data_uri = image_to_data_uri(path)
    return f"""<tr>
            <td style="padding:20px 32px 0;">
              <img src="{data_uri}" alt="{alt_text}" width="536" style="width:100%; max-width:536px; height:auto; display:block; border-radius:4px;">
            </td>
          </tr>"""


def render_sections(sections: list) -> str:
    blocks = []
    for section in sections:
        blocks.append(
            f"""<h2 style="margin:22px 0 8px; font-family:$display_font; font-size:19px; color:$heading_color; font-weight:700;">{section['heading']}</h2>
<div style="font-family:$body_font; font-size:16px; line-height:1.6; color:$text_color;">{section['body_html']}</div>"""
        )
    return "\n".join(blocks)


def render(copy: dict, image_paths: list, brand_key: str) -> str:
    if brand_key not in BRANDS:
        raise ValueError(f"Unknown brand '{brand_key}'. Choose one of: {list(BRANDS)}")
    brand = BRANDS[brand_key]

    with open(TEMPLATE_PATH) as f:
        template = Template(f.read())

    image_prompts = copy.get("image_prompts", [])
    hero_html = ""
    extra_html = ""
    if image_paths:
        alt = image_prompts[0]["alt_text"] if image_prompts else copy.get("headline", "")
        hero_html = render_image_row(image_paths[0], alt)
        for i, path in enumerate(image_paths[1:], start=1):
            alt = image_prompts[i]["alt_text"] if i < len(image_prompts) else copy.get("headline", "")
            extra_html += render_image_row(path, alt)

    # sections_html contains its own $display_font/$heading_color/etc tokens,
    # so substitute it through the same brand mapping before the final pass.
    sections_html = Template(render_sections(copy.get("sections", []))).safe_substitute(**brand)

    values = {
        **brand,
        "preheader": copy.get("preheader", ""),
        "headline": copy.get("headline", ""),
        "intro_html": copy.get("intro_html", ""),
        "sections_html": sections_html,
        "hero_image_html": hero_html,
        "extra_images_html": extra_html,
        "cta_text": copy.get("cta", {}).get("text", "Learn more"),
        "cta_url": copy.get("cta", {}).get("url", "#"),
        "footer_note": copy.get("footer_note", ""),
    }
    return template.substitute(**values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--copy", required=True, help="Path to copy.json")
    parser.add_argument("--images", default="", help="Comma-separated image file paths, in order")
    parser.add_argument("--brand", required=True, choices=list(BRANDS), help="Brand palette to render with")
    parser.add_argument("--out", required=True, help="Output HTML path")
    args = parser.parse_args()

    with open(args.copy) as f:
        copy = json.load(f)

    image_paths = [p.strip() for p in args.images.split(",") if p.strip()]

    html = render(copy, image_paths, args.brand)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        f.write(html)

    print(f"Rendered {args.brand} newsletter to {args.out}")


if __name__ == "__main__":
    main()
