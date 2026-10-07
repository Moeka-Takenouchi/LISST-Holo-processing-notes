
# LISST-Holo Processing Notes 

This document summarizes the directory structure and the script changes needed to run the LISST-Holo processing pipeline on Windows.

The original MATLAB processing pipeline is available at:

<https://github.com/ines037/In-situ-imaging-of-suspended-particles-in-a-stratified-lake>

The changes documented below are the sections marked **`by Takenouchi`** in the modified scripts.

## 1. Required directory structure

Before running the scripts, prepare the project directory as follows:

```text
LISST_Holo_hd
├── 00_Programs
│
├── 01_Raw data
│   └── YYYYMMDD
│       ├── ..._CTDprofile
│       └── ..._measures
│
├── 03_Processed data
│   ├── Turbidity peaks.csv
│   └── YYYYMMDD
│       ├── Size distributions
│       └── Reconstructed images
│
└── 04_Data analysis
```

Replace `YYYYMMDD` with the acquisition date, for example `20260915`.

- `Turbidity peaks.csv` is used for OMERO/Fiji processing.

  - Manually enter the values read from the CTD profile.

- `YYYYMMDD_CTDprofile` is downloaded from [Datalakes](https://www.datalakes-eawag.ch/datadetail/674).

  - Select the time period corresponding to the sampling campaign.
## 2. Changes to `PlotSizeDistr.m`

The following section was added to create the required output directories automatically:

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

The turbidity-peak file is read from:

```text
03_Processed data/Turbidity peaks.csv
```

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

The following section creates the output directory before exporting the figure:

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

Remove or comment out the old duplicate `exportgraphics` command below this section.

## 4. Changes to `Shape_analysis.py`

### 4.1 Windows-independent paths

The original Mac-specific paths were replaced with paths derived from the script location:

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

Update the acquisition date for each new measurement:

```python
# Changed by Takenouchi
dates = ["20260915"]
```

### 4.3 Reading `Turbidity peaks.csv`

The original Excel input was replaced by a semicolon-separated CSV file:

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

The original Mac-specific paths were replaced with project-relative paths:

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

1. Create the raw-data folder with both the `..._CTDprofile` and `..._Measures` directories.
2. Create the corresponding date folder under `03_Processed data`.
3. Add or update the acquisition entry in `Turbidity peaks.csv`.
4. Change `dates` in `Shape_analysis.py`.
5. Change `date` in `Plot_particles.py`.

## Author

Moeka Takenouchi, 7. October 2026
