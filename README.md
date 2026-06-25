# Ginja AI - Document Extraction Pipeline

## Overview
A production-ready document extraction pipeline for healthcare claims that handles both text-based and scanned PDFs. Built for Ginja AI's health claims intelligence system as part of the AI/ML Engineering Intern case study.

## Features
- **Automatic Format Detection** - Intelligently detects if a PDF is text-based or scanned
- **PDF Text Extraction** - Uses pdfplumber for layout-aware extraction from digital PDFs
- **OCR Extraction** - Uses Tesseract with image preprocessing for scanned documents
- **Field Parsing & Normalization** - Converts raw text to structured data with proper formats
- **Data Validation** - Validates fields for completeness, format, and plausibility
- **Confidence Scoring** - Calculates confidence scores for each extraction
- **Structured Output** - Exports results in JSON and CSV formats
- **Batch Processing** - Processes multiple documents in a folder automatically

## Test Documents Used

### Format A - Text-Based PDFs (3 documents)
| # | Document Name | Type | Description |
|---|---------------|------|-------------|
| 1 | `Nairobi_Lifecare_Hospital_Invoice_Deepak_Bodkhe.pdf` | Invoice | Clean, typed PDF with table structure |
| 2 | `Nairobi_Lifecare_Hospital_Invoice_Sharma_Siddharth.pdf` | Invoice | Clean, typed PDF with table structure |
| 3 | `Nairobi_Lifecare_Hospital_Invoice_Wanjiku_Kamau.pdf` | Invoice | Clean, typed PDF with table structure |

### Format B - Scanned PDFs (3 documents)
| # | Document Name | Type | Description |
|---|---------------|------|-------------|
| 4 | `Deepak Bodkhe Claim Form.pdf` | Claim Form | Scanned document with printed and handwritten text |
| 5 | `Sharma Siddharth Claim Form.pdf` | Claim Form | Scanned document with printed and handwritten text |
| 6 | `claim form Wanjiku Kamua.pdf` | Claim Form | Scanned document with printed and handwritten text, large image (4691x6969) |

## Results Summary

Successfully processed **6 healthcare documents** with the following results:

### Overall Statistics
| Metric | Value |
|--------|-------|
| Total Documents | 6 |
| Valid Extractions | 4 (67%) |
| Average Confidence | 0.72 |
| Average Fields Extracted | 6.1/10 |

### Method Performance Comparison
| Method | Documents | Avg Fields | Valid % | Avg Confidence |
|--------|-----------|------------|---------|----------------|
| PDF Text (pdfplumber) | 3 | 7/10 | 100% | 0.70 |
| OCR (Tesseract) | 3 | 5/10 | 33% | 0.75 |

### Per Document Results
| Document | Format | Method | Fields | Confidence | Valid |
|----------|--------|--------|--------|------------|-------|
| Invoice Deepak Bodkhe | Text | PDF Text | 7/10 | 0.70 | ✅ |
| Invoice Sharma Siddharth | Text | PDF Text | 7/10 | 0.70 | ✅ |
| Invoice Wanjiku Kamau | Text | PDF Text | 7/10 | 0.70 | ✅ |
| Claim Form Wanjiku Kamua | Scanned | OCR | 5/10 | 0.73 | ✅ |
| Claim Form Deepak Bodkhe | Scanned | OCR | 5/10 | 0.72 | ⚠️ |
| Claim Form Sharma Siddharth | Scanned | OCR | 5/10 | 0.79 | ⚠️ |

## Fields Extracted

The pipeline extracts the following 10 fields from each document:

| Field Name | Type | Example Value | Description |
|------------|------|---------------|-------------|
| `claim_id` | String | `CLM-00123` | Unique identifier for the claim |
| `member_id` | String | `MBR-4492` | Patient/member identifier |
| `provider_name` | String | `Nairobi Gen. Hospital` | Name of the healthcare provider |
| `provider_id` | String | `PRV-881` | Provider identifier |
| `date_of_service` | Date | `2024-03-15` | ISO 8601 format preferred |
| `diagnosis_code` | String | `J18.9` | ICD-10 code |
| `procedure_code` | String | `99213` | CPT or equivalent code |
| `claimed_amount` | Float | `14500.00` | Amount billed by provider (KES) |
| `currency` | String | `KES` | Currency of the claim |
| `invoice_number` | String | `INV-2024-087` | Invoice reference from provider |

