"""Export a JS-driven slide-deck HTML file (built with the pattern used by
site/stallion-media/founder-pitch-deck.html: a <style> block, a #deck
container of <section class="slide ...">...</section> elements, and a JS
carousel controller) to a multi-page PDF and/or one PNG per slide.

Why this exists: this repo has no headless browser (no Chrome/playwright/
wkhtmltoimage), and the deck's JS carousel means a plain screenshot tool
only ever captures slide 1 -- QuickLook (macOS's `qlmanage`, the only
image-rendering tool available here) does not execute JavaScript at all.
The workaround is to split the deck into one static standalone HTML file
per slide (shared <style>, one slide's markup, no JS needed since a lone
flex child always renders at position 0), screenshot each with `qlmanage`,
then combine the results.

macOS-only: relies on `qlmanage`, which ships with macOS. There is no
fallback for other platforms.

Usage:
    python tools/export_deck.py site/stallion-media/founder-pitch-deck.html \\
        --out-dir brand/stallion-media-founder-pitch-deck \\
        --pdf brand/stallion-media-founder-pitch-deck.pdf \\
        --width 1600
"""

import argparse
import os
import re
import shutil
import subprocess
import tempfile

from PIL import Image

SLIDE_RE = re.compile(r'(<section class="slide.*?</section>)', re.S)
COUNTER_RE = re.compile(
    r'<b id="curNum">\d+</b>&nbsp;/&nbsp;<span id="totNum">\d+</span>'
)


def split_slides(deck_html: str) -> list:
    if '<div class="deck" id="deck">' not in deck_html:
        raise RuntimeError("Doesn't look like a deck built from the standard template (no #deck container).")
    head, rest = deck_html.split('<div class="deck" id="deck">', 1)
    deck_inner, tail = rest.split("</div>\n\n  <button class=\"arrow-btn prev\"", 1)
    tail = '<button class="arrow-btn prev"' + tail

    sections = SLIDE_RE.findall(deck_inner)
    if not sections:
        raise RuntimeError("No <section class=\"slide...\"> elements found.")
    return head, tail, sections


def build_static_docs(deck_html: str, tmp_dir: str) -> list:
    head, tail, sections = split_slides(deck_html)
    total = len(sections)
    paths = []
    for i, section in enumerate(sections, 1):
        doc = head + '<div class="deck" id="deck">' + section + "</div>" + tail
        doc = COUNTER_RE.sub(f'<b>{i:02d}</b>&nbsp;/&nbsp;<span>{total:02d}</span>', doc)
        path = os.path.join(tmp_dir, f"slide-{i:02d}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(doc)
        paths.append(path)
    return paths


def screenshot(html_paths: list, tmp_dir: str, width: int) -> list:
    subprocess.run(
        ["qlmanage", "-t", "-s", str(width), "-o", tmp_dir] + html_paths,
        check=True,
        capture_output=True,
    )
    pngs = []
    for p in html_paths:
        png_path = p + ".png"
        if not os.path.exists(png_path):
            raise RuntimeError(f"qlmanage didn't produce a thumbnail for {p}")
        pngs.append(png_path)
    return pngs


def export(deck_path: str, out_dir: str, pdf_path: str, width: int):
    with open(deck_path, encoding="utf-8") as f:
        deck_html = f.read()

    with tempfile.TemporaryDirectory() as tmp_dir:
        html_paths = build_static_docs(deck_html, tmp_dir)
        print(f"Split into {len(html_paths)} slide(s), rendering...")
        png_paths = screenshot(html_paths, tmp_dir, width)

        images = [Image.open(p).convert("RGB") for p in png_paths]

        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            for i, im in enumerate(images, 1):
                out_png = os.path.join(out_dir, f"slide-{i:02d}.png")
                im.save(out_png)
            print(f"Saved {len(images)} PNG(s) to {out_dir}/")

        if pdf_path:
            os.makedirs(os.path.dirname(pdf_path) or ".", exist_ok=True)
            images[0].save(pdf_path, save_all=True, append_images=images[1:])
            print(f"Saved PDF to {pdf_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("deck", help="Path to the deck HTML file")
    parser.add_argument("--out-dir", help="Directory to write one PNG per slide into")
    parser.add_argument("--pdf", help="Path to write a multi-page PDF to")
    parser.add_argument("--width", type=int, default=1600, help="Render width in pixels (default 1600)")
    args = parser.parse_args()

    if not args.out_dir and not args.pdf:
        parser.error("Pass --out-dir, --pdf, or both -- otherwise there's nothing to do.")

    if shutil.which("qlmanage") is None:
        raise SystemExit("qlmanage not found -- this tool is macOS-only.")

    export(args.deck, args.out_dir, args.pdf, args.width)


if __name__ == "__main__":
    main()
