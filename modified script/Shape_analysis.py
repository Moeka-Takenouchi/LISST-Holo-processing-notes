import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import seaborn as sns

from scipy.stats import binned_statistic


# =====================================================
# PARAMÈTRES
# =====================================================

# root = Path("/Volumes/LISST_Holo_hd") / "03_Processed data"

# analysis = Path(
#     "/Users/ines/Documents/EPFL/MA4/LIMNC/Shape/Shape analysis"
# )

# analysis.mkdir(
#     exist_ok=True,
#     parents=True
# )

## added 7/10/2026 by Takenouchi
# LISST_Holo_hd folder
base_folder = Path(__file__).resolve().parent.parent

# Input folder
root = base_folder / "03_Processed data"

# Output folder
analysis = base_folder / "04_Data analysis" / "Shape analysis"

analysis.mkdir(
    exist_ok=True,
    parents=True
)

## changed 7/10/2026 by Takenouchi
dates = ["20260915"]

# =====================================================
# TURBIDITY PEAK TABLE
# =====================================================


# tp_table = pd.read_excel(
#     root.parent / "Armelle" / "Turbidity peaks.xlsx"
# )

##added 8/10/2026 by Takenouchi
tp_table = pd.read_csv(
    root / "Turbidity peaks.csv",
    sep=";",
    encoding="utf-8-sig"
)

tp_table.columns = tp_table.columns.str.strip()

tp_table["AcquisitionDate"] = (
    tp_table["AcquisitionDate"]
    .astype(str)
    .str.strip()
)


# =====================================================
# FUNCTIONS
# =====================================================


def compute_df(df):

    P = df["Perimeter"].values
    A = df["Area"].values

    P = np.where(P <= 0, np.nan, P)
    A = np.where(A <= 0, np.nan, A)

    with np.errstate(
        divide="ignore",
        invalid="ignore"
    ):

        DF = (
            2*np.log(P)
            /
            np.log(A)
        )

    return DF



def assign_layers(df, upperTP, lowerTP):

    d = df["Depth_m_"].values

    layer = np.full(
        len(df),
        "undefined",
        dtype=object
    )


    layer[d <= 10] = "epilimnion"

    layer[
        (d >= upperTP)
        &
        (d <= lowerTP)
    ] = "turbidity_peak"


    layer[
        (d >= lowerTP)
        &
        (d < lowerTP+10)
    ] = "below_tp"


    layer[d >= 60] = "hypolimnion"


    df["Layer"] = layer

    return df




# =====================================================
# EXTRACTION PARTICULES
# =====================================================


all_particles = []


for date in dates:

    date_str = str(date)

    folder = (
        root /
        date_str /
        "Size distributions"
    )


    files = sorted(
        folder.glob("*pstat*.csv")
    )


    print(
        date_str,
        "files:",
        len(files)
    )


    tp_row = tp_table[
        tp_table["AcquisitionDate"]
        ==
        date_str
    ]


    if len(tp_row)==0:
        continue


    upperTP = tp_row[
        "Shallowest bound TP depth range [m]"
    ].values[0]


    lowerTP = tp_row[
        "Deepest bound TP depth range [m]"
    ].values[0]



    for f in files:

        df = pd.read_csv(f)


        if len(df)==0:
            continue


        df["DF"] = compute_df(df)

        df = assign_layers(
            df,
            upperTP,
            lowerTP
        )


        df["Date"] = date_str


        all_particles.append(
            df[
                [
                "DF",
                "Area",
                "EquivDiameter",
                "Depth_m_",
                "Layer",
                "Date"
                ]
            ]
        )



particles = pd.concat(
    all_particles,
    ignore_index=True
)



print(
    "TOTAL PARTICLES:",
    len(particles)
)




# =====================================================
# STATISTIQUES
# =====================================================


stats = (
    particles
    .groupby(
        ["Date","Layer"]
    )["DF"]
    .agg(
        n="count",
        mean="mean",
        median="median",
        std="std"
    )
    .reset_index()
)


stats.to_csv(
    analysis/"DF_statistics.csv",
    index=False
)





# =====================================================
# BOXPLOT PAR COUCHE
# =====================================================


layers = [
    "epilimnion",
    "turbidity_peak",
    "below_tp",
    "hypolimnion"
]


plt.figure(
    figsize=(10,6)
)


sns.boxplot(
    data=particles,
    x="Layer",
    y="DF",
    order=layers
)


plt.xticks(
    rotation=30,
    fontsize=14
)

plt.ylabel(
    "Fractal Dimension DF",
    fontsize=16
)

