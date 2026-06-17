import os
import uuid
from dataclasses import dataclass

import fitz  # PyMuPDF

from app.core.config import settings


@dataclass
class ExtractedDocument:
    title: str
    content: str
    source_path: str


class PDFService:
    """
    Handles PDF file validation and text extraction.
    Uses PyMuPDF (fitz) for fast, reliable extraction including metadata.
    """

    MAX_BYTES = settings.MAX_PDF_SIZE_MB * 1024 * 1024

    def validate(self, filename: str, file_bytes: bytes) -> None:
        if not filename.lower().endswith(".pdf"):
            raise ValueError("Only PDF files are accepted.")
        if len(file_bytes) > self.MAX_BYTES:
            raise ValueError(
                f"File exceeds the maximum allowed size of {settings.MAX_PDF_SIZE_MB} MB."
            )

    def extract(self, filename: str, file_bytes: bytes) -> ExtractedDocument:
        """
        Extracts title and text content from a PDF.
        Title is taken from document metadata; falls back to the filename.
        """
        self.validate(filename, file_bytes)

        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
        except Exception as exc:
            raise ValueError(f"Could not open PDF: {exc}") from exc

        # Prefer metadata title over filename
        metadata = doc.metadata or {}
        title = metadata.get("title") or os.path.splitext(filename)[0]

        pages_text: list[str] = []
        for page in doc:
            text = page.get_text("text")
            if text.strip():
                pages_text.append(text.strip())

        doc.close()

        if not pages_text:
            raise ValueError("The PDF appears to be empty or contains only images (no text layer).")

        content = "\n\n".join(pages_text)

        # Save a copy to disk for audit/re-processing later
        safe_name = f"{uuid.uuid4()}_{filename}"
        save_path = os.path.join(settings.UPLOAD_DIR, safe_name)
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(file_bytes)

        return ExtractedDocument(title=title, content=content, source_path=safe_name)


pdf_service = PDFService()
