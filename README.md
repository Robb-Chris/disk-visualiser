# Disk Visualiser 🖴

Interactive disk usage visualiser with Sankey chart. Scan your drives and explore folder sizes at any depth.

## Preview

### Drive Summary Dashboard
![Drive Summary Dashboard](assets/dashboard.png)

### Interactive Sankey Chart
![Interactive Sankey Chart](assets/sankey.png)

## Quick Start

### 1. Scan your drives

```bash
python scan.py
```

This auto-detects all drives (C:, D:, etc.), scans 8 levels deep, and outputs `scan_data.json`.

### 2. View the results

The scanner auto-opens `index.html` in your default browser. If it doesn't, just open the file manually.

## CLI Options

```bash
python scan.py                     # scan all drives, 8 levels deep
python scan.py --drive C           # scan only C:
python scan.py --drive D --depth 5 # scan D: up to 5 levels
python scan.py --no-open           # don't auto-open browser
```

## Features

- **Summary Dashboard** — Overview of all drives with animated ring charts showing usage
- **Sankey Chart** — Interactive flow diagram showing folder hierarchy and relative sizes
- **Depth Slider** — Control how many folder levels the Sankey displays (1–8)
- **Zoom Control** — Scale the Sankey chart vertically & horizontally (100%–500%) for crystal-clear readability at high folder depths
- **Drive Selector** — Switch between drives via dropdown
- **Dark/Light Theme** — Toggle with the button in the top bar
- **Tooltips** — Hover over any node or link for size details and percentage

## Requirements

- **Python 3.6+** (standard library only, no pip installs needed)
- A modern web browser (Chrome, Edge, Firefox)

## How It Works

1. `scan.py` uses `os.scandir()` to recursively walk each drive's directory tree
2. It collects cumulative folder sizes and builds a nested JSON tree
3. `index.html` loads the JSON and renders it using D3.js + d3-sankey
4. The depth slider dynamically rebuilds the Sankey at your chosen depth