### Additional Fields Extracted
The pipeline also extracts:
- `patient_name` - Patient's full name (from document context)
- `services` - List of services/procedures with amounts (where available)
- `raw_text_snippet` - First 200 characters of extracted text for audit

## Library Choices and Rationale

| Component | Library | Version | Rationale |
|-----------|---------|---------|-----------|
| **PDF Processing** | PyMuPDF (fitz) | 1.23.8 | Fast, memory-efficient PDF parsing with excellent text layer detection |
| **PDF Text Extraction** | pdfplumber | 0.10.3 | Superior layout preservation and table extraction capabilities |
| **OCR Engine** | Tesseract | 5.3.3 | Free, open-source, widely adopted OCR engine with good accuracy |
| **Image Preprocessing** | OpenCV (cv2) | 4.8.1 | Powerful image processing for deskewing, thresholding, and noise removal |
| **Image Handling** | Pillow (PIL) | 10.1.0 | Basic image manipulation and format conversion |
| **Data Processing** | Pandas | 2.1.1 | Structured output generation (JSON/CSV) |
| **Pattern Matching** | Python `re` | Standard | Flexible regex patterns for field extraction |
| **Date Parsing** | datetime | Standard | Date format normalization and validation |

### Why These Libraries?
- **PyMuPDF**: Fastest PDF library for format detection and text extraction
- **pdfplumber**: Best for extracting data from tables and maintaining layout
- **Tesseract**: Industry standard for OCR with good English language support
- **OpenCV**: Comprehensive image preprocessing capabilities
- **Pandas**: Easy data manipulation and export to multiple formats

## Setup Instructions

### Prerequisites
- Python 3.8 or higher
- Git (optional, for cloning)
- Internet connection for package installation
- Tesseract OCR (for scanned documents)

### Installation Steps

#### 1. Clone or Download the Repository
```bash
git clone https://github.com/[your-username]/ginja-extraction-pipeline.git
cd ginja-extraction-pipeline
```

#### 2. Create and Activate Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate on Windows (Git Bash)
source venv/Scripts/activate

# Activate on Windows (CMD/PowerShell)
venv\Scripts\activate

# Activate on macOS/Linux
source venv/bin/activate
```

#### 3. Install Python Dependencies
```bash
# Install all required packages
pip install -r requirements.txt

# Or install individually:
pip install pymupdf pdfplumber pytesseract pillow opencv-python pandas groq
```

#### 4. Install Tesseract OCR (Required for Scanned Documents)
**Windows:**
- Download from: https://github.com/UB-Mannheim/tesseract/wiki
- Download: `tesseract-ocr-w64-setup-5.3.3.20231005.exe`
- Install with default settings
- The pipeline will auto-detect Tesseract at: `C:\Program Files\Tesseract-OCR\tesseract.exe`

**macOS:**
```bash
brew install tesseract
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install tesseract-ocr
```

### Verify Installation
```bash
# Check Python packages
pip list | grep -E "pymupdf|pdfplumber|tesseract|opencv|pandas"

# Check Tesseract
tesseract --version
```

## Usage Guide

### Quick Start
```bash
# 1. Place your PDF documents in the sample_documents/ folder
# 2. Run the pipeline
python extraction_pipeline.py
```

### Batch Processing
The pipeline automatically processes all PDFs in the `sample_documents/` folder:

```python
# In extraction_pipeline.py, the batch processing happens here:
results = extractor.process_batch('sample_documents')
```

### Processing a Single Document
```python
from extraction_pipeline import GinjaExtractor

