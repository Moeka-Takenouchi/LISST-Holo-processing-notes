"""Display matched masks at the same pixel scale."""
from pathlib import Path
import json

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from PIL import Image
from scipy.spatial.distance import cdist
from skimage.measure import label, regionprops_table

RUN = Path("run")
EXAMPLES = []  # Optional list of (run folder, image ID, one-based pstat row).
CROP_PX = 40
BAR_UM = 50


def crop(image, masks, side):
    """Use one square for all masks without cutting the target."""
    y, x = np.nonzero(np.logical_or.reduce(masks))
    centre = np.array([y.min() + y.max(), x.min() + x.max()]) / 2
    start = np.rint(centre - (side - 1) / 2).astype(int)
    top, left = np.clip(start, 0, np.array(image.shape) - side)
    if (side > min(image.shape) or y.min() <= top or y.max() >= top + side - 1
            or x.min() <= left or x.max() >= left + side - 1):
        raise ValueError("Check crop size or choose an object away from the edge.")
    roi = np.s_[top:top+side, left:left+side]
    return image[roi].copy(), [m[roi].copy() for m in masks]


def draw(rows, titles, names, scale, bar, path):
    """Draw an image, binary masks and colour-coded boundaries for each row."""
    colors = ["#0072B2", "#D55E00", "#008560"][:len(names)]
    n, m = len(rows), len(titles)
    fig, axes = plt.subplots(n, m, squeeze=False, figsize=(m*2.1+0.5, n*2.1+0.9))
    fig.subplots_adjust(left=0.065, right=0.99, top=1-0.4/fig.get_figheight(),
                        bottom=0.5/fig.get_figheight(), wspace=0.05, hspace=0.06)
    for ax, title in zip(axes[0], titles):
        ax.set_title(title, fontsize=11)
    for i, (image, masks, values) in enumerate(rows):
        row = axes[i]
        for ax in row:
            ax.set(xticks=[], yticks=[])
            for spine in ax.spines.values():
                spine.set_color("#cdd3d8")
        for ax in (row[0], row[-1]):
            ax.imshow(image, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
        row[0].text(-0.08, 0.5, f"({chr(97+i)})", transform=row[0].transAxes,
                    ha="right", va="center", fontsize=13)
        length = bar / (scale * image.shape[1])
        if not 0 < length < 0.9:
            raise ValueError("Choose a shorter positive scale bar.")
        row[0].plot([0.06, 0.06+length], [0.08]*2, transform=row[0].transAxes,
                    color="black", lw=2.5, solid_capstyle="butt")
        for ax, mask, text, color in zip(row[1:-1], masks, values, colors):
            ax.imshow(mask, cmap="gray", vmin=0, vmax=1, interpolation="nearest")
            ax.text(0.5, 0.04, text, transform=ax.transAxes, color="white", ha="center",
                    fontsize=9, bbox=dict(color="black", pad=0.2))
            if mask.any():
                row[-1].contour(mask, levels=[0.5], colors=[color], linewidths=1.3)
    handles = [Line2D([], [], color=c, lw=2.4) for c in colors + ["black"]]
    fig.legend(handles, names + [f"{bar:g} µm scale bar"], loc="lower center",
               ncol=len(handles), frameon=False)
    for ext in ("png", "pdf"):
        fig.savefig(path.with_suffix("." + ext), dpi=300, bbox_inches="tight")
    plt.close(fig)


def centres(labels):
    props = regionprops_table(labels, properties=("centroid",))
    return np.column_stack((props["centroid-1"], props["centroid-0"]))


def load_frame(folder, frame, threshold):
    hb = folder / "holobatch"
    table = pd.read_csv(hb / f"{frame}-pstat.csv")
    xy = np.array([s.split() for s in table.Centroid], dtype=float)
    mon = np.asarray(Image.open(hb / f"{frame}-mon.tiff").convert("L"))
    dep = np.asarray(Image.open(hb / f"{frame}-dep.tiff").convert("RGB")).any(axis=2)
    seg = np.asarray(Image.open(folder / "pyopia" / str(threshold) / f"{frame}-segmentation.tiff"))
    h, w = seg.shape
    if mon.shape != dep.shape or mon.shape not in [(h, w), (h+30, w)]:
        raise ValueError(f"{frame}: check image sizes and the HoloBatch footer.")
    hb_labels = label(dep[:h], connectivity=2)
    py_labels = label(seg > 0, connectivity=2)
    # Infer the offset between pstat coordinates and depth-map pixels.
    hb_xy = centres(hb_labels)
    nearest = cdist(xy - 1, hb_xy).argmin(axis=1)
    offset = np.rint(np.median(xy - hb_xy[nearest], axis=0))
    return mon[:h], hb_labels, py_labels, cdist(xy-offset, hb_xy), cdist(xy-offset, centres(py_labels))


def example(data, pair, scale):
    mon, hb, py, distance, cross = data
    i, j = pair.hb_row_1based - 1, pair.py_label - 1
    near = cross <= pair.radius_px
    if not near[i, j] or near[i].sum() != 1 or near[:, j].sum() != 1:
        raise ValueError("Ambiguous match on the image grid.")
    k = distance[i].argmin()
    masks = [hb == k+1, py == j+1]
    ecd = [2 * scale * np.sqrt(m.sum()/np.pi) for m in masks]
    if distance[i, k] > 0.01 or not np.allclose(ecd, [pair.hb_ecd_um, pair.py_ecd_um], atol=0.01):
        raise ValueError("The image components disagree with the measured particle.")
    image, masks = crop(mon, masks, CROP_PX)
    return image, masks, [f"ECD {d:.1f} µm" for d in ecd]


def candidates():
    def read(folder):
        return pd.read_csv(folder / "candidate_pairs.csv", dtype={"image": str})

    if EXAMPLES:
        for folder, frame, row in EXAMPLES:
            table = read(Path(folder))
            hit = table[(table.image == frame) & (table.hb_row_1based == row)]
            if len(hit) != 1:
                raise ValueError(f"Check image {frame} and pstat row {row}.")
            yield Path(folder), next(hit.itertuples(index=False))
    else:
        for pair in read(RUN).itertuples(index=False):
            yield RUN, pair


def main():
    rows, selected, current, scale = [], [], None, None
    for folder, pair in candidates():
        if (folder, pair.image) != current:
            current = folder, pair.image
            settings = json.loads((folder / "pyopia/settings.json").read_text(encoding="utf-8"))
            if scale is not None and settings["pixel_um"] != scale:
                raise ValueError("Use runs with the same pixel size in one figure.")
            scale = settings["pixel_um"]
            data = load_frame(folder, pair.image, settings["thresholds"][0])
        try:
            rows.append(example(data, pair, scale))
        except ValueError:
            if EXAMPLES:
                raise
            continue
        selected.append(dict(panel=chr(96+len(rows)), folder=str(folder), **pair._asdict()))
        if not EXAMPLES and len(rows) == 4:
            break
    if not 1 <= len(rows) <= 26:
        raise ValueError("Choose 1 to 26 verified pairs. Check matching and CROP_PX.")
    titles = ["HoloBatch image", "HoloBatch mask", "PyOPIA mask", "Both outlines"]
    draw(rows, titles, ["HoloBatch", "PyOPIA"], scale, BAR_UM, RUN / "matched_masks")
    pd.DataFrame(selected).to_csv(RUN / "matched_masks.csv", index=False)


if __name__ == "__main__":
    main()
