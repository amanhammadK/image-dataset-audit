# image-dataset-audit (`img-audit`)

Zero-dependency pure-Python binary image dataset auditor. Parses PNG, JPEG, WebP, GIF, and BMP headers directly from disk without decoding pixel buffers (no Pillow, OpenCV, or native extensions required), inspecting image directories at thousands of files per second.

## What It Checks

- **Corrupt and truncated files**: validates PNG `IHDR` CRC32 and `IEND` terminator, JPEG `SOF0`/`SOF2` markers and `EOI` (`0xFFD9`), WebP RIFF lengths and `VP8`/`VP8L`/`VP8X` headers, GIF87a/GIF89a logical screen descriptors and `0x3B` trailers, and BMP `BITMAPCOREHEADER`/`BITMAPINFOHEADER` sizes.
- **Extension / magic-byte mismatches**: detects files whose extension disagrees with leading binary signatures (for example, a PNG saved as `.jpg`).
- **EXIF and GPS IFD privacy leaks**: parses little-endian (`II`) and big-endian (`MM`) TIFF structures inside JPEG `APP1`, PNG `eXIf`, and WebP `EXIF` chunks, detecting `GPSInfo` IFD (`0x8825`) pointers and decoding embedded latitude/longitude coordinates.
- **Exact SHA-256 duplicates and cross-split leakage**: groups identical files using a two-phase size-prefilter + streaming SHA-256 pass and flags duplicates crossing inferred `train`, `val`, and `test` splits.
- **Resolution and aspect-ratio outliers**: flags tiny images, oversized images, and extreme aspect ratios (`max(w/h, h/w)`).
- **Structured dataset health cards**: emits terminal text, JSON, or Markdown reports with CI-friendly exit codes.

## Architecture

```
  dataset roots (train/, val/, test/)
                 |
                 v
     +-----------------------+
     | Directory Walker &    |---> Infer split (train / val / test)
     | Magic-Byte Sniffer    |---> Detect extension mismatch
     +-----------------------+
                 |
                 v
     +-----------------------+
     | Seek-Based Binary     |---> PNG (IHDR CRC, eXIf, IEND)
     | Header Parsers        |---> JPEG (SOF0/SOF2, APP1 EXIF, EOI)
     | (No pixel decoding)   |---> WebP (VP8 / VP8L / VP8X / EXIF)
     |                       |---> GIF (87a/89a, trailer) & BMP (DIB)
     +-----------------------+
                 |
                 v
     +-----------------------+
     | Quality & Leakage     |---> Resolution & aspect-ratio checks
     | Evaluator             |---> TIFF/EXIF GPS IFD leak detector
     |                       |---> Size-prefiltered SHA-256 dedup
     +-----------------------+
                 |
                 v
       Text / JSON / Markdown Health Card + Exit Code
```

## Installation

Requires Python 3.10+ with zero third-party runtime dependencies.

```bash
pip install git+https://github.com/amanhammadK/image-dataset-audit.git
```

Or run directly from a local checkout:

```bash
git clone https://github.com/amanhammadK/image-dataset-audit.git
cd image-dataset-audit
pip install -e .
```

## Usage

### 1. Audit a dataset directory

```bash
img-audit scan ./dataset --min-width 64 --min-height 64 --max-aspect-ratio 3.0 --strict
```

Sample output:

