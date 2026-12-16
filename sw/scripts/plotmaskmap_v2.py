"""
Plot the pixel mask of a quad chip yml file, with the active yield of each chip.
Based on plotmaskmap.py. Black = masked (off), white = active (on).

  cd sw/scripts
  python3.12 plotmaskmap_v2.py w112q10_optimized_chip4.yml

Output: maskmap_<yml name>.pdf in the current folder. An existing pdf is not
overwritten: _2, _3, ... is added to the name.

Active yield = active pixels / all 35 x 35 = 1225 pixels.
The second number leaves out columns 0-2, which are always off (1120 pixels).
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml

N_COLS = 35
N_ROWS = 35
N_OFF_COLS = 3                    # columns 0-2 are always off
LAYOUT = [[2, 3], [0, 1]]         # chip position, seen as in plotmaskmap.py


def build_mask_map(recconfig):
    """Array [row, col]: 1 = masked. Bit 0 is the injection switch, bit r+1 is row r."""
    m = np.zeros((N_ROWS, N_COLS), dtype=np.uint8)
    for col_name, (_, value) in recconfig.items():
        c = int(col_name.replace("col", ""))
        if c < N_COLS:
            for r in range(N_ROWS):
                m[r, c] = value >> (r + 1) & 1
    return m


def active_yield(mask):
    """(active, total, %) for a mask map."""
    active = int((mask == 0).sum())
    return active, mask.size, 100 * active / mask.size


def new_name(stem):
    path, n = f"maskmap_{stem}.pdf", 1
    while os.path.exists(path):
        n += 1
        path = f"maskmap_{stem}_{n}.pdf"
    return path


parser = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("name", help="yml file name in config/ (ex: w112q10_optimized_chip4.yml)")
args = parser.parse_args()

filename = args.name if args.name.endswith(".yml") else args.name + ".yml"
stem = os.path.basename(filename)[:-4]
folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config")
with open(os.path.join(folder, filename)) as f:
    conf = yaml.safe_load(f)["astropix3"]

masks = {c: build_mask_map(conf[f"config_{c}"]["recconfig"])
         for c in range(4) if f"config_{c}" in conf}
if not masks:
    parser.error("no chip (config_0 ... config_3) in this file")
if "config_4" in conf:
    print("WARNING: this file has more than 4 chips, only chips 0-3 are used")

fig, axs = plt.subplots(2, 2, figsize=(10, 11.8))
for i in range(2):
    for j in range(2):
        ax, chip = axs[i][j], LAYOUT[i][j]
        ax.set_xlabel("Column")
        ax.set_ylabel("Row")
        ax.set_xlim(0, N_COLS)
        ax.set_ylim(0, N_ROWS)
        ax.set_xticks(range(0, 36, 5))
        ax.set_yticks(range(0, 36, 5))
        ax.set_aspect("equal")
        if chip not in masks:
            ax.set_title(f"Chip {chip}")
            ax.text(N_COLS / 2, N_ROWS / 2, "not in this file", ha="center", va="center")
            continue
        m = masks[chip]
        # pixel (c, r) fills the square c..c+1, r..r+1
        ax.imshow(m, origin="lower", extent=(0, N_COLS, 0, N_ROWS), cmap="gray_r",
                  vmin=0, vmax=1, interpolation="nearest")
        ax.grid(True, color="gray", linestyle="--", linewidth=0.5, alpha=0.7)
        n, total, pct = active_yield(m)
        n2, total2, pct2 = active_yield(m[:, N_OFF_COLS:])
        ax.set_title(f"Chip {chip}:  active yield {pct:.1f}%  ({n}/{total})\n", fontsize=12)
        ax.text(0.5, 1.02, f"without col 0-2: {pct2:.1f}%  ({n2}/{total2})",
                transform=ax.transAxes, ha="center", va="bottom", fontsize=10, color="0.3")

print(f"{stem}\nchip   active/total  yield    without col 0-2")
for chip, m in masks.items():
    n, total, pct = active_yield(m)
    n2, total2, pct2 = active_yield(m[:, N_OFF_COLS:])
    print(f"{chip:4d}   {n:5d}/{total:<5d}  {pct:5.1f}%   {n2:5d}/{total2:<5d} {pct2:5.1f}%")
whole = np.concatenate(list(masks.values()))
n, total, pct = active_yield(whole)
n2, total2, pct2 = active_yield(whole[:, N_OFF_COLS:])
print(f" all   {n:5d}/{total:<5d}  {pct:5.1f}%   {n2:5d}/{total2:<5d} {pct2:5.1f}%")

fig.suptitle(f"Mask map: {stem}   (black = masked)\n"
             f"All {len(masks)} chips: active yield {pct:.1f}% ({n}/{total}), "
             f"without col 0-2: {pct2:.1f}% ({n2}/{total2})", fontsize=13)
plt.tight_layout(rect=(0, 0, 1, 0.97), h_pad=3)
out = new_name(stem)
plt.savefig(out)
print(f"Created {out}")
