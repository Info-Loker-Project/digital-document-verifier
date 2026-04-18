# Digital Document Verifier

![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)
![Status](https://img.shields.io/badge/status-active-success.svg)

A Python-based desktop application for verifying digital document integrity using digital forensic techniques. This system is designed to detect modifications, verify authenticity, and analyze document metadata in an offline environment with password-protected access.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [Project Structure](#project-structure)
- [Modules & Components](#modules--components)
- [Contributing](#contributing)
- [Acknowledgments](#acknowledgments)
- [Contact](#contact)

## Overview

Digital Document Verifier is a comprehensive forensic tool designed to ensure document integrity and authenticity through multiple verification techniques. The application operates entirely offline, making it suitable for secure environments and sensitive document analysis.

### Main Components

1. **System Design & Digital Verifier Architecture**
2. **Hash Integrity & Hash Segmentation Module**
3. **Document Comparison Module**
4. **Digital Forensic Metadata Module**
5. **System Integration & Offline GUI Application**

## Key Features

### Hash Integrity & Hash Segmentation

- **Multi-Algorithm Hash Calculation**: Supports MD5, SHA-1, SHA-256, SHA-512
- **Hash Segmentation**: Divides documents into blocks and calculates hash per segment for granular modification detection
- **Integrity Verification**: Compares document hash with reference hash to detect changes
- **Partial Modification Detection**: Identifies specific portions of documents that have been modified
- **Block-Level Analysis**: Pinpoints exact locations of alterations within documents

### Document Comparison Module

- **Byte-by-Byte Comparison**: Low-level binary comparison between documents
- **Structural Comparison**: Analyzes and compares document structure
- **Difference Reporting**: Detailed reports of detected differences
- **Visual Diff Mapping**: Visualization of differing areas in documents
- **Side-by-Side Analysis**: Compare two versions of the same document
- **Change Tracking**: Track modifications between document versions

### Digital Forensic Metadata

- **Comprehensive Metadata Extraction**:
  - File metadata (size, timestamps, permissions)
  - EXIF data (for images)
  - Document properties (PDF, DOCX, etc.)
  - Embedded metadata
- **Timeline Analysis**: Reconstruct document modification timeline
- **Hidden Data Detection**: Detect hidden or deleted metadata
- **Metadata Comparison**: Compare metadata between document versions
- **Forensic Reporting**: Generate detailed forensic analysis reports

### System Integration & Offline GUI

- **Intuitive Graphical Interface**: User-friendly Tkinter-based GUI
- **Full Offline Operation**: No internet connection required
- **Batch Processing**: Verify multiple documents simultaneously
- **Export Reports**: Export analysis results in various formats (TXT, JSON, PDF, CSV)
- **History & Logging**: Record all verification activities
- **Cross-Platform**: Works on Windows, Linux, and macOS

## System Requirements

### Minimum Requirements

- **Operating System**: Windows 10/11, Linux (Ubuntu 20.04+), macOS 10.15+
- **Python**: 3.8 or higher
- **RAM**: 4 GB
- **Storage**: 100 MB free space
- **Display**: 1280x720 resolution

### Recommended Requirements

- **Python**: 3.10+
- **RAM**: 8 GB or more
- **Storage**: 500 MB free space
- **Display**: 1920x1080 resolution

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/Info-Loker-Project/digital-document-verifier.git
cd digital-document-verifier
```

### 2. Create Virtual Environment (Optional but Recommended)

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Verify Installation

```bash
python src/main.py --version
```

## Usage

### Running the Application

**GUI Mode (Default):**
```bash
python -m src.main
```

## Build to .exe (Windows)

This project can be packaged into a standalone Windows executable using PyInstaller.

### 1. Activate Virtual Environment

```bash
venv\Scripts\activate
```

### 2. Install Build Dependency

```bash
pip install pyinstaller
```

### 3. Build Using Existing Spec File (Recommended)

The repository already ****contai**ns** [main.spec](main.spec), so use:

```bash
python -m PyInstaller main.spec
```

Build output will be generated in:

- [dist/](dist/) (contains generated executable)
- [build/](build/) (temporary build artifacts)

### 4. Run the Built Application

```bash
dist\main.exe
```

### 5. Clean Rebuild (Optional)

If you need a fresh build:

```bash
python -m PyInstaller --clean main.spec
```

### Notes

- The current spec uses `console=False`, so the app runs as a GUI app without terminal window.
- If antivirus flags the executable, rebuild with the latest PyInstaller and avoid UPX compression if necessary.
- For distribution, include any required external files (for example [database_hash.json](database_hash.json) and [baseline_files/](baseline_files/)).
- Pastikan build dijalankan dari environment yang sama dengan dependency aplikasi. Cara paling aman: aktifkan venv lalu gunakan `python -m PyInstaller ...` (bukan perintah `pyinstaller` langsung), agar modul seperti PyMuPDF ikut terbundel.

## Project Structure

```
digital-document-verifier/
│
├── src/
│   ├── main.py                     # Application entry point
│   │
│   ├── gui/                        # Tkinter GUI components
│   │   ├── __init__.py
│   │   ├── app.py                  # Root Tk() application
│   │   └── main_window.py          # Main layout & widgets
│   │
│   ├── modules/                    # Core forensic modules
│   │   ├── __init__.py
│   │
│   │   ├── hash_integrity/         # Hash verification module
│   │   │   ├── __init__.py
│   │   │   ├── hash_calculator.py  # Hash computation
│   │   │   └── hash_segmentation.py # Block-based hashing
│   │   │
│   │   ├── document_compare/       # Document comparison module
│   │   │   ├── __init__.py
│   │   │   └── compare_engine.py   # Comparison algorithms
│   │   │
│   │   ├── metadata_forensics/     # Metadata analysis module
│   │   │   ├── __init__.py
│   │   │   └── metadata_extractor.py # Metadata extraction
│   │   │
│   │   └── integration/            # Module integration layer
│   │       ├── __init__.py
│   │       └── orchestrator.py     # Coordinates all modules
│   │
│   └── utils/                      # Utility functions
│       ├── __init__.py
│       └── file_utils.py           # File I/O operations
│
├── .gitignore                      # Git ignore rules
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

### Directory Descriptions

- **`src/`**: Main source code directory
- **`src/gui/`**: All GUI-related components using Tkinter
- **`src/modules/`**: Core forensic analysis modules
- **`src/modules/hash_integrity/`**: Hash calculation and segmentation
- **`src/modules/document_compare/`**: Document comparison engine
- **`src/modules/metadata_forensics/`**: Metadata extraction and analysis
- **`src/modules/integration/`**: Orchestrator for integrating all modules
- **`src/utils/`**: Helper functions and utilities


## Modules & Components

### 1. Hash Integrity Module

**Location**: `src/modules/hash_integrity/`

#### hash_calculator.py
- Implements multiple hashing algorithms (MD5, SHA-1, SHA-256, SHA-512)
- Calculates full document hash
- Supports streaming hash calculation for large files
- Provides hash comparison functionality

**Key Functions**:
```python
calculate_hash(file_path, algorithm='sha256')
verify_hash(file_path, reference_hash, algorithm='sha256')
compare_hashes(hash1, hash2)
```

#### hash_segmentation.py
- Divides documents into fixed-size blocks
- Calculates hash for each segment
- Detects modified segments by comparing hash chains
- Generates segment map for visualization

**Key Functions**:
```python
segment_document(file_path, block_size=1024)
calculate_segment_hashes(segments, algorithm='sha256')
compare_segment_hashes(original_hashes, current_hashes)
identify_modified_blocks(comparison_result)
```

### 2. Document Comparison Module

**Location**: `src/modules/document_compare/`

#### compare_engine.py
- Performs byte-by-byte binary comparison
- Analyzes structural differences
- Generates difference reports
- Calculates similarity percentage
- Identifies insertion, deletion, and modification operations

**Key Functions**:
```python
compare_documents(file1_path, file2_path, comparison_mode='binary')
generate_diff_report(comparison_result)
calculate_similarity(file1_path, file2_path)
visualize_differences(diff_data)
```

**Comparison Modes**:
- **Binary Mode**: Byte-level comparison
- **Text Mode**: Line-by-line text comparison
- **Structural Mode**: Document structure analysis

### 3. Metadata Forensics Module

**Location**: `src/modules/metadata_forensics/`

#### metadata_extractor.py
- Extracts file system metadata (timestamps, size, permissions)
- Reads embedded document properties
- Extracts EXIF data from images
- Analyzes PDF metadata
- Detects hidden or deleted metadata
- Performs timeline reconstruction

**Key Functions**:
```python
extract_file_metadata(file_path)
extract_document_properties(file_path)
extract_exif_data(image_path)
detect_hidden_metadata(file_path)
compare_metadata(file1_metadata, file2_metadata)
reconstruct_timeline(metadata)
```

**Supported Formats**:
- PDF documents
- Images (JPEG and PNG)

### 4. Integration Module

**Location**: `src/modules/integration/`

#### orchestrator.py
- Coordinates execution of multiple modules
- Manages workflow for complex analysis tasks
- Aggregates results from different modules
- Handles error propagation and recovery
- Provides unified API for GUI layer

**Key Functions**:
```python
perform_full_analysis(file_path)
compare_documents_full(file1_path, file2_path)
verify_document_integrity(file_path, reference_data)
generate_forensic_report(analysis_results)
```

### 5. GUI Module

**Location**: `src/gui/`

#### app.py
- Initializes Tkinter root window
- Sets up application theme and styling
- Manages application lifecycle
- Handles global events

#### main_window.py
- Creates main application layout
- Implements menu bar and toolbar
- Manages module selection
- Displays analysis results
- Handles file dialogs and user inputs
- Implements export functionality

**Key Components**:
- File selection dialog
- Module selection panel
- Parameter configuration panel
- Results display area
- Export options panel
- Progress indicators

### 6. Utilities Module

**Location**: `src/utils/`

#### file_utils.py
- File I/O operations
- File validation
- Format detection
- Temporary file management
- Safe file reading/writing

**Key Functions**:
```python
read_file_binary(file_path)
write_file_binary(file_path, data)
validate_file(file_path)
detect_file_format(file_path)
get_file_size(file_path)
```


### Adding New Modules

1. Create new directory under `src/modules/`
2. Implement required functionality
3. Add `__init__.py` file
4. Update orchestrator to integrate new module
5. Add GUI components if needed
6. Update documentation



## Contributing

We welcome contributions! Please follow these guidelines:
1. **Clone the repository**
2. **Create a feature branch**: `git checkout -b feat/amazing-feature`
3. **Commit your changes**: `git commit -m 'Add amazing feature'`
4. **Push to branch**: `git push origin feat/amazing-feature`
5. **Open a Pull Request**


## Acknowledgments

- Python Software Foundation
- Tkinter GUI framework
- All contributors and testers

## Contact

- **Project Repository**: https://github.com/Info-Loker-Project/digital-document-verifier
- **Issue Tracker**: https://github.com/Info-Loker-Project/digital-document-verifier/issues
- **Documentation**: https://github.com/Info-Loker-Project/digital-document-verifier/wiki

---

**Last Updated**: January 2026  
**Maintained by**: PT Info Loker Indonesia