plt.title(
    "DF distribution by water column layer",
    fontsize=18
)


plt.tick_params(
    labelsize=14
)


plt.tight_layout()


plt.savefig(
    analysis/"DF_boxplot_layers.png",
    dpi=400
)

plt.show()




# =====================================================
# BOXPLOT COUCHE + DATE
# =====================================================


plt.figure(
    figsize=(12,6)
)


sns.boxplot(
    data=particles,
    x="Layer",
    y="DF",
    hue="Date",
    order=layers
)


plt.xticks(
    rotation=30,
    fontsize=14
)


plt.ylabel(
    "Fractal Dimension DF",
    fontsize=16
)


plt.title(
    "DF variability by layer and date",
    fontsize=18
)


plt.legend(
    fontsize=13
)


plt.tick_params(
    labelsize=14
)


plt.tight_layout()


plt.savefig(
    analysis/"DF_boxplot_layers_dates.png",
    dpi=400
)


plt.show()




# =====================================================
# HISTOGRAMMES SUPERPOSES PAR COUCHE
# moyenne + médiane
# =====================================================


for date in particles["Date"].unique():


    fig, ax = plt.subplots(
        figsize=(10,6)
    )


    for layer in layers:


        sub = particles[
            (particles["Date"]==date)
            &
            (particles["Layer"]==layer)
        ]["DF"].dropna()


        if len(sub)<10:
            continue


        ax.hist(
            sub,
            bins=50,
            alpha=0.35,
            label=layer
        )


        ax.axvline(
            sub.mean(),
            linestyle="--",
            linewidth=2,
            label=f"{layer} mean"
        )


        ax.axvline(
            sub.median(),
            linestyle=":",
            linewidth=2,
            label=f"{layer} median"
        )



    ax.set_title(
        f"DF distribution by layer - {date}",
        fontsize=18
    )


    ax.set_xlabel(
        "Fractal Dimension DF",
        fontsize=16
    )


    ax.set_ylabel(
        "Count",
        fontsize=16
    )


    ax.legend(
        fontsize=10
    )


    ax.tick_params(
        labelsize=14
    )


    ax.grid(alpha=0.3)


    plt.tight_layout()


    plt.savefig(
        analysis /
        f"DF_hist_overlay_{date}.png",
        dpi=400
    )


    plt.close()





# =====================================================
# HISTOGRAMME GLOBAL PAR DATE
# =====================================================


for date in particles["Date"].unique():


    sub = particles[
        particles["Date"]==date
    ]["DF"].dropna()


    fig, ax = plt.subplots(
        figsize=(9,6)
    )


    ax.hist(
        sub,
        bins=60,
        alpha=0.75,
        label="All particles"
    )


    ax.axvline(
        sub.mean(),
        color="red",
        linestyle="--",
        linewidth=2,
        label=f"Mean={sub.mean():.3f}"
    )


    ax.axvline(
        sub.median(),
        color="black",
        linestyle=":",
        linewidth=2,
        label=f"Median={sub.median():.3f}"
    )



    ax.set_title(
        f"Global DF distribution - {date}",
        fontsize=18
    )


    ax.set_xlabel(
        "Fractal Dimension DF",
        fontsize=16
    )


    ax.set_ylabel(
        "Count",
        fontsize=16
    )


    ax.legend(
        fontsize=13
    )


    ax.tick_params(
        labelsize=14
    )


    ax.grid(alpha=0.3)


    plt.tight_layout()


    plt.savefig(
        analysis /
        f"DF_hist_global_{date}.png",
        dpi=400
    )


    plt.close()




# =====================================================
# HISTOGRAMMES INDIVIDUELS PAR COUCHE
# =====================================================


for date in particles["Date"].unique():


    fig, axes = plt.subplots(
        1,
        len(layers),
        figsize=(22,5),
        sharey=True
    )



    for ax, layer in zip(axes,layers):


        sub = particles[
            (particles["Date"]==date)
            &
            (particles["Layer"]==layer)
        ]["DF"].dropna()



        ax.hist(
            sub,
            bins=60,
            alpha=0.8
        )


        ax.axvline(
            sub.mean(),
            color="red",
            linestyle="--",
            linewidth=2,
            label=f"Mean {sub.mean():.2f}"
        )


        ax.axvline(
            sub.median(),
            color="black",
            linestyle=":",
            linewidth=2,
            label=f"Median {sub.median():.2f}"
        )


        ax.set_title(
            layer,
            fontsize=15
        )


        ax.set_xlabel(
            "DF",
            fontsize=14
        )


        ax.legend(
            fontsize=9
        )


        ax.tick_params(
            labelsize=12
        )


        ax.grid(alpha=0.3)



    axes[0].set_ylabel(
        "Count",
        fontsize=15
    )


    plt.suptitle(
        f"Fractal dimension distribution — {date}",
        fontsize=18
    )


    plt.tight_layout()


    plt.savefig(
        analysis /
        f"DF_hist_layers_{date}.png",
        dpi=400
    )


    plt.close()

