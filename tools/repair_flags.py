#!/usr/bin/env python3
"""Redraw the 60x40 flags that lost one of their real colors.

build_flags.py merges any color under 3% of the flag into its neighbour, which
turned Libya's white crescent green and dropped the script from the Saudi flag.
This finds each flag's flat colors in a large picture, then gives every small
pixel the color that covers most of it, so thin details keep their own color.

The large pictures are the 1000px PNGs in the npm package svg-country-flags
(public domain). Flags that already hold all their colors are left alone.

Usage: python tools/repair_flags.py path/to/png1000px [--write]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parent.parent / 'assets' / 'flags'
W, H = 60, 40
# Redrawn in visuals/flags.py, newer here than in the package, or (Peru) shown there with its state arms
SKIP = {'cn', 'us', 'sy', 'kg', 'pe'}


def flat_colors(img, min_share=0.003, merge=70):
    """Colors that fill solid areas, largest first."""
    a = np.asarray(img, int)
    flat = (np.abs(np.diff(a, axis=0))[:, :-1].sum(2) < 10) & (np.abs(np.diff(a, axis=1))[:-1].sum(2) < 10)
    px = a[:-1, :-1][flat]
    # Count in coarse steps, so slight noise in a field does not hide its color
    _, group, n = np.unique(px // 12, axis=0, return_inverse=True, return_counts=True)
    group = group.ravel()
    vals = np.stack([np.bincount(group, px[:, k]) / n for k in range(3)], 1).round().astype(int)
    out = []
    for i in np.argsort(-n):
        if n[i] < min_share * a.shape[0] * a.shape[1]:
            break
        if all(np.abs(vals[i] - c).sum() > merge for c in out):
            out.append(vals[i])
    return np.array(out)


def shrink(img, colors):
    """Each small pixel takes the color covering most of it; rare colors get a head start."""
    big = np.asarray(img.resize((W * 10, H * 10), Image.LANCZOS), int)
    near = np.abs(big[:, :, None] - colors[None, None]).sum(3).argmin(2)
    share = np.stack([(near == k).reshape(H, 10, W, 10).mean((1, 3)) for k in range(len(colors))], 2)
    total = share.mean((0, 1))
    return colors[(share * np.where(total < 0.05, 1.35, 1.0)).argmax(2)].astype('uint8')


def main():
    src, write = Path(sys.argv[1]), '--write' in sys.argv
    done = []
    for path in sorted(ASSETS.glob('*.png')):
        if path.stem in SKIP:
            continue
        ref = Image.open(src / path.name).convert('RGBA').convert('RGB')
        colors = flat_colors(ref)
        ours = np.unique(np.asarray(Image.open(path).convert('RGB'), int).reshape(-1, 3), axis=0)
        lost = [c for c in colors if np.abs(ours - c).sum(1).min() > 150]
        if lost:
            done.append(path.stem)
            if write:
                Image.fromarray(shrink(ref, colors)).save(path)
    print(len(done), 'flags', 'redrawn:' if write else 'to redraw:', ' '.join(done))


if __name__ == '__main__':
    main()
