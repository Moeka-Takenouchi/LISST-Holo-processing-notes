# LISST-Holo2 particle analysis

Keep the seven files together and run them from this directory. Set `RUN` in Python or `folder` in MATLAB to a writable data folder. The default is `run/`. Use a separate folder per acquisition. Change the inputs for each acquisition.

## Setup

Use MATLAB with `tiledlayout` and `exportgraphics`. For the Python workflow, run these commands in a Python 3.12 environment.

```sh
python -m pip install "pyopia==2.19.0" "openpyxl>=3.1" jupyterlab
python -m jupyter lab
```

Run notebooks from top to bottom. Supply your own data and HoloBatch exports.

## Field and bottle measurements

### 1. [`plot_ctd_tss.py`](plot_ctd_tss.py) 

- `ctd.csv` has one header row and repeated pairs of turbidity (FTU) and depth (m) columns.
- `filters.xlsx` uses the first sheet. Columns B, C, D, F and I contain depth (m), filtered volume (L), numeric filter ID, initial mass (mg) and final mass (mg).
- Replace `GROUPS` with one label and list of filter IDs per column pair, from left to right.

Run `python plot_ctd_tss.py` for the profiles and `tss.csv`. Turbidity is summarised by 1 m depth intervals. TSS is mass gain divided by filtered volume.

### 2. [`compare_field_bottle_sizes.m`](compare_field_bottle_sizes.m) 

Set `fieldFile` and `bottleFile` to two HoloBatch `*_All.csv` exports. The script uses the following **column numbers** in both CSVs. MATLAB counts columns from 1. Check the positions against the header or export layout before running.

| MATLAB column | Excel column | HoloBatch field | Meaning for each image |
|---|---|---|---|
| 8 | H | Depth | Recorded depth (m) |
| 17 | Q | Deployment ID | Deployment number |
| 18 | R | Image Number | Original image number within the deployment |
| 19 | S | Number of Particles | Number of detections |
| 25 | Y | Total Volume | Total particle volume concentration (µL/L) |
| 26 onward | Z onward | Size Distribution | Particle volume concentration in each diameter class (µL/L) |


**Selecting image rows**

Replace `ranges` with one row per sample.
For example:

[10 1 20 31 60]

This compares the first 20 in situ images with ex situ
images 31–60 at a sampling depth of 10 m.

Image indexing starts at 1 for each CSV file after
automatically removing the header and size-class metadata.
Use sequential image indices rather than the original
hologram numbers.

### 3. [`compare_mean_particle_counts.m`](compare_mean_particle_counts.m) 
Run after step 2. It reuses `selected_images.csv` to produce `mean_counts.csv` and a chart. Means include zeros and exclude missing, negative or non-integer counts.

## Holograms

### 4. [`process_holograms_pyopia.ipynb`](process_holograms_pyopia.ipynb) 

Place one continuous PGM sequence in `raw/` under the data folder. Check filename order, pixel size, background length, focus, minimum area and thresholds. By default the first 10 frames initialise the background. The notebook creates a new `pyopia/` folder. All masks use the same focused image. Only the first threshold generates STATS.

**Using existing masks**  You can skip reconstruction. Place binary masks in `pyopia/<threshold>/<image>-segmentation.tiff` and focused previews in `pyopia/<image>-focussed.tiff`. Supply `pyopia/settings.json` with the actual scale and thresholds, for example `{"pixel_um":4.4,"thresholds":[0.99,0.985,0.98]}`. Use folder names `0.99`, `0.985` and `0.98` for these values.

### 5. [`compare_holobatch_pyopia.ipynb`](compare_holobatch_pyopia.ipynb) 

Place matching HoloBatch `<image>-pstat.csv` files in `holobatch/`. Set `RADIUS_PX` and optionally `REFERENCE_UM`. The notebook checks mask diameters against `particles-STATS.nc`. It saves summaries, plots and `candidate_pairs.csv`.

### 6. [`compare_particle_masks.py`](compare_particle_masks.py) 

Add `<image>-mon.tiff` and `<image>-dep.tiff` to `holobatch/`. Run `python compare_particle_masks.py` after step 5. Leave `EXAMPLES` empty for automatic selection or use entries like `[(RUN, "001-0001", 3)]`. The number is the one-based pstat data row, excluding the header. `matched_masks.csv` identifies each panel.

### 7. [`compare_segmentation_thresholds.py`](compare_segmentation_thresholds.py) 

Run `python compare_segmentation_thresholds.py` after step 4 with three decreasing thresholds. Keep `compare_particle_masks.py` in the same directory for its plotting functions. Choose `LABELS` from the objects CSV. Blank diameters indicate loss and `|` separates split diameters. The retained median includes only objects with one component at all three thresholds.


## Credits

The reconstruction workflow adapts Marc-André Mauron’s PyOPIA notebook. For the processing method and parameter ranges, see Mauron, M.-A. (2026), *Macrofloc morphology along the Rhône–LéXPLORE transect*, EPFL

[PyOPIA documentation](https://pyopia.readthedocs.io/en/latest/intro.html) · [PyOPIA source code](https://github.com/SINTEF/pyopia)
