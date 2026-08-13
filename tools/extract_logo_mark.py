"""Crop a full logo render (icon + baked-in wordmark, on a flat/textured
background) down to a clean, background-removed, icon-only PNG mark.

Assumes the source image has the icon on top and a text wordmark below it
(the format both Stallion Media's and Stallion Craftsmanship's source logo
renders use), separated from each other and from the background by clear
gaps. Per workflows/brand_standards.md, marks are used icon-only with the
brand name set live in HTML -- this tool deliberately drops the wordmark
rather than trying to preserve it.

Background removal is a flood fill from the image border: any border-
connected pixel within --bg-tolerance of the estimated background color
becomes transparent. This only removes the *connected* background region,
so lighter tones enclosed inside the icon itself (highlights, chrome, etc.)
are left alone.

Usage:
    python tools/extract_logo_mark.py "brand/Stallion Media LOGO.png" --out brand/stallion-media-mark.png

Tune --bg-tolerance if the source background is textured/noisy (e.g. a
parchment or paper texture) and the default under- or over-removes it --
check the printed row-band detection output and the saved preview against
both a light and a dark surface before trusting the result.
"""

import argparse
import os
from collections import deque

import numpy as np
from PIL import Image


def detect_bands(row_counts: np.ndarray, min_pixels: int = 5) -> list:
    bands = []
    in_band = False
    start = 0
    for y, count in enumerate(row_counts):
        content = count > min_pixels
        if content and not in_band:
            start = y
            in_band = True
        if not content and in_band:
            bands.append((start, y - 1))
            in_band = False
    if in_band:
        bands.append((start, len(row_counts) - 1))
    return bands


def estimate_background(arr: np.ndarray, border: int = 30) -> np.ndarray:
    strips = np.concatenate(
        [
            arr[0:border, :].reshape(-1, 3),
            arr[-border:, :].reshape(-1, 3),
            arr[:, 0:border].reshape(-1, 3),
            arr[:, -border:].reshape(-1, 3),
        ]
    )
    return strips.mean(axis=0)


def find_icon_bbox(arr: np.ndarray, tolerance: float) -> tuple:
    bg = estimate_background(arr)
    dist = np.sqrt(((arr.astype(float) - bg) ** 2).sum(axis=2))
    mask_fg = dist > tolerance

    row_counts = mask_fg.sum(axis=1)
    bands = detect_bands(row_counts)
    if not bands:
        raise RuntimeError("No content detected -- try a lower --bg-tolerance.")
    print(f"Detected {len(bands)} row band(s) (icon should be the first, tallest one): {bands}")
    icon_band = bands[0]

    icon_mask = mask_fg[icon_band[0] : icon_band[1] + 1, :]
    col_counts = icon_mask.sum(axis=0)
    cols = np.where(col_counts > 3)[0]
    if len(cols) == 0:
        raise RuntimeError("No column content detected within the icon row band.")

    return icon_band[0], icon_band[1], cols.min(), cols.max()


def remove_background(crop: np.ndarray, tolerance: float, border_sample: int = 8) -> np.ndarray:
    h, w, _ = crop.shape
    border = np.concatenate(
        [
            crop[0:border_sample, :].reshape(-1, 3),
            crop[-border_sample:, :].reshape(-1, 3),
            crop[:, 0:border_sample].reshape(-1, 3),
            crop[:, -border_sample:].reshape(-1, 3),
        ]
    )
    bg = border.mean(axis=0)

    visited = np.zeros((h, w), dtype=bool)
    alpha = np.full((h, w), 255, dtype=np.uint8)

    def close_to_bg(y, x):
        return np.sqrt(((crop[y, x].astype(float) - bg) ** 2).sum()) < tolerance

    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not visited[y, x]:
                q.append((y, x))
                visited[y, x] = True
    for y in range(h):
        for x in (0, w - 1):
            if not visited[y, x]:
                q.append((y, x))
                visited[y, x] = True

    while q:
        y, x = q.popleft()
        if not close_to_bg(y, x):
            continue
        alpha[y, x] = 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    return np.dstack([crop, alpha])


def extract(src_path: str, out_path: str, bg_tolerance: float, pad: int) -> None:
    im = Image.open(src_path).convert("RGB")
    arr = np.array(im)

    top, bottom, left, right = find_icon_bbox(arr, bg_tolerance)
    top = max(0, top - pad)
    left = max(0, left - pad)
    bottom = min(arr.shape[0] - 1, bottom + pad)
    right = min(arr.shape[1] - 1, right + pad)
    crop = arr[top : bottom + 1, left : right + 1].copy()
    print(f"Icon crop: {crop.shape[1]}x{crop.shape[0]}px")

    rgba = remove_background(crop, bg_tolerance)
    out = Image.fromarray(rgba)

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    out.save(out_path)
    print(f"Saved {out_path} ({out.size[0]}x{out.size[1]}px)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("src", help="Path to the full logo render (icon + wordmark on a background)")
    parser.add_argument("--out", required=True, help="Output path for the icon-only, background-removed PNG")
    parser.add_argument(
        "--bg-tolerance",
        type=float,
        default=45.0,
        help="Color-distance threshold for flood-fill background removal. Raise for noisy/textured "
        "backgrounds, lower if parts of the icon are being eaten.",
    )
    parser.add_argument("--pad", type=int, default=14, help="Padding (px) kept around the detected icon bbox")
    args = parser.parse_args()

    extract(args.src, args.out, args.bg_tolerance, args.pad)


if __name__ == "__main__":
    main()
