from io import BytesIO
from pypdf import PdfReader
from pypdf.errors import PdfReadError


class PDFValidationError(ValueError):
    pass


def validate_pdf_filename(filename: str) -> None:
    if not filename or not filename.lower().endswith(".pdf"):
        raise PDFValidationError("Only PDF files are accepted.")


def extract_pdf_text(content: bytes, max_chars: int) -> str:
    if not content:
        raise PDFValidationError("The uploaded PDF is empty.")
    try:
        reader = PdfReader(BytesIO(content))
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception as exc:
                raise PDFValidationError("Encrypted PDFs are not supported.") from exc
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
        text = "\n".join(text_parts).strip()
    except PdfReadError as exc:
        raise PDFValidationError("The uploaded file is corrupted or is not a valid PDF.") from exc
    except Exception as exc:
        raise PDFValidationError("The uploaded PDF could not be read.") from exc
    if not text:
        raise PDFValidationError("No selectable text was found. Scanned PDFs and OCR are not supported in this MVP.")
    return text[:max_chars]

