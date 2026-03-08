class PdfTextExtractionError(Exception):
    """Raised when PDF text extraction fails (e.g., scanned PDF with no text layer)."""
    pass