# ==========================================================
# FIGURE 8 STYLE PITON (2024)
# DF vs ECD density plot
# ==========================================================

import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import binned_statistic_2d


layers = [
    "epilimnion",
    "turbidity_peak",
    "below_tp",
    "hypolimnion",
]


titles = [
    "Epilimnion",
    "Turbidity peak",
    "Below TP",
    "Hypolimnion",
]


# ===============================
# FIGURE
# ===============================

fig, axes = plt.subplots(
    1,
    4,
    figsize=(20,6),
    sharex=True,
    sharey=True,
    constrained_layout=True
)


# -------------------------------
# BINS
# -------------------------------

ECD_bins = np.linspace(20,300,15)

DF_bins = np.linspace(
    1.25,
    1.60,
    25
)


vmin = -1
vmax = 3


for ax, layer, title in zip(axes, layers, titles):

    sub = particles[
        (particles["Layer"] == layer)
        &
        np.isfinite(particles["DF"])
        &
        np.isfinite(particles["EquivDiameter"])
    ]


    print(layer, len(sub))


    if len(sub) < 20:
        ax.set_title(
            title,
            fontsize=16,
            #fontweight="bold"
        )
        continue


    # =====================================
    # HISTOGRAMME 2D
    # =====================================

    H, xedges, yedges = np.histogram2d(
        sub["EquivDiameter"],
        sub["DF"],
        bins=[
            ECD_bins,
            DF_bins
        ]
    )


    H = np.where(
        H == 0,
        np.nan,
        H
    )

    Hlog = np.log10(H)


    # =====================================
    # DENSITY PLOT
    # =====================================

    pcm = ax.pcolormesh(
        xedges,
        yedges,
        Hlog.T,
        cmap="viridis",
        shading="auto",
        vmin=vmin,
        vmax=vmax
    )


    # =====================================
    # MOYENNE ± SD
    # =====================================

    mean, _, _ = binned_statistic(
        sub["EquivDiameter"],
        sub["DF"],
        statistic="mean",
        bins=ECD_bins
    )


    std, _, _ = binned_statistic(
        sub["EquivDiameter"],
        sub["DF"],
        statistic="std",
        bins=ECD_bins
    )


    count, _, _ = binned_statistic(
        sub["EquivDiameter"],
        sub["DF"],
        statistic="count",
        bins=ECD_bins
    )


    centers = (
    ECD_bins[:-1]
    + ECD_bins[1:]
    ) / 2


    mask = count >= 20


    ax.errorbar(
        centers[mask],
        mean[mask],
        yerr=std[mask],
        fmt="o",
        color="black",
        markersize=5,
        linewidth=1.5,
        capsize=3
    )


    # =====================================
    # AXES STYLE
    # =====================================

    ax.set_xlim(
        20,
        300
    )

    ax.set_ylim(
        1.25,
        1.60
    )


    ax.set_title(
        title,
        fontsize=16,
        #fontweight="bold"
    )


    ax.grid(
        alpha=0.25
    )


    # ticks en gras
    ax.tick_params(
        axis="both",
        which="major",
        labelsize=13,
        width=1.5
    )


    #for label in ax.get_xticklabels() + ax.get_yticklabels():
    #    label.set_fontweight("bold")



# ===============================
# LABELS
# ===============================

axes[0].set_ylabel(
    "Fractal Dimension DF",
    fontsize=16,
    #fontweight="bold"
)


for ax in axes:

    ax.set_xlabel(
        "ECD (µm)",
        fontsize=16,
        #fontweight="bold"
    )



# ===============================
# COLORBAR
# ===============================

cbar = fig.colorbar(
    pcm,
    ax=axes,
    location="right",
    shrink=0.8,
    pad=0.03
)


cbar.set_label(
    "Number of particles",
    fontsize=15,
    #fontweight="bold"
)


cbar.set_ticks(
    [-1,0,1,2,3]
)

cbar.set_ticklabels(
    [
        "0.1",
        "1",
        "10",
        "100",
        "1000"
    ]
)


cbar.ax.tick_params(
    labelsize=13,
    width=1.5
)


#for label in cbar.ax.get_yticklabels():
#    label.set_fontweight("bold")