```text
Image Dataset Audit Report
==========================
Status      : FAIL (critical issues found)
Targets     : ./dataset
Files       : 12480 scanned (12474 valid, 1.84 GB)
Throughput  : 6,412.5 files/sec (1.946s)
Formats     : JPEG=9810, PNG=2420, WEBP=248, UNKNOWN=2
Splits      : test=1248, train=9984, val=1248
Dimensions  : W[16..4032, med 640] x H[16..3024, med 480]

Checks Summary
--------------
  Corrupt files          : 2
  Truncated files        : 4
  Extension mismatches   : 7
  Tiny resolution        : 11
  Oversized resolution   : 0
  Extreme aspect ratios  : 5
  EXIF metadata files    : 312
  EXIF GPS leaks         : 3
  Duplicate groups       : 14 (29 files)
  Cross-split leakage    : 4 groups

Findings (36 total)
--------------
  [ERROR  ] [truncated] dataset/train/img_0412.jpg: JPEG missing EOI marker (0xFFD9)
  [ERROR  ] [gps_leak] dataset/val/street_088.jpg: EXIF GPS IFD privacy leak detected (37.774900, -122.419400)
  [ERROR  ] [split_leakage] dataset/test/sample_901.png: Cross-split duplicate leakage across test, train (2 files, sha256=8f3b21c4a90d)
```

### 2. Generate a Markdown or JSON dataset health card

```bash
img-audit scan ./dataset --format markdown --output dataset_health_card.md
img-audit scan ./dataset --format json --include-records --output audit.json
```

### 3. Inspect a single file's binary headers and EXIF/GPS metadata

```bash
img-audit inspect ./dataset/val/street_088.jpg
```

Sample output:

```text
File        : dataset/val/street_088.jpg
Size        : 184.20 KB (188621 bytes)
Format      : JPEG (SOF0 (baseline))
Dimensions  : 1280x960 (aspect ratio 1.3333)
Color       : mode=RGB, channels=3, bit_depth=8
Split       : val
SHA-256     : 4c1e9f0ab2c81f...
EXIF        : present (14 tags, little-endian), device=Apple iPhone 15 Pro
GPS Leak    : YES (37.774900, -122.419400)
Issues      :
  ! [gps_leak] EXIF GPS IFD privacy leak detected (37.774900, -122.419400)
```

### 4. Check only for cross-split duplicate leakage in CI

```bash
img-audit duplicates ./dataset --leakage-only --fail-on leakage
```

## CLI Reference

| Subcommand | Key Flags | Description |
| --- | --- | --- |
| `scan <paths...>` | `--format {text,json,markdown,md}`, `-o/--output` | Audit files/directories and output a dataset health card. |
| | `--min-width`, `--min-height`, `--max-width`, `--max-height` | Resolution bounds in pixels (defaults: 32px minimum). |
| | `--max-aspect-ratio <float>` | Maximum allowed `max(w/h, h/w)` ratio (default: `4.0`). |
| | `--no-duplicates`, `--hash-all` | Skip duplicate hashing or force SHA-256 on every file. |
| | `--flag-exif`, `--all-files`, `--include-records` | Flag all EXIF files, scan all extensions, or include per-file JSON records. |
| | `--workers <int>` | Parallel worker threads for I/O-bound directories. |
| | `--fail-on {none,error,warning,any,corrupt,leakage,gps,duplicates}`, `--strict` | Return exit code `1` when matching findings occur (`--strict` maps to `--fail-on error`). |
| `inspect <file>` | `--format {text,json}`, `--no-hash` | Inspect a single file's binary headers, EXIF/GPS, and SHA-256. |
| `duplicates <paths...>` | `--leakage-only`, `--format`, `--fail-on {none,leakage,duplicates}` | Report exact duplicate groups and cross-split leakage. |

### Exit Codes

- `0`: Audit completed without triggering `--fail-on` / `--strict`.
- `1`: Matching findings triggered `--fail-on` / `--strict` (or `inspect` found an error-severity issue).
- `2`: Invalid CLI arguments or missing target path.

## Python API

```python
from img_audit import AuditThresholds, audit_paths, format_markdown

report = audit_paths(
    ["./dataset"],
    thresholds=AuditThresholds(min_width=64, min_height=64, max_aspect_ratio=4.0),
    workers=4,
)
print(report.summary.to_dict())
print(format_markdown(report))
```

## Development and Testing

```bash
pip install -e ".[dev]"
ruff format --check src tests
ruff check src tests
pytest -q
```

## License

MIT License. See [LICENSE](LICENSE).