extractor = GinjaExtractor()
result = extractor.process_document('path/to/document.pdf')
```

### Customizing the Pipeline
To add new fields or modify extraction patterns:

1. **Add patterns** in `parse_text()` method of `GinjaExtractor` class
2. **Modify validation** in `validate_extraction()` method
3. **Update output fields** in `process_document()` method

## Output Format

### JSON Output (`outputs/extraction_results.json`)
```json
{
  "claim_id": "CLM-20240624-001",
  "filename": "Nairobi_Lifecare_Hospital_Invoice_Deepak_Bodkhe.pdf",
  "extraction_method": "pdf_text",
  "format_detected": "text",
  "confidence_score": 0.70,
  "fields_extracted": {
    "member_id": "1536400",
    "patient_name": "Deepak Bodkhe",
    "provider_name": "Nairobi Lifecare Hospital",
    "date_of_service": "2026-02-12",
    "claimed_amount": "9548.97",
    "currency": "KES",
    "invoice_number": "NLH-INV-2026-002"
  },
  "fields_missing": ["diagnosis_code", "procedure_code", "provider_id"],
  "is_valid": true,
  "validation_flags": [],
  "raw_text_snippet": "Nairobi Lifecare Hospital Outpatient Invoice Invoice No...",
  "processed_at": "2026-06-24T12:00:00"
}
```

### CSV Output (`outputs/extraction_results.csv`)
| claim_id | filename | method | confidence | is_valid | extracted_member_id | extracted_claimed_amount |
|----------|----------|--------|------------|----------|---------------------|--------------------------|
| CLM-20240624-001 | Invoice_Deepak.pdf | pdf_text | 0.70 | True | 1536400 | 9548.97 |

## Known Limitations and Edge Cases

### 1. Handwritten Text Recognition
- **Issue**: OCR struggles to accurately read handwritten text on claim forms
- **Impact**: Lower accuracy on fields filled by hand
- **Mitigation**: Confidence scoring flags uncertain extractions; manual review recommended for low-confidence fields

### 2. Large Image Memory Issues
- **Issue**: Large scanned images (>4000px) can cause MemoryError
- **Impact**: Potential failure on very large documents
- **Mitigation**: Dynamic resolution reduction (150 DPI) and image resizing (max 2000px width)

### 3. Multi-Page Documents
- **Issue**: Limited support for documents where fields span multiple pages
- **Impact**: Some fields may be missed if they appear on different pages
- **Mitigation**: Aggregates text from all pages; validation flags missing fields

### 4. Date Format Variations
- **Issue**: Multiple date formats (DD MM YYYY, DD Month YYYY, DD/MM/YYYY, etc.)
- **Impact**: Inconsistent date parsing
- **Mitigation**: Multiple regex patterns and parser fallbacks

### 5. Currency and Amount Formats
- **Issue**: Various currency representations ("KES 14,500/-", "14500.00", "14,500")
- **Impact**: Amount extraction may include non-numeric characters
- **Mitigation**: Pattern matching and normalization functions

### 6. Code Validation (ICD-10, CPT)
- **Issue**: Codes may be missing or in incorrect format
- **Impact**: Invalid codes are flagged but not corrected
- **Mitigation**: Pattern-based validation with informative flags

### 7. Language Support
- **Issue**: Currently optimized for English text only
- **Impact**: May not work well with documents in other languages
- **Mitigation**: Future enhancement for multi-language support

### 8. Table Structure Complexity
- **Issue**: Complex, nested tables may not parse correctly
- **Impact**: Missing or incorrectly associated data
- **Mitigation**: Future enhancement for advanced table detection

## Method Comparison Analysis

### PDF Text Extraction (pdfplumber)

| Aspect | Performance |
|--------|-------------|
| **Accuracy** | 70% (7/10 fields) |
| **Speed** | Fast (~0.5 seconds/document) |
| **Valid Extractions** | 100% |
| **Best For** | Clean, digital PDFs with selectable text |
| **Limitations** | Fails on scanned documents |

**Strengths:**
- Most accurate method for structured data
- Excellent table detection and extraction
- 100% validation rate
- Preserves document layout

**Weaknesses:**
- Requires text layer in PDF
- Cannot process scanned documents

### OCR Extraction (Tesseract)

| Aspect | Performance |
|--------|-------------|
| **Accuracy** | 50% (5/10 fields) |
| **Speed** | Medium (~3-5 seconds/document) |
| **Valid Extractions** | 33% |
| **Best For** | Scanned documents with printed text |
| **Limitations** | Struggles with handwriting |

**Strengths:**
- Works on all scanned documents
- Free and open-source
- Good for printed text
- Includes confidence scores

**Weaknesses:**
- Struggles with handwritten text
- Lower accuracy (50%)
- Requires preprocessing for best results
- Memory intensive for large images

### Field-by-Field Accuracy Comparison

| Field | PDF Text | OCR | Notes |
|-------|----------|-----|-------|
| Member ID | 100% | 67% | Better extraction from structured forms |
| Patient Name | 100% | 67% | OCR struggles with handwriting |
| Provider Name | 100% | 67% | Clear in invoices, unclear in forms |
| Date of Service | 100% | 33% | Multiple formats confuse OCR |
| Claimed Amount | 100% | 100% | Both methods perform well on amounts |
| Currency | 100% | 33% | OCR may miss currency symbols |
| Invoice Number | 100% | 67% | Clear in invoices, missing in forms |
| Diagnosis Code | 0% | 0% | Both struggle (often absent) |
| Procedure Code | 0% | 0% | Both struggle (often absent) |
| Provider ID | 33% | 0% | Rarely found in documents |

## Future Improvements

### Short-term (Next Iteration)
1. **Groq VLM Integration**
   - Implement Groq Vision Language Model for complex documents
   - Compare VLM vs OCR performance
   - Use VLM as fallback for poor OCR results

2. **Enhanced OCR**
   - Add EasyOCR for better handwriting recognition
   - Implement PaddleOCR for complex layouts
   - Train Tesseract on healthcare-specific vocabulary

3. **Better Table Detection**
   - Use computer vision for table detection
   - Implement structure-aware parsing
   - Handle nested and complex tables

### Long-term (Production Ready)
1. **Streamlit Dashboard**
   - Interactive results visualization
   - Document preview with extracted fields highlighted
   - Export and reporting functionality

2. **Multi-language Support**
   - Support for French, Swahili, and other languages
   - Language detection and routing
   - Localized field extraction

3. **Production Infrastructure**
   - Docker containerization
   - CI/CD pipeline with automated testing
   - API endpoints for integration
   - Comprehensive logging and monitoring

4. **Machine Learning Enhancements**
   - Train custom extraction models
   - Implement NER for healthcare entities
   - Active learning for continuous improvement

## Troubleshooting

### Common Issues and Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| `ModuleNotFoundError: No module named 'fitz'` | PyMuPDF not installed | `pip install pymupdf` |
| Tesseract not found | Tesseract not installed or not in PATH | Install Tesseract and add to PATH |
| MemoryError on scanned PDF | Image too large | Pipeline auto-resizes to 2000px width |
| Empty fields extracted | Document has no text layer | Check if document is truly scanned |
| Invalid date format | Unsupported date format | Add pattern to `parse_text()` method |

### Getting Help
- Check the logs in the console output
- Verify your documents are in the correct format
- Ensure all dependencies are installed
- Check the `outputs/` folder for partial results

## Project Structure
```
ginja-extraction-pipeline/
├── extraction_pipeline.py    # Main pipeline implementation
├── README.md                 # This file
├── WRITEUP.md                # Case study analysis (1-2 pages)
├── requirements.txt          # Python dependencies
├── .gitignore                # Git ignore file
├── sample_documents/         # Input PDF documents
│   ├── Nairobi_Lifecare_Hospital_Invoice_Deepak_Bodkhe.pdf
│   ├── Nairobi_Lifecare_Hospital_Invoice_Sharma_Siddharth.pdf
│   ├── Nairobi_Lifecare_Hospital_Invoice_Wanjiku_Kamau.pdf
│   ├── Deepak Bodkhe Claim Form.pdf
│   ├── Sharma Siddharth Claim Form.pdf
│   └── claim form Wanjiku Kamua.pdf
├── outputs/                  # Extracted results
│   ├── extraction_results.json
│   └── extraction_results.csv
└── src/                      # Modular components (optional)
    ├── format_detector.py
    ├── pdf_extractor.py
    ├── ocr_extractor.py
    ├── field_parser.py
    ├── validator.py
    └── pipeline.py
```

## Acknowledgments

This project was developed as part of the **Ginja AI AI/ML Engineering Intern case study**.

**Ginja AI** is the innovation-focused brand under Eden Care, Africa's B2B and B2C health platform. The mission is to make healthcare payments faster, more accurate, and more sustainable while scaling across emerging markets.

## License

MIT License - See LICENSE file for details

## Contact

For questions or feedback, please contact the case study reviewer at Ginja AI.

---

**© 2026 Ginja AI. All rights reserved.**