"""The README's six lesion photos: the same six test images as figures/gradcam.png, found in the dataset.

    python docs/readme/src/lesions.py OUT_DIR

Each 64 x 64 tile of the Grad-CAM figure is matched to one image of HAM10000, so every film shows the same six and the
README never shows more. Writes, for i = 0..5: photo-i.jpg (the original, cropped square), input-i.png and cam-i.png
(the 64 x 64 input and its Grad-CAM overlay, as in the figure), plus lesions.js with their labels.

Needs the dataset where kagglehub keeps it (run the notebook once), or HAM10000_DIR. Nothing from it is committed.
Photos: Tschandl et al. 2018, CC BY-NC 4.0.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
KAGGLE = Path.home() / ".cache/kagglehub/datasets/kmader/skin-cancer-mnist-ham10000/versions/2"
# What the figure prints above each tile, and what notebook section 16.2 says about where most of the heat is.
TILES = [("mel", "mel", False), ("mel", "mel", True), ("mel", "bkl", True),
         ("nv", "nv", False), ("nv", "nv", False), ("nv", "mel", True)]


def runs(mask: np.ndarray) -> list[tuple[int, int]]:
    edge = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(int)))
    return [(a, b) for a, b in zip(edge[::2], edge[1::2]) if b - a > 100]


def main() -> None:
    out, data = Path(sys.argv[1]), Path(os.environ.get("HAM10000_DIR", KAGGLE))
    out.mkdir(parents=True, exist_ok=True)
    if not (data / "ham10000_64px_uint8.npz").exists():
        sys.exit(f"HAM10000 is not in {data}. Run FinalProject.ipynb once, or set HAM10000_DIR.")
    with (data / "HAM10000_metadata.csv").open() as f:
        dx = {r["image_id"]: r["dx"] for r in csv.DictReader(f)}
    with np.load(data / "ham10000_64px_uint8.npz") as z:
        small, ids = z["images"], z["image_id"]

    fig = np.asarray(Image.open(ROOT / "figures/gradcam.png").convert("RGB")).astype(np.int16)
    ink = (fig < 250).any(axis=2)
    cols = runs(ink[300:800].mean(axis=0) > 0.9)
    assert len(cols) == len(TILES), cols
    rows = runs(ink[:, cols[0][0]:cols[0][1]].mean(axis=1) > 0.9)
    top, bottom = rows[0][0], rows[-1][1]

    labels = []
    for i, ((a, b), (true, pred, on)) in enumerate(zip(cols, TILES)):
        side = b - a                                        # square tiles; the lower row covers the foot of the upper
        at = ((np.arange(64) + 0.5) * side / 64).astype(int)
        upper, lower = fig[top + at[:60]][:, a + at], fig[bottom - side + at][:, a + at]
        err = np.abs(small[:, :60].astype(np.int16) - upper).mean(axis=(1, 2, 3))
        best = np.argsort(err)[:2]
        assert err[best[0]] < 3 < err[best[1]], (i, err[best])   # one match, and only one
        name = str(ids[best[0]])
        assert dx[name] == true, (name, dx[name], true)
        for kind, px in (("input", small[best[0]]), ("cam", lower)):
            Image.fromarray(px.astype(np.uint8)).save(out / f"{kind}-{i}.png")
        photo = Image.open(next(data.glob(f"HAM10000_images_part_*/{name}.jpg")))
        edge = (photo.width - photo.height) // 2
        photo.crop((edge, 0, edge + photo.height, photo.height)).save(out / f"photo-{i}.jpg", quality=95)
        labels.append(dict(true=true, pred=pred, onLesion=on))
        print(f"  tile {i}: {name}, {true}, mean error {err[best[0]]:.2f} (next best {err[best[1]]:.1f})")
    (out / "lesions.js").write_text(f"window.LESIONS = {json.dumps(labels)};\n")


if __name__ == "__main__":
    main()
