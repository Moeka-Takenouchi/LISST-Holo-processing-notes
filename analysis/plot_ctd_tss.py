"""Plot paired CTD profiles and filter measurements in the same order."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RUN = Path("run")
CTD = RUN / "ctd.csv"
FILTERS = RUN / "filters.xlsx"
# One label and list of filter IDs per CTD column pair, from left to right.
GROUPS = [("Profile A", [1, 2]), ("Profile B", [3, 4])]
COLORS = ["black", "#e6194b", "#3cb44b", "#d4ad00", "#4363d8"]


def main():
    data = pd.read_csv(CTD, na_values=["undefined"]).apply(pd.to_numeric, errors="coerce")
    if not GROUPS or data.shape[1] != 2 * len(GROUPS):
        raise ValueError("Specify one group per turbidity/depth column pair.")

    # Depth, water volume, filter ID, initial mass and final mass.
    f = pd.read_excel(FILTERS, header=None, usecols="B,C,D,F,I")
    f.columns = ["depth", "litres", "id", "before", "after"]
    f = f.apply(pd.to_numeric, errors="coerce").dropna()
    ids = [key for _, keys in GROUPS for key in keys]
    f = f[f.id.isin(ids)].copy()
    if len(set(ids)) != len(ids) or f.id.duplicated().any() or set(ids) != set(f.id):
        raise ValueError("Each requested filter ID needs exactly one complete measurement.")
    if (f.litres <= 0).any() or (f.depth < 0).any():
        raise ValueError("Check sample volumes and depths.")
    f["tss"] = (f.after - f.before) / f.litres

    fig, (a, b) = plt.subplots(1, 2, sharey=True, figsize=(8, 5), layout="constrained")
    for i, (label, keys) in enumerate(GROUPS):
        color = COLORS[i % len(COLORS)]
        pair = data.iloc[:, 2*i:2*i+2].dropna().copy()
        pair.columns = ["ftu", "depth"]
        pair = pair[pair.depth >= 0]
        if pair.empty or not keys:
            raise ValueError(f"Missing profile or filter IDs for {label}")
        profile = pair.groupby(np.floor(pair.depth)).median()
        samples = f[f.id.isin(keys)].sort_values("depth")
        a.plot(profile.ftu, profile.depth, color=color, label=label)
        b.plot(samples.tss, samples.depth, "o-", color=color, label=label)
        f.loc[samples.index, "profile"] = label

    a.set(xlabel="Turbidity (FTU)", ylabel="Depth (m)")
    b.set_xlabel("Total suspended solids (mg/L)")
    a.set_ylim(bottom=0)
    a.invert_yaxis()
    for ax, name in zip((a, b), ("(a)", "(b)")):
        ax.set_title(name, loc="left")
        ax.grid(alpha=0.2)
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(handles[::-1], labels[::-1], loc="best")
    f.rename(columns={"depth": "depth_m", "tss": "tss_mg_L"}).to_csv(RUN / "tss.csv", index=False)
    for ext in ("png", "pdf"):
        fig.savefig(RUN / f"ctd_tss.{ext}", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
