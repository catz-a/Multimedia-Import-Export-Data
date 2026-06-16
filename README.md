# Import and Export Data

Translates Baselight file paths and frame numbers to their corresponding Xytech `/hpsans/` paths, then exports the results as a CSV with frame ranges collapsed where consecutive.

## Usage

```bash
python import_export_data.py
```

By default the script reads `Baselight_export_fall2025.txt` and `Xytech_fall2025.txt` from the working directory and writes `output.csv`. Override any of these via flags:

```bash
python import_export_data.py --baselight my_baselight.txt --xytech my_xytech.txt --output results.csv
```

### Arguments

| Flag          | Default                         | Description           |
| ------------- | ------------------------------- | --------------------- |
| `--baselight` | `Baselight_export_fall2025.txt` | Baselight export file |
| `--xytech`    | `Xytech_fall2025.txt`           | Xytech locations file |
| `--output`    | `output.csv`                    | Output CSV file       |

## Input Format

**Baselight file** — one path + space-separated frame numbers per line:

```
/baselightfilesystem1/Show/reel1/partA/1920x1080 37 38 39 70 122 123
```

**Xytech file** — any lines containing `/hpsans` are treated as valid locations:

```
/hpsans13/production/Show/reel1/partA/1920x1080
```

## Output Format

CSV with two columns: updated path and frame range.

```
/hpsans13/production/Show/reel1/partA/1920x1080,37-39
/hpsans13/production/Show/reel1/partA/1920x1080,70
/hpsans13/production/Show/reel1/partA/1920x1080,122-123
```

## Running Tests

No third-party dependencies required — stdlib only.

```bash
python -m unittest test_import_export_data.py -v
```

## Author

Alfredo Catzin
