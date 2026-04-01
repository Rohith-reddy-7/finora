import logging
import io
import sys

logger = logging.getLogger(__name__)

# Handle optional dependencies
try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False
    logger.warning("pytesseract not installed - OCR features will be limited")

try:
    from PIL import Image
except ImportError:
    Image = None
    logger.warning("Pillow not installed - Image OCR will not work")
def extract_text(file_obj):
    """
    Extract text from image or PDF.
    Handles both image files and PDF documents.
    """
    try:
        # Reset file pointer
        if hasattr(file_obj, 'seek'):
            file_obj.seek(0)
        
        # Try to detect file type
        file_data = file_obj.read() if hasattr(file_obj, 'read') else file_obj
        
        # Check if it's a PDF
        if isinstance(file_data, bytes) and file_data[:4] == b'%PDF':
            logger.info("📄 PDF detected, extracting text...")
            return extract_text_from_pdf(io.BytesIO(file_data))
        
        # Try as image
        try:
            if Image is None:
                raise ImportError("Pillow not installed - cannot process images")
            if not PYTESSERACT_AVAILABLE:
                raise ImportError("pytesseract not installed - install pytesseract and tesseract-ocr")
                
            if hasattr(file_obj, 'seek'):
                file_obj.seek(0)
            img = Image.open(file_obj)
            text = pytesseract.image_to_string(img)
            logger.info(f"✅ Extracted {len(text)} chars from image")
            return text if text.strip() else "No text found in image"
        except Exception as e:
            logger.error(f"Image processing failed: {e}")
            raise Exception(f"Cannot process file: {str(e)}")
            
    except Exception as e:
        logger.error(f"Text extraction error: {str(e)}")
        raise Exception(f"Failed to extract text: {str(e)}")


def extract_text_from_pdf(pdf_file):
    """
    Extract text from PDF using different methods.
    """
    try:
        try:
            import pdfplumber
            with pdfplumber.open(pdf_file) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() + "\n"
                logger.info(f"✅ Extracted {len(text)} chars from PDF using pdfplumber")
                return text.strip() if text.strip() else "No text found in PDF"
        except ImportError:
            logger.warning("pdfplumber not installed, trying PyPDF2...")
            import PyPDF2
            pdf = PyPDF2.PdfReader(pdf_file)
            text = ""
            for page in pdf.pages:
                text += page.extract_text() + "\n"
            logger.info(f"✅ Extracted {len(text)} chars from PDF using PyPDF2")
            return text.strip() if text.strip() else "No text found in PDF"
    except Exception as e:
        logger.error(f"PDF extraction failed: {str(e)}")
        # Return empty but don't fail - user can manually enter amount
        return "Unable to extract text from PDF. Please enter details manually."
