"""
Ginja AI Document Extraction Pipeline
Complete solution for healthcare claim documents

"""

import os
import json
import re
import csv
from datetime import datetime
from typing import Dict, List, Optional
import fitz  # PyMuPDF
import pdfplumber
import pytesseract
from PIL import Image
import cv2
import numpy as np
import pandas as pd

# Configure Tesseract (adjust path if different)
# Common paths for Tesseract on Windows
tesseract_paths = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
]
tesseract_found = False
for path in tesseract_paths:
    if os.path.exists(path):
        pytesseract.pytesseract.tesseract_cmd = path
        tesseract_found = True
        print(f"✅ Tesseract found at: {path}")
        break

if not tesseract_found:
    print("⚠️ Tesseract not found. OCR will be disabled.")
    print("   Download from: https://github.com/UB-Mannheim/tesseract/wiki")

class GinjaExtractor:
    """
    Complete document extraction pipeline for healthcare claims
    """
    
    def __init__(self):
        self.results = []
        self.total_fields = 10  # Number of fields we're extracting
        
    # ============ FORMAT DETECTION ============
    def detect_format(self, pdf_path: str) -> str:
        """
        Detect if PDF is text-based or scanned
        Returns: 'text' or 'scanned'
        """
        try:
            doc = fitz.open(pdf_path)
            total_text = 0
            total_pages = len(doc)
            
            for page in doc:
                text = page.get_text()
                total_text += len(text.strip())
            
            doc.close()
            
            if total_pages == 0:
                return 'scanned'
            
            avg_text_per_page = total_text / total_pages
            return 'text' if avg_text_per_page > 100 else 'scanned'
        except Exception as e:
            print(f"  ⚠️ Format detection error: {e}")
            return 'scanned'
    
    # ============ PDF TEXT EXTRACTION ============
    def extract_text_pdf(self, pdf_path: str) -> tuple:
        """
        Extract fields from text-based PDF using pdfplumber
        Returns: (extracted_dict, text_snippet)
        """
        full_text = ""
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    # Extract text
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
                    
                    # Extract tables
                    page_tables = page.extract_tables()
                    if page_tables:
                        tables.extend(page_tables)
        except Exception as e:
            print(f"  ⚠️ PDF text extraction warning: {e}")
        
        # Parse the extracted text
        extracted = self.parse_text(full_text, tables)
        return extracted, full_text[:200]
    
    # ============ OCR EXTRACTION (FIXED) ============
    def extract_ocr(self, pdf_path: str) -> tuple:
        """
        Extract fields from scanned PDF using Tesseract OCR
        Fixed: Lower DPI, memory optimization, better error handling
        Returns: (extracted_dict, text_snippet, confidence)
        """
        if not tesseract_found:
            print("  ⚠️ Tesseract not installed. Skipping OCR.")
            return {}, "Tesseract not installed", 0.0
        
        doc = fitz.open(pdf_path)
        full_text = ""
        ocr_confidence = []
        
        for page_num in range(len(doc)):
            try:
                # Try with lower DPI first (150 instead of 300)
                dpi = 150
                print(f"  📄 OCR Page {page_num+1} with {dpi} DPI...")
                
                # Render page as image
                pix = doc[page_num].get_pixmap(dpi=dpi)
                temp_path = f"temp_page_{page_num}.png"
                pix.save(temp_path)
                
                # Read image
                img = cv2.imread(temp_path)
                if img is None:
                    print(f"  ⚠️ Could not read page {page_num+1}")
                    continue
                
                # Resize if too large (max 2000px width)
                height, width = img.shape[:2]
                if width > 2000:
                    scale = 2000 / width
                    new_width = int(width * scale)
                    new_height = int(height * scale)
                    img = cv2.resize(img, (new_width, new_height))
                    print(f"  📐 Resized from {width}x{height} to {new_width}x{new_height}")
                
                # Convert to grayscale
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                
                # Apply threshold (binarization)
                gray = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
                
                # Deskew (rotate to correct angle)
                try:
                    coords = np.column_stack(np.where(gray > 0))
                    if len(coords) > 0:
                        angle = cv2.minAreaRect(coords)[-1]
                        if angle < -45:
                            angle = -(90 + angle)
                        else:
                            angle = -angle
                        if abs(angle) > 0.5:
                            (h, w) = gray.shape[:2]
                            center = (w // 2, h // 2)
                            M = cv2.getRotationMatrix2D(center, angle, 1.0)
                            gray = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, 
                                                 borderMode=cv2.BORDER_REPLICATE)
                except Exception as e:
                    pass  # Skip deskew if it fails
                
                # Perform OCR
                text = pytesseract.image_to_string(gray)
                full_text += text + "\n"
                
                # Get confidence scores
                try:
                    ocr_data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
                    confidences = [int(c) for c in ocr_data['conf'] if int(c) > 0]
                    if confidences:
                        avg_conf = sum(confidences) / len(confidences)
                        ocr_confidence.append(avg_conf)
                except:
                    pass
                
                # Clean up
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                    
            except MemoryError:
                print(f"  ⚠️ Memory error on page {page_num+1}, trying 72 DPI...")
                try:
                    # Try with very low DPI
                    pix = doc[page_num].get_pixmap(dpi=72)
                    temp_path = f"temp_page_{page_num}.png"
                    pix.save(temp_path)
                    
                    img = cv2.imread(temp_path)
                    if img is not None:
                        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                        text = pytesseract.image_to_string(gray)
                        full_text += text + "\n"
                    
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except Exception as e:
                    print(f"  ⚠️ Still failing: {e}")
                    continue
                    
            except Exception as e:
                print(f"  ⚠️ OCR page {page_num+1} error: {e}")
                # Try with lower DPI as fallback
                try:
                    pix = doc[page_num].get_pixmap(dpi=72)
                    temp_path = f"temp_page_{page_num}.png"
                    pix.save(temp_path)
                    
                    img = cv2.imread(temp_path)
                    if img is not None:
                        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                        text = pytesseract.image_to_string(gray)
                        full_text += text + "\n"
                    
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except:
                    pass
                continue
        
        doc.close()
        
        # Calculate average confidence
        confidence = sum(ocr_confidence) / len(ocr_confidence) / 100 if ocr_confidence else 0.3
        
        # Parse the OCR text
        extracted = self.parse_text(full_text, [])
        return extracted, full_text[:200], confidence
    
    # ============ FIELD PARSING ============
    def parse_text(self, text: str, tables: List = None) -> Dict:
        """
        Parse text to extract structured fields using regex patterns
        """
        extracted = {}
        
        # Clean the text
        text = text.replace('\x00', '').strip()
        
        if not text or len(text) < 10:
            return extracted
        
        # === PATTERNS FOR EACH FIELD ===
        patterns = {
            'member_id': [
                r'Member(?:ship)?\s*(?:No|Number|ID|#)\s*[:.]?\s*([0-9]+)',
                r'Insurance\s+Member\s+No\s*[:.]?\s*([0-9]+)',
                r'Member\s*ID\s*[:.]?\s*([A-Z0-9\-]+)',
                r'Patient\s*(?:ID|No)\s*[:.]?\s*([0-9]+)',
                r'Membership\s+number\s*[:.]?\s*([0-9]+)',
            ],
            'patient_name': [
                r'Full\s+Name\s*[:.]?\s*([A-Za-z\s]+)(?=\n|\||$)',
                r'Patient\s+Name\s*[:.]?\s*([A-Za-z\s]+)(?=\n|\||$)',
                r'Surname\s*([A-Za-z]+)\s+Firstname\s*([A-Za-z]+)',
                r'Surname\s*([A-Za-z]+)',
            ],
            'provider_name': [
                r'Provider\s*(?:Name)?\s*[:.]?\s*([A-Za-z\s\.]+?)(?=\n|\||$)',
                r'Facility\s*[:.]?\s*([A-Za-z\s\.]+?)(?=\n|\||$)',
                r'Hospital\s*[:.]?\s*([A-Za-z\s\.]+?)(?=\n|\||$)',
                r'Medical\s+Practitioner.*?Name\s*[:.]?\s*([A-Za-z\s]+)',
                r'Nairobi Lifecare Hospital',
            ],
            'provider_id': [
                r'Provider\s*(?:ID|No|Number)\s*[:.]?\s*([A-Z0-9\-]+)',
                r'Facility\s*(?:ID|Code)\s*[:.]?\s*([A-Z0-9\-]+)',
            ],
            'date_of_service': [
                r'Date\s*[:.]?\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})',
                r'Treatment\s+date\s*[:.]?\s*(\d{1,2}\s+\d{1,2}\s+\d{4})',
                r'Date\s*[:.]?\s*(\d{2}[/-]\d{2}[/-]\d{4})',
                r'Date\s*[:.]?\s*(\d{4}[/-]\d{2}[/-]\d{2})',
                r'Visit Date\s*[:.]?\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})',
                r'Treatment date\s*[:.]?\s*(\d{1,2}\s+\d{1,2}\s+\d{4})',
            ],
            'diagnosis_code': [
                r'Diagnosis\s*(?:Code)?\s*[:.]?\s*([A-Z]\d{1,2}\.\d{1,2})',
                r'ICD\s*[:.]?\s*([A-Z]\d{1,2}\.\d{1,2})',
                r'DX\s*[:.]?\s*([A-Z]\d{1,2}\.\d{1,2})',
                r'Final\s+Diagnosis.*?ICD\s+Code\s*([A-Z]\d{1,2}\.\d{1,2})',
                r'Diagnosis Code\s*([A-Z]\d{1,2}\.\d{1,2})',
            ],
            'procedure_code': [
                r'Procedure\s*(?:Code)?\s*[:.]?\s*(\d{5})',
                r'CPT\s*[:.]?\s*(\d{5})',
                r'RMPC\s+Procedure\s+Code\s*([0-9\-]+)',
                r'Procedure Code\s*([0-9\-]+)',
            ],
            'claimed_amount': [
                r'Total\s+(?:Claimed|Billed|Amount)\s*[:.]?\s*([0-9,]+\.?[0-9]*)',
                r'Total\s*[:.]?\s*([0-9,]+\.?[0-9]*)',
                r'Amount\s+\(KES\)\s*[:.]?\s*([0-9,]+\.?[0-9]*)',
                r'Total\s+Claimed\s*[:.]?\s*([0-9,]+\.?[0-9]*)',
                r'Total Billed\s*[:.]?\s*([0-9,]+\.?[0-9]*)',
            ],
            'currency': [
                r'Currency\s*[:.]?\s*([A-Z]{3})',
                r'(KES|USD|RWF|UGX|TZS)',
            ],
            'invoice_number': [
                r'Invoice\s+(?:No|Number|#)\s*[:.]?\s*([A-Z0-9\-]+)',
                r'INV[-]?([A-Z0-9\-]+)',
                r'Invoice\s+No\s*[:.]?\s*([A-Z0-9\-]+)',
            ],
        }
        
        # Apply patterns
        for field, pattern_list in patterns.items():
            for pattern in pattern_list:
                try:
                    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
                    if match:
                        value = match.group(1).strip() if len(match.groups()) >= 1 else match.group(0).strip()
                        
                        # Special handling for patient name
                        if field == 'patient_name' and len(match.groups()) > 1:
                            surname = match.group(1).strip() if match.group(1) else ''
                            firstname = match.group(2).strip() if len(match.groups()) > 1 and match.group(2) else ''
                            value = f"{firstname} {surname}".strip()
                        
                        # Clean the value
                        value = re.sub(r'[^A-Za-z0-9\s\.\-]', '', value).strip()
                        
                        if value and len(value) > 1:
                            extracted[field] = value
                            break  # Stop after first match
                except Exception as e:
                    continue
        
        # === EXTRACT FROM TABLES ===
        if tables:
            for table in tables:
                if not table:
                    continue
                
                # Look for amount in tables
                for row in table:
                    if not row:
                        continue
                    row_text = ' '.join(str(cell) if cell else '' for cell in row)
                    
                    # Try to find amount in table
                    amount_match = re.search(r'([0-9,]+\.?[0-9]*)', row_text)
                    if amount_match and 'claimed_amount' not in extracted:
                        amount = amount_match.group(1).replace(',', '')
                        try:
                            if float(amount) > 0:
                                extracted['claimed_amount'] = amount
                        except:
                            pass
        
        # === CALCULATE TOTAL FROM SERVICES ===
        if 'claimed_amount' not in extracted:
            # Look for service amounts
            service_amounts = re.findall(r'([0-9,]+\.?[0-9]*)', text)
            amounts = []
            for amt in service_amounts:
                try:
                    amount = float(amt.replace(',', ''))
                    if 100 < amount < 10000000:  # Plausible range for healthcare
                        amounts.append(amount)
                except:
                    pass
            
            if amounts:
                # Use the largest amount as the total (most likely the total billed)
                extracted['claimed_amount'] = str(max(amounts))
        
        # === NORMALIZE DATE ===
        if 'date_of_service' in extracted:
            date_str = extracted['date_of_service']
            # Clean up date string
            date_str = re.sub(r'\s+', ' ', date_str.strip())
            
            # Try to parse to ISO format
            try:
                # Try various date formats
                date_formats = [
                    ('%d %b %Y', r'\d{1,2}\s+[A-Za-z]{3}\s+\d{4}'),
                    ('%d %B %Y', r'\d{1,2}\s+[A-Za-z]+\s+\d{4}'),
                    ('%d/%m/%Y', r'\d{1,2}/\d{1,2}/\d{4}'),
                    ('%d-%m-%Y', r'\d{1,2}-\d{1,2}-\d{4}'),
                    ('%Y-%m-%d', r'\d{4}-\d{2}-\d{2}'),
                    ('%Y/%m/%d', r'\d{4}/\d{2}/\d{2}'),
                ]
                
                for fmt, pattern in date_formats:
                    match = re.search(pattern, date_str)
                    if match:
                        date_obj = datetime.strptime(match.group(), fmt)
                        extracted['date_of_service'] = date_obj.strftime('%Y-%m-%d')
                        break
            except:
                pass  # Keep original if parsing fails
        
        return extracted
    
    # ============ VALIDATION ============
    def validate_extraction(self, extracted: Dict) -> tuple:
        """
        Validate extracted fields
        Returns: (is_valid, validation_flags)
        """
        flags = []
        
        # Required fields
        required = ['member_id', 'claimed_amount', 'date_of_service']
        for field in required:
            if field not in extracted or not extracted[field]:
                flags.append(f"missing_{field}")
        
        # Validate amount
        if 'claimed_amount' in extracted and extracted['claimed_amount']:
            try:
                amount = float(extracted['claimed_amount'].replace(',', ''))
                if amount <= 0:
                    flags.append("amount_negative")
                elif amount > 10000000:
                    flags.append("amount_exceeds_range")
            except:
                flags.append("amount_invalid_format")
        
        # Validate date
        if 'date_of_service' in extracted and extracted['date_of_service']:
            try:
                date_obj = datetime.strptime(extracted['date_of_service'], '%Y-%m-%d')
                if date_obj > datetime.now():
                    flags.append("date_in_future")
            except:
                flags.append("date_invalid_format")
        
        # Validate member_id format
        if 'member_id' in extracted and extracted['member_id']:
            if not re.match(r'^[0-9]{5,8}$', str(extracted['member_id'])):
                flags.append("member_id_invalid_format")
        
        is_valid = len(flags) == 0
        return is_valid, flags
    
    # ============ CONFIDENCE SCORE ============
    def calculate_confidence(self, extracted: Dict) -> float:
        """
        Calculate confidence score based on fields extracted
        """
        if not extracted:
            return 0.0
        
        # Count non-null fields
        found = sum(1 for v in extracted.values() if v and str(v).strip())
        return round(found / self.total_fields, 2)
    
    # ============ MAIN PROCESSING ============
    def process_document(self, pdf_path: str) -> Dict:
        """
        Process a single document through the entire pipeline
        """
        filename = os.path.basename(pdf_path)
        print(f"\n📄 Processing: {filename}")
        
        # 1. Detect format
        doc_format = self.detect_format(pdf_path)
        print(f"  📋 Format: {doc_format}")
        
        # 2. Extract based on format
        if doc_format == 'text':
            extracted, text_snippet = self.extract_text_pdf(pdf_path)
            method = 'pdf_text'
            confidence = self.calculate_confidence(extracted)
        else:
            extracted, text_snippet, ocr_conf = self.extract_ocr(pdf_path)
            method = 'ocr'
            confidence = max(self.calculate_confidence(extracted), ocr_conf if ocr_conf else 0.3)
        
        # 3. Validate
        is_valid, flags = self.validate_extraction(extracted)
        
        # 4. Generate claim_id
        claim_id = f"CLM-{datetime.now().strftime('%Y%m%d')}-{len(self.results)+1:03d}"
        
        # 5. Build result
        result = {
            'claim_id': claim_id,
            'filename': filename,
            'extraction_method': method,
            'format_detected': doc_format,
            'confidence_score': min(confidence, 1.0),
            'fields_extracted': extracted,
            'fields_missing': self.get_missing_fields(extracted),
            'is_valid': is_valid,
            'validation_flags': flags,
            'raw_text_snippet': text_snippet[:200] if text_snippet else '',
            'processed_at': datetime.now().isoformat()
        }
        
        self.results.append(result)
        
        # Print summary
        print(f"  ✅ Extracted: {len(extracted)} fields")
        print(f"  📊 Confidence: {result['confidence_score']:.2f}")
        print(f"  {'✅' if is_valid else '⚠️'} Valid: {is_valid}")
        
        return result
    
    def get_missing_fields(self, extracted: Dict) -> List[str]:
        """
        Get list of fields that are missing
        """
        all_fields = ['member_id', 'patient_name', 'provider_name', 'provider_id',
                     'date_of_service', 'diagnosis_code', 'procedure_code',
                     'claimed_amount', 'currency', 'invoice_number']
        return [f for f in all_fields if f not in extracted or not extracted[f]]
    
    # ============ BATCH PROCESSING ============
    def process_batch(self, folder_path: str) -> List[Dict]:
        """
        Process all PDF files in a folder
        """
        if not os.path.exists(folder_path):
            print(f"❌ Folder not found: {folder_path}")
            return []
        
        pdf_files = [f for f in os.listdir(folder_path) 
                    if f.lower().endswith('.pdf')]
        
        if not pdf_files:
            print(f"❌ No PDF files found in {folder_path}")
            return []
        
        print(f"\n📁 Found {len(pdf_files)} documents")
        print("=" * 50)
        
        for pdf_file in sorted(pdf_files):
            pdf_path = os.path.join(folder_path, pdf_file)
            try:
                self.process_document(pdf_path)
            except Exception as e:
                print(f"  ❌ Error: {e}")
                self.results.append({
                    'filename': pdf_file,
                    'error': str(e),
                    'processed_at': datetime.now().isoformat()
                })
        
        return self.results
    
    # ============ SAVE RESULTS ============
    def save_results(self, output_dir: str = 'outputs'):
        """
        Save results to JSON and CSV
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Save JSON
        json_path = os.path.join(output_dir, 'extraction_results.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, default=str)
        print(f"\n✅ JSON saved: {json_path}")
        
        # Save CSV
        csv_path = os.path.join(output_dir, 'extraction_results.csv')
        try:
            # Flatten the results for CSV
            flat_results = []
            for r in self.results:
                flat = {
                    'claim_id': r.get('claim_id', ''),
                    'filename': r.get('filename', ''),
                    'method': r.get('extraction_method', ''),
                    'confidence': r.get('confidence_score', 0),
                    'is_valid': r.get('is_valid', False),
                    'flags': ', '.join(r.get('validation_flags', [])),
                }
                # Add extracted fields
                for field in ['member_id', 'patient_name', 'provider_name', 'date_of_service',
                            'diagnosis_code', 'procedure_code', 'claimed_amount', 
                            'currency', 'invoice_number']:
                    extracted = r.get('fields_extracted', {})
                    flat[f'extracted_{field}'] = extracted.get(field, '')
                
                flat_results.append(flat)
            
            df = pd.DataFrame(flat_results)
            df.to_csv(csv_path, index=False, encoding='utf-8')
            print(f"✅ CSV saved: {csv_path}")
            
        except Exception as e:
            print(f"⚠️ CSV save warning: {e}")
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """
        Print summary of results
        """
        print("\n" + "=" * 60)
        print("SUMMARY STATISTICS")
        print("=" * 60)
        
        total = len(self.results)
        if total == 0:
            print("No results to summarize")
            return
            
        valid = sum(1 for r in self.results if r.get('is_valid', False))
        methods = {}
        avg_confidence = 0
        total_fields = 0
        
        for r in self.results:
            method = r.get('extraction_method', 'unknown')
            methods[method] = methods.get(method, 0) + 1
            avg_confidence += r.get('confidence_score', 0)
            total_fields += len(r.get('fields_extracted', {}))
        
        avg_confidence = avg_confidence / total if total > 0 else 0
        avg_fields = total_fields / total if total > 0 else 0
        
        print(f"Total documents: {total}")
        print(f"Valid extractions: {valid} ({valid/total*100:.1f}%)")
        print(f"Average confidence: {avg_confidence:.2f}")
        print(f"Average fields extracted: {avg_fields:.1f}")
        print("\nMethods used:")
        for method, count in methods.items():
            print(f"  - {method}: {count} documents")
        
        print("\n" + "=" * 60)
        print("DETAILED RESULTS")
        print("=" * 60)
        
        for r in self.results:
            filename = r.get('filename', 'unknown')
            fields = len(r.get('fields_extracted', {}))
            valid = '✅' if r.get('is_valid', False) else '⚠️'
            print(f"{valid} {filename}: {fields} fields, confidence: {r.get('confidence_score', 0):.2f}")
            
            # Show extracted fields
            if fields > 0:
                extracted = r.get('fields_extracted', {})
                print(f"   Fields: {', '.join(extracted.keys())}")

# ============ MAIN ============
def main():
    print("=" * 60)
    print("GINJA AI - DOCUMENT EXTRACTION PIPELINE")
    print("Healthcare Claims Processing")
    print("=" * 60)
    
    # Initialize extractor
    extractor = GinjaExtractor()
    
    # Process documents
    print("\n📁 Processing documents from 'sample_documents' folder...")
    results = extractor.process_batch('sample_documents')
    
    # Save results
    extractor.save_results('outputs')
    
    print("\n" + "=" * 60)
    print("✅ PIPELINE COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()