#!/usr/bin/env python3
"""Download a real GitHub avatar (?s=96), downsample + color-quantize it into a
24x24 pixel-passport grid, and optionally write a JSON file + enlarged preview.

Usage:
  python pixelize_avatar.py --url "https://avatars.githubusercontent.com/u/232826658?v=4&s=96" --out avatar-pixel.json
"""
from __future__ import annotations

import argparse
import io
import json
import urllib.request
from pathlib import Path

from PIL import Image, ImageEnhance

SYMBOLS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def fetch_avatar(url: str, cache: Path | None = None) -> Image.Image:
    if cache and cache.exists():
        return Image.open(cache).convert("RGB")
    req = urllib.request.Request(url, headers={"User-Agent": "gitskins-transit-boarding/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
    return Image.open(io.BytesIO(data)).convert("RGB")


def pixelize(img: Image.Image, ncolors: int = 14, zoom: float = 1.18,
             brightness: float = 1.20, contrast: float = 1.05,
             saturation: float = 1.10) -> tuple[list[str], dict[str, str]]:
    # 1) square center crop
    w, h = img.size
    side = min(w, h)
    img = img.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2))
    # 2) gentle portrait zoom so the face fills the 24x24 passport frame
    if zoom > 1.0:
        nw, nh = int(side / zoom), int(side / zoom)
        left, top = (side - nw) // 2, (side - nh) // 2
        img = img.crop((left, top, left + nw, top + nh))
    # 3) downsample to 24x24, then tone + quantize (no dither => crisp flat pixels)
    im = img.resize((24, 24), Image.Resampling.LANCZOS)
    im = ImageEnhance.Color(im).enhance(saturation)
    im = ImageEnhance.Brightness(im).enhance(brightness)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    q = im.quantize(colors=ncolors, method=Image.Quantize.MEDIANCUT,
                    dither=Image.Dither.NONE).convert("RGB")
    px = q.load()
    # 4) collect palette ordered by frequency (most common first), flat hex
    counts: dict[tuple[int, int, int], int] = {}
    for y in range(24):
        for x in range(24):
            counts[px[x, y]] = counts.get(px[x, y], 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    palette = {SYMBOLS[i]: "#%02X%02X%02X" % rgb for i, (rgb, _) in enumerate(ordered)}
    rev = {rgb: sym for sym, rgb in ((SYMBOLS[i], rgb) for i, (rgb, _) in enumerate(ordered))}
    grid = ["".join(rev[px[x, y]] for x in range(24)) for y in range(24)]
    return grid, palette


def grid_to_image(grid: list[str], palette: dict[str, str]) -> Image.Image:
    im = Image.new("RGB", (24, 24))
    px = im.load()
    for y, row in enumerate(grid):
        for x, sym in enumerate(row):
            h = palette[sym].lstrip("#")
            px[x, y] = tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    return im


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="https://avatars.githubusercontent.com/u/232826658?v=4&s=96")
    ap.add_argument("--cache", default="", help="optional local jpg cache path")
    ap.add_argument("--out", default="", help="write grid+palette JSON here")
    ap.add_argument("--preview", default="", help="write 16x enlarged preview PNG here")
    args = ap.parse_args()

    img = fetch_avatar(args.url, Path(args.cache) if args.cache else None)
    grid, palette = pixelize(img)
    assert len(grid) == 24 and all(len(r) == 24 for r in grid)
    if args.out:
        Path(args.out).write_text(json.dumps({"grid": grid, "palette": palette}, indent=2), encoding="utf-8")
    if args.preview:
        grid_to_image(grid, palette).resize((384, 384), Image.Resampling.NEAREST).save(args.preview)
    print("palette:", json.dumps(palette))
    print("PASSPORT_AVATAR_24 = [")
    for row in grid:
        print(f'    "{row}",')
    print("]")


if __name__ == "__main__":
    main()
