# PyDataPlotter

A Python-based data visualization and analysis toolkit for NABITA diagnostic device sensor data. This toolkit processes isothermal amplification (LAMP) test results, generates signal plots, and performs step detection analysis.

## Features

- **Database Integration**: Extract and process test data from SQLite databases
- **Multi-format Support**: Process data from SQLite databases, CSV files, and Excel spreadsheets
- **Signal Processing**: Smoothing algorithms and step detection for amplification curves
- **Automated Plotting**: Generate publication-ready plots with signal curves and analysis metrics
- **Remote Data Retrieval**: SSH/SFTP connectivity to retrieve data from embedded devices
- **Batch Processing**: Process multiple test files and generate summary reports
- **Standalone Executables**: Build distributable executables with PyInstaller

## Project Structure

```
dataPlotter_source/
├── Core Plotting Tools
│   ├── db2Plots.py          # Extract data from SQLite DB and generate plots
│   ├── multitestPlotter.py  # Batch plot multiple test results from CSV
│   ├── singletestPlotter.py # Plot individual test results
│   └── sshPlot.py           # Remote data retrieval via SSH and plotting
│
├── Signal Processing
│   ├── plotHelper.py        # Common utilities, smoothing, step detection
│   ├── slidingWin.py        # Sliding window operations
│   └── stepsFilter.py       # Amplification step detection algorithms
│
├── Data Conversion
│   ├── excel_to_csv_converter.py  # Convert Excel files to CSV format
│   └── read_scalling.py           # Signal scaling utilities
│
├── Analysis Tools
│   ├── sensitivity_analysis.py    # Compare sensor sensitivities (v3 vs v4)
│   └── dyeBenchmarking.py         # Dye performance benchmarking
│
├── GUI Components
│   ├── main_GUI.py          # PyQt5 GUI application
│   ├── BITPlotView.ui       # Qt Designer UI file
│   └── BITPlotView_ui.py    # Generated UI Python code
│
├── Build Scripts
│   ├── buildExe.py          # Build BITplotter executable
│   ├── build_usbPlotter.py  # Build USB plotter executable
│   └── build_dbPlotter.py   # Build database plotter executable
│
├── Environment Files
│   ├── env.yml              # Basic conda environment
│   └── buildUsbcPlotter_env.yml  # Full build environment
│
└── Data Directories
    ├── v3/                  # Version 3 test data (CSV)
    ├── v4/                  # Version 4 test data (CSV)
    ├── v3_scaled/           # Scaled v3 data
    ├── Selected raw data/   # Raw Excel test files
    └── dataEval/            # Evaluation notebooks and calibration data
```

## Installation

### Prerequisites

- Python 3.9 or higher
- pip or Conda

### Using pip (Recommended)

```bash
# Create a virtual environment (recommended)
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install all dependencies
pip install -r requirements.txt
```

#### Minimal Installation (CLI tools only)

If you don't need the GUI or build tools:

```bash
pip install numpy matplotlib pandas sqlalchemy paramiko openpyxl
```

### Using Conda

```bash
# Create environment from yaml file
conda env create -f buildUsbcPlotter_env.yml

# Activate environment
conda activate buildUSBcPlotterEnv

# Install additional dependencies not in yaml
pip install openpyxl PyQt5
```

## Usage

### 1. Plot Data from SQLite Database

Process all test runs from a SQLite database file:

```bash
python db2Plots.py <database_file.db>
```

You will be prompted for:
- Device date/serial number (format: YYYY-MM-DD_DeviceSN)
- PD board version (1 or 2, default: 2)
- Signal standardization option (y/N)

Output:
- `plots/` - PNG plot files
- `csvs/` - Exported CSV data files

### 2. Batch Process Multiple Tests

Process multiple test CSV files and generate a summary report:

```bash
python multitestPlotter.py <multitest_csv_file.csv>
```

You will be prompted for:
- NABITA device number (000-999)
- Y-axis min/max values for plots

### 3. Plot Single Test

Plot a single test CSV file:

```bash
python singletestPlotter.py <test_file.csv>
```

### 4. Remote Data Retrieval (SSH)

Retrieve database from a remote NABITA device and generate plots:

```bash
python sshPlot.py
```

Default connection settings:
- Host: 169.254.21.151
- Username: torizon
- Password: torizon1

### 5. Convert Excel to CSV

Convert Excel test data files to CSV format:

```bash
python excel_to_csv_converter.py -i <input_folder> -o <output_folder>
```

### 6. Sensitivity Analysis

Compare v3 and v4 sensor sensitivity ratios:

```bash
python sensitivity_analysis.py
```

Requires `v3/` and `v4/` directories with matching test files.

## Building Executables

### Build BITplotter (multitest plotter)

```bash
python buildExe.py
```

### Build USB-C Plotter (SSH-enabled)

```bash
python build_usbPlotter.py
```

Output: Standalone `.exe` files in the project root directory.

## Signal Processing

### Smoothing Algorithm

The toolkit uses Hanning window convolution for signal smoothing:

```python
from plotHelper import smooth

smoothed_signal = smooth(raw_signal, window_len=10, window='hanning')
```

Supported window types: `flat`, `hanning`, `hamming`, `bartlett`, `blackman`

### Step Detection

Detect amplification steps in LAMP curves:

```python
from plotHelper import stepCalculator

detector = stepCalculator(signal_data, detectConfig=[0.3, 15, 0.84])
steps, diff, cp, width, avgRate, maxDiff = detector.getResults()
```

Parameters:
- `rate_threshold`: Minimum rate to detect step start (default: 0.3)
- `width_LB`: Minimum step width in data points (default: 15)
- `avgRate_LB`: Minimum average rate for valid LAMP step (default: 0.84)

### Output Metrics

Each plot includes:
- **Diffs (mV)**: Voltage difference for each channel
- **Tqs (mins)**: Time to quantification (Cp) for each channel
- **avgRate (C/10sec)**: Average amplification rate

## Data Format

### Input CSV Structure

```csv
SampleId,RunId,Barcode,CreatedDate,OverallResult,Assay.Name,Assay.Version,Comments
<values>

SampleId,RunId,LysisType,LysisReadings
<sample_id>,<run_id>,Time,<time_values...>
<sample_id>,<run_id>,Temp,<temp_values...>

SampleId,RunId,Well,Type,TargetName,Result,VoltageDifference,Readings
<sample_id>,<run_id>,0,Time,,,0,<readings...>
<sample_id>,<run_id>,0,CartTemp,,,0,<readings...>
<sample_id>,<run_id>,1,Target,Ch_1,<result>,<voltage>,<readings...>
...
```

### Database Schema

The SQLite database contains the following tables:
- `Runs` - Test run metadata
- `TargetResults` - Per-channel results
- `Readings` - Time-series sensor readings (PD1-PD5)
- `LysisReadings` - Lysis temperature readings
- `AssayDefinitions` - Assay configuration

## Configuration

### Environment Variables

Edit connection settings in `sshPlot.py` or `main_GUI.py`:

```python
host = '169.254.21.151'
username = 'torizon'
password = 'torizon1'
```

### Sensitivity Ratio

Adjust PD board sensitivity in `db2Plots.py`:

```python
SENSITIVITYRATIO = 1.25  # For PD board version 2
```

## Development

### Running the GUI

```bash
python main_GUI.py
```

### Regenerating UI Code

After modifying `BITPlotView.ui`:

```bash
pyuic5 BITPlotView.ui -o BITPlotView_ui.py
```

## License

This project is proprietary software.

## Contributing

Please contact the repository maintainer for contribution guidelines.
