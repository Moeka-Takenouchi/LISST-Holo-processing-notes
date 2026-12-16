"""Compare three PyOPIA masks from one focused hologram."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
from PIL import Image
from skimage.measure import label
from compare_particle_masks import crop, draw

RUN = Path("run")
FRAME = None  # Optional image ID without extension.
LABELS = []  # Optional baseline object numbers, in panel order.
CROP_PX = 40
BAR_UM = 40


def main():
    folder = RUN / "pyopia"
    settings = json.loads((folder / "settings.json").read_text(encoding="utf-8"))
    scale, thresholds = settings["pixel_um"], settings["thresholds"]
    if len(thresholds) != 3 or np.any(np.diff(thresholds) >= 0):
        raise ValueError("Use three thresholds in decreasing order.")
    files = sorted(folder.glob("*-focussed.tiff"))
    if not files:
        raise FileNotFoundError(f"No focused images in {folder}")
    frame = FRAME or files[0].name.removesuffix("-focussed.tiff")
    focus = np.asarray(Image.open(folder / f"{frame}-focussed.tiff").convert("L"))
    masks, diameters, children = [], [], []
    for t in thresholds:
        mask = np.asarray(Image.open(folder / str(t) / f"{frame}-segmentation.tiff")) > 0
        if mask.shape != focus.shape or (masks and (mask & ~masks[-1]).any()):
            raise ValueError("Expected nested masks on the same pixel grid.")
        masks.append(mask)
        regions = label(mask, connectivity=2)
        if len(masks) == 1:
            baseline = regions
            ids = np.arange(1, baseline.max()+1)
        # Each smaller region belongs to the baseline object at its first pixel.
        labels, first, area = np.unique(regions, return_index=True, return_counts=True)
        parent = baseline.ravel()[first[labels > 0]]
        sizes = 2 * scale * np.sqrt(area[labels > 0]/np.pi)
        diameters.append(sizes)
        children.append([sizes[parent == i] for i in ids])

    counts = np.array([[len(v) for v in group] for group in children])
    retained = (counts == 1).all(axis=0)
    summary = []
    for t, sizes, group, n in zip(thresholds, diameters, children, counts):
        same = [v[0] for v, ok in zip(group, retained) if ok]
        summary.append([t, len(sizes), np.median(sizes) if len(sizes) else np.nan,
                        (n == 0).sum(), (n > 1).sum(), len(same), np.median(same) if same else np.nan])
    stats = pd.DataFrame(summary, columns=["threshold", "detections", "median_um", "lost",
                                          "split", "retained_all", "retained_median_um"])
    print(stats.round({"median_um": 2, "retained_median_um": 2}).to_string(index=False))
    stats.to_csv(RUN / f"{frame}-thresholds.csv", index=False)

    # Try one retained, two lost at different thresholds and one split object.
    choices = [ids[retained], ids[counts[1] == 0], ids[(counts[1] == 1) & (counts[2] == 0)],
               ids[(counts > 1).any(axis=0)]]
    examples = LABELS or list(dict.fromkeys([g[0] for g in choices if len(g)] + list(ids)))
    if len(set(LABELS)) != len(LABELS) or len(LABELS) > 26:
        raise ValueError("Choose up to 26 distinct labels.")
    rows, panels = [], {}
    for i in examples:
        if i not in ids:
            raise ValueError(f"Unknown baseline label {i}.")
        try:
            image, parts = crop(focus, [m & (baseline == i) for m in masks], CROP_PX)
        except ValueError:
            if LABELS:
                raise
            continue
        values = [group[i-1] for group in children]
        text = [" & ".join(f"{d:.1f}" for d in v) + " µm" if len(v) else "No detection" for v in values]
        panels[i] = chr(97+len(rows))
        rows.append((image, parts, text))
        if not LABELS and len(rows) == 4:
            break
    tracks = pd.DataFrame({"baseline_label": ids, "panel": [panels.get(i, "") for i in ids]})
    for t, group in zip(thresholds, children):
        tracks[f"ecd_um_{t}"] = ["|".join(f"{d:.6f}" for d in v) for v in group]
    tracks.to_csv(RUN / f"{frame}-objects.csv", index=False)
    if rows:
        names = [f"{t:.3f}" for t in thresholds]
        titles = ["Focused image"] + ["Mask at " + s for s in names] + ["Outlines"]
        draw(rows, titles, names, scale, BAR_UM, RUN / f"{frame}-thresholds")
    else:
        print("No baseline object fits the crop. Saved CSVs only.")


if __name__ == "__main__":
    main()
