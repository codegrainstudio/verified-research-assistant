
import pymupdf

from pathlib import Path
from hashlib import sha256


# Limit document size for local resource management
MAX_PDF_SIZE_MB = 30
MAX_PDF_PAGES = 300


def extract_pdf_text(file_path: str) -> dict:
    """
    Extract page-wise text and metadata from a PDF document.
    """

    # Convert the file path into a Path object
    path = Path(file_path)

    # Validate file availability
    if not path.is_file():
        raise FileNotFoundError("PDF file not found.")

    # Validate file extension
    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    # Calculate file size in megabytes
    file_size_mb = path.stat().st_size / (1024 * 1024)

    if file_size_mb > MAX_PDF_SIZE_MB:
        raise ValueError("PDF exceeds the allowed file size.")

    # Generate a unique document identifier
    document_id = sha256(
        path.read_bytes()
    ).hexdigest()

    pages = []
    empty_pages = []

    # Open the PDF document
    with pymupdf.open(str(path)) as document:

        # Check whether the file is a valid PDF
        if not document.is_pdf:
            raise ValueError("Invalid PDF document.")

        # Reject password-protected documents
        if document.needs_pass:
            raise ValueError("Password-protected PDF.")

        # Validate the document page count
        if len(document) > MAX_PDF_PAGES:
            raise ValueError("PDF exceeds the page limit.")

        total_pages = len(document)

        # Extract available document metadata
        metadata = document.metadata or {}

        # Process each PDF page separately
        for index, page in enumerate(document):

            # Extract text in approximate reading order
            text = page.get_text(
                "text",
                sort=True
            ).strip()

            page_number = index + 1

            # Identify pages without extractable text
            if not text:

                empty_pages.append(page_number)
                continue

            # Preserve page numbers for evidence verification
            pages.append({
                "page_number": page_number,
                "text": text,
                "word_count": len(text.split())
            })

    # Combine extracted text
    full_text = "\n\n".join(
        page["text"] for page in pages
    )

    # Return structured document information
    return {
        "document_id": document_id,
        "filename": path.name,
        "file_size_mb": round(file_size_mb, 3),
        "title": metadata.get("title") or path.stem,
        "author": metadata.get("author"),
        "total_pages": total_pages,
        "extracted_pages": len(pages),
        "empty_pages": empty_pages,
        "total_words": len(full_text.split()),
        "requires_ocr": bool(empty_pages),
        "pages": pages,
        "full_text": full_text
    }