# ===============================
# TITLE
# ===============================

plt.suptitle(
    "Particle morphology as a function of size",
    fontsize=18,
    #fontweight="bold"
)



# ===============================
# SAVE
# ===============================

plt.savefig(
    analysis/"hist2D_DF_vs_ECD.png",
    dpi=400,
    bbox_inches="tight"
)


plt.show()

# ==========================================================
# FIGURE 2 : DF3D vs ECD density plot par couche
# DF3D = -1.628 * DF + 4.6
# ==========================================================

# Calcul du DF3D
particles["DF3D"] = -1.628 * particles["DF"] + 4.6

layers = [
    "epilimnion",
    "turbidity_peak",
    "below_tp",
    "hypolimnion",
]

titles = [
    "Epilimnion",
    "Turbidity peak",
    "Below TP",
    "Hypolimnion",
]

# ===============================
# FIGURE
# ===============================

fig, axes = plt.subplots(
    1, 4,
    figsize=(20, 6),
    sharex=True,
    sharey=True,
    constrained_layout=True
)

# -------------------------------
# BINS
# -------------------------------

ECD_bins = np.linspace(20, 300, 15)

# Les valeurs de DF3D sont en général autour de 2.0 à 2.6
DF3D_bins = np.linspace(1.95, 2.60, 25)

vmin = -1
vmax = 3

for ax, layer, title in zip(axes, layers, titles):

    sub = particles[
        (particles["Layer"] == layer)
        & np.isfinite(particles["DF3D"])
        & np.isfinite(particles["EquivDiameter"])
    ]

    print(layer, len(sub))

    if len(sub) < 20:
        ax.set_title(title, fontsize=16)
        continue

    # =====================================
    # HISTOGRAMME 2D
    # =====================================

    H, xedges, yedges = np.histogram2d(
        sub["EquivDiameter"],
        sub["DF3D"],
        bins=[
            ECD_bins,
            DF3D_bins
        ]
    )

    H = np.where(H == 0, np.nan, H)
    Hlog = np.log10(H)

    # =====================================
    # DENSITY PLOT
    # =====================================

    pcm = ax.pcolormesh(
        xedges,
        yedges,
        Hlog.T,
        cmap="viridis",
        shading="auto",
        vmin=vmin,
        vmax=vmax
    )

    # =====================================
    # MOYENNE ± SD
    # =====================================

    mean, _, _ = binned_statistic(
        sub["EquivDiameter"],
        sub["DF3D"],
        statistic="mean",
        bins=ECD_bins
    )

    std, _, _ = binned_statistic(
        sub["EquivDiameter"],
        sub["DF3D"],
        statistic="std",
        bins=ECD_bins
    )

    count, _, _ = binned_statistic(
        sub["EquivDiameter"],
        sub["DF3D"],
        statistic="count",
        bins=ECD_bins
    )

    centers = (ECD_bins[:-1] + ECD_bins[1:]) / 2
    mask = count >= 20

    ax.errorbar(
        centers[mask],
        mean[mask],
        yerr=std[mask],
        fmt="o",
        color="black",
        markersize=5,
        linewidth=1.5,
        capsize=3
    )

    # =====================================
    # AXES STYLE
    # =====================================

    ax.set_xlim(20, 300)
    ax.set_ylim(1.95, 2.60)

    ax.set_title(title, fontsize=16)
    ax.grid(alpha=0.25)

    ax.tick_params(
        axis="both",
        which="major",
        labelsize=13,
        width=1.5
    )

# ===============================
# LABELS
# ===============================

axes[0].set_ylabel(
    "Fractal Dimension DF3D",
    fontsize=16
)

for ax in axes:
    ax.set_xlabel(
        "ECD (µm)",
        fontsize=16
    )

# ===============================
# COLORBAR
# ===============================

cbar = fig.colorbar(
    pcm,
    ax=axes,
    location="right",
    shrink=0.8,
    pad=0.03
)

cbar.set_label(
    "Number of particles",
    fontsize=15
)

cbar.set_ticks([-1, 0, 1, 2, 3])
cbar.set_ticklabels(["0.1", "1", "10", "100", "1000"])

cbar.ax.tick_params(
    labelsize=13,
    width=1.5
)

# ===============================
# TITLE
# ===============================

plt.suptitle(
    "Particle morphology as a function of size (DF3D)",
    fontsize=18
)

# ===============================
# SAVE
# ===============================

plt.savefig(
    analysis / "hist2D_DF3D_vs_ECD.png",
    dpi=400,
    bbox_inches="tight"
)

plt.show()
