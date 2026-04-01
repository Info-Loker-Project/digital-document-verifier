# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Digital Document Verifier is a forensic desktop application that verifies document integrity using multi-algorithm hashing, block-level comparison, and content-based analysis. Built with Python/Tkinter (customtkinter), it operates entirely offline and is designed for secure document authentication.

## Running the Application

```bash
# Development mode (uses venv)
.\venv\Scripts\activate
python -m src.main

# Build Windows executable
pyinstaller main.spec
# Output: dist/main.exe
```

## Architecture

```
src/
├── main.py                     # Entry point - creates DigitalVerifierApp + MainWindow
├── gui/
│   ├── app.py                  # Root Tk window (DigitalVerifierApp)
│   ├── main_window.py          # Main layout with 3 tabs
│   └── compare_window.py       # Separate comparison tool window
├── modules/
│   ├── hash_integrity/
│   │   ├── hash_calculator.py  # Full-file hash + JSON database (database_hash.json)
│   │   └── hash_segmentation.py # Block hashing, image grid hashing, PDF content analysis
│   ├── document_compare/
│   │   └── compare.py          # ELA generation + pixel comparison
│   ├── metadata_forensics/
│   │   └── metadata_extractor.py # EXIF (Pillow) + PDF metadata (PyPDF2)
│   └── integration/
│       └── orchestrator.py     # Central coordinator - routes analysis by file type
```

## Core Analysis Logic

**ForensicOrchestrator** (`src/modules/integration/orchestrator.py`) is the central hub:

- `analyze_file(filepath)` - Single-file verification:
  - PDF: Content-based hash comparison against registered baselines (page/paragraph/table blocks with weighted manipulation scoring)
  - Image: Hash match in database + ELA analysis
  - Other: Hash match in database only

- `compare_files(file1, file2)` - Two-file comparison:
  - Images: 8x8 grid block hashing + difference overlay/heatmap visualization
  - PDFs: Content hash profiles with weighted segment comparison (paragraph=1.0, table=1.5, text=0.8 weights)
  - Generic: Byte-level block comparison

**Key finding**: PDF verification uses content hashing (not file hash) because WhatsApp/recompression changes file hash but preserves text. The system normalizes text before hashing to handle formatting noise.

## Important Implementation Details

### File Type Routing
- `src/utils/file_utils.py` provides `is_image_file()` and `is_pdf_file()` helpers used throughout to route to appropriate analysis paths.

### PDF Content Analysis (hash_segmentation.py)
- Splits PDF into page hashes + paragraph/table/text blocks using heuristics (double newlines = paragraph, `|` or tabs = table)
- Uses `difflib.SequenceMatcher` for text similarity with 0.55 threshold
- Computes weighted manipulation percentage - tables have highest weight (1.5x)

### Baseline Registration
- Registered files stored in `baseline_files/{hash}_{original_filename}`
- Database `database_hash.json` stores: `{files: {sha256: {filename, description, baseline_path, hashes, registered_at}}}`
- Default baseline password: `military123` (stored as SHA-256 in database)

### Database Password
- Baseline registration requires password authentication
- `HashCalculator.verify_password()` compares input SHA-256 against stored hash
- Initialized with default password if `database_hash.json` doesn't exist

### GUI Framework
- Uses `customtkinter` (modern Tkinter fork) with dark theme
- Three tabs: REGISTRASI DOKUMEN, VERIFIKASI DOKUMEN, PERBANDINGAN FILE
- Registration tab is password-protected with lock/unlock mechanism

## Adding New Modules

1. Create directory under `src/modules/`
2. Add `__init__.py` exporting main class
3. Import and use in `ForensicOrchestrator.__init__()`
4. Add GUI bindings in `main_window.py` if needed
