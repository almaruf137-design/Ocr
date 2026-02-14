# Passport OCR System

A Python-based OCR system focused on passport extraction.

## Features
- Image preprocessing for better OCR quality.
- MRZ (Machine Readable Zone) extraction and parsing.
- Field extraction:
  - Passport number
  - Surname / given names
  - Nationality
  - Date of birth
  - Sex
  - Expiration date
- JSON output option for API integration.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Install Tesseract OCR engine on your OS and ensure it's in PATH.

## Usage
```bash
python passport_ocr.py /path/to/passport_image.jpg --json
```

Optional argument:
- `--tesseract-cmd /custom/path/to/tesseract`

## Run tests
```bash
python -m unittest discover -s tests
```
