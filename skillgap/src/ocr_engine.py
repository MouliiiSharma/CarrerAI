# skillgap/src/ocr_engine.py
"""
OCR (Optical Character Recognition) Engine — CareerAI
-------------------------------------------------------
Provides OCR fallback for image-based scanned PDF resumes and image uploads
using Tesseract OCR and Pillow (PIL).

Pipeline:
    1. Detects if a PDF contains only scanned images (zero/low character count).
    2. Renders pages as high-resolution images via pdfplumber.
    3. Runs Tesseract OCR to extract candidate text, skills, and experience.
"""

import os
from pathlib import Path
from typing import Optional

try:
    from PIL import Image
    _PIL_AVAILABLE = True
except ImportError:
    _PIL_AVAILABLE = False

try:
    import pytesseract
    _PYTESSERACT_AVAILABLE = True

    # Check common Windows install paths for tesseract binary
    common_tesseract_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
    ]
    for p in common_tesseract_paths:
        if os.path.exists(p):
            pytesseract.pytesseract.tesseract_cmd = p
            break
except ImportError:
    _PYTESSERACT_AVAILABLE = False


def is_ocr_available() -> bool:
    """Check if pytesseract and Pillow are ready for execution."""
    if not (_PIL_AVAILABLE and _PYTESSERACT_AVAILABLE):
        return False
    try:
        # Quick test to see if binary can respond
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def extract_text_from_image(image_path: str) -> str:
    """Extract text from PNG, JPG, or JPEG resume image."""
    if not is_ocr_available():
        return ""
    try:
        img = Image.open(image_path)
        return pytesseract.image_to_string(img)
    except Exception as e:
        print(f"[OCR] Error extracting image text: {e}")
        return ""


def extract_text_via_pdf_ocr(pdf_path: str) -> str:
    """
    Renders pages of a scanned PDF as images and runs Tesseract OCR.
    Used as an automatic fallback when digital text extraction returns empty.
    """
    if not is_ocr_available():
        print("[OCR] Tesseract binary not detected on system. Skipping OCR pass.")
        return ""

    try:
        import pdfplumber
        extracted_pages = []
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                # Render page at 200 DPI for high-accuracy OCR recognition
                img_obj = page.to_image(resolution=200)
                pil_img = img_obj.original
                page_text = pytesseract.image_to_string(pil_img)
                if page_text.strip():
                    extracted_pages.append(page_text)
        return "\n".join(extracted_pages)
    except Exception as e:
        print(f"[OCR] PDF OCR extraction error: {e}")
        return ""
