# LISST-Holo2 processing and particle analysis

This repository contains MATLAB and Python tools for processing LISST-Holo2 holograms and comparing particle measurements from field profiles, water samples and reference beads.

## Where to start

| Task | Files and instructions |
|---|---|
| Run the existing LISST-Holo2 workflow on Windows | [Four adapted scripts](./modified%20script/) and the Windows notes below |
| Plot CTD turbidity and total suspended solids, or compare particle sizes and counts in situ and ex situ | [Field and bottle measurements](./analysis/README.md#field-and-bottle-measurements) |
| Reconstruct holograms with PyOPIA, compare HoloBatch and PyOPIA detections, or test segmentation thresholds | [Hologram analysis](./analysis/README.md#holograms) |

The [analysis guide](./analysis/README.md) lists the inputs, settings and run order for the seven analysis scripts and notebooks. Use a separate data folder for each acquisition. Raw holograms, measurements and HoloBatch exports are stored separately.

## Related repositories and credits

- [Armelle Bouhali — 00_Programs](https://github.com/ArmelleBhl/00_Programs) provides MATLAB scripts for selecting holograms, preparing CSV files and processing HoloBatch outputs.
- [Inès Laury — In-situ imaging of suspended particles in a stratified lake](https://github.com/ines037/In-situ-imaging-of-suspended-particles-in-a-stratified-lake) documents the field processing workflow, including particle size distributions, turbidity peaks and particle morphology.
- The [PyOPIA reconstruction notebook](./analysis/process_holograms_pyopia.ipynb) adapts the workflow of Marc-André Mauron (2026). See the [processing reference and software links](./analysis/README.md#credits).

Moeka Takenouchi adapted these existing scripts and prepared the additional analysis workflow.

## Windows processing notes

The following directory layout and code excerpts apply to the four scripts in [modified script](./modified%20script/). The scripts in [analysis](./analysis/) use their own input folders.

## 1. Required directory structure

Place the Windows scripts in `00_Programs` under the local project directory.

```text
LISST_Holo_hd
├── 00_Programs
├── 01_Raw data
│   └── YYYYMMDD
│       ├── ..._CTDprofile
│       └── ..._measures
├── 03_Processed data
│   ├── Turbidity peaks.csv
│   └── YYYYMMDD
│       ├── Size distributions
│       └── Reconstructed images
└── 04_Data analysis
```

Replace `YYYYMMDD` with the acquisition date, for example `20260915`.

- Select the sampling period on [Datalakes](https://www.datalakes-eawag.ch/datadetail/674) and download the corresponding CTD profile.
- Enter the values read from the CTD profile in `Turbidity peaks.csv` for OMERO/Fiji processing.

## 2. Changes to `PlotSizeDistr.m`

This block creates the required output directories automatically.

```matlab
%% Create required output folders % added by Takenouchi

outputFolders = {
    fullfile(analysisFolder, 'Depth levels')
    fullfile(analysisFolder, ...
        'Number of particules VS Turbidity', 'Mean')
    fullfile(analysisFolder, ...
        'Number of particules VS Turbidity', ...
        'Median', 'Variables')
    fullfile(analysisFolder, ...
        'Number of images per depth level')
    fullfile(analysisFolder, ...
        'Number of particles per image of a depth level')
    fullfile(analysisFolder, ...
        'Size distributions', 'SPMVC mean')
    fullfile(analysisFolder, ...
        'Size distributions', 'SPMVC mean relevant depths')
    fullfile(analysisFolder, ...
        'Size distributions', 'Modes')
    fullfile(analysisFolder, ...
        'Size distributions', 'Modes', 'Variables')
    fullfile(analysisFolder, ...
        'Size distributions', 'Depth ranges for size distr')
};

for i = 1:numel(outputFolders)
    if ~isfolder(outputFolders{i})
        mkdir(outputFolders{i});
    end
end
```

## 3. Changes to `SizeParticle.m`

### 3.1 Turbidity-peak file location

The script reads `03_Processed data/Turbidity peaks.csv`.

```matlab
% Changed by Takenouchi
TPfilename = dir(fullfile( ...
    processeddataFolder, ...
    'Turbidity peaks.csv'));

if isempty(TPfilename)
    error('File "Turbidity peaks.csv" not found.');
end

TPtable = readtable( ...
    fullfile(TPfilename.folder, TPfilename.name), ...
    "VariableNamingRule", "modify");
```

### 3.2 Figure-output directory

The script creates the output directory before exporting the figure.

```matlab
% Added by Takenouchi
outputFolder = fullfile( ...
    analysisFolder, ...
    'Size function of depth', ...
    'noLegend');

if ~isfolder(outputFolder)
    mkdir(outputFolder);
end

outputFile = fullfile( ...
    outputFolder, ...
    strcat(string(seldate,"yyyyMMdd"), ...
    "size_depth.png"));

exportgraphics( ...
    gcf, ...
    outputFile, ...
    'Resolution', 300);
```

When adapting an earlier copy, remove or comment out the duplicate `exportgraphics` command below this section.

## 4. Changes to `Shape_analysis.py`

### 4.1 Project-relative paths

The script derives the project folder from its own location.

```python
# Added by Takenouchi
base_folder = Path(__file__).resolve().parent.parent

root = base_folder / "03_Processed data"

analysis = (
    base_folder
    / "04_Data analysis"
    / "Shape analysis"
)

analysis.mkdir(
    exist_ok=True,
    parents=True
)
```

### 4.2 Acquisition date

Update the acquisition date for each measurement.

```python
# Changed by Takenouchi
dates = ["20260915"]
```

### 4.3 Reading `Turbidity peaks.csv`

The input is a semicolon-separated CSV file.

```python
# Added by Takenouchi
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
```

## 5. Changes to `Plot_particles.py`

### 5.1 Input directories and acquisition date

The paths below use the acquisition date to locate the HoloBatch exports.

```python
# Added by Takenouchi
base_folder = Path(__file__).resolve().parent.parent
date = "20260915"  # Change for each measurement

csv_folder = (
    base_folder
    / "03_Processed data"
    / date
    / "Size distributions"
)

tiff_folder = (
    base_folder
    / "03_Processed data"
    / date
    / "Reconstructed images"
)
```

### 5.2 Figure-output directory

```python
# Changed by Takenouchi
output_folder = (
    base_folder
    / "04_Data analysis"
    / "Result_plot_particles"
)

output_folder.mkdir(
    parents=True,
    exist_ok=True
)

plt.savefig(
    output_folder / f"{date}_ParticlevsDF.png",
    dpi=200
)
```

## 6. For each new acquisition

1. Create the raw-data folder with the CTD profile and hologram measurement directories.
2. Create the corresponding date folder under `03_Processed data`.
3. Add or update the acquisition entry in `Turbidity peaks.csv`.
4. Change `dates` in `Shape_analysis.py`.
5. Change `date` in `Plot_particles.py`.

## Author

Moeka Takenouchi · EPFL, 7 October 2026
