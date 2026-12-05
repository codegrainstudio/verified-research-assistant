
from hashlib import sha256

from backend.models.schemas import DocumentChunk


# Default chunking configuration
DEFAULT_CHUNK_SIZE = 180
DEFAULT_CHUNK_OVERLAP = 35


def chunk_document(
    document: dict,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP
) -> list[DocumentChunk]:
    """
    Divide extracted PDF text into overlapping chunks
    while preserving document and page information.
    """

    # Validate chunking parameters
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be smaller than chunk size."
        )

    chunks = []

    # Calculate the movement between consecutive chunks
    step_size = chunk_size - overlap

    # Process each PDF page independently
    for page in document["pages"]:

        page_number = page["page_number"]

        # Normalize unnecessary whitespace
        words = page["text"].split()

        if not words:
            continue

        chunk_index = 0

        # Move through page text
        for start in range(
            0,
            len(words),
            step_size
        ):

            # Determine the end position
            end = min(
                start + chunk_size,
                len(words)
            )

            # Extract words belonging to this chunk
            chunk_words = words[start:end]

            chunk_text = " ".join(chunk_words)

            # Generate a consistent chunk identifier
            identifier = (
                f"{document['document_id']}:"
                f"{page_number}:"
                f"{start}:{end}"
            )

            chunk_id = sha256(
                identifier.encode("utf-8")
            ).hexdigest()

            # Create a structured document chunk
            chunk = DocumentChunk(
                chunk_id=chunk_id,

                document_id=document["document_id"],
                filename=document["filename"],

                page_number=page_number,
                chunk_index=chunk_index,

                text=chunk_text,
                word_count=len(chunk_words)
            )

            chunks.append(chunk)

            chunk_index += 1

            # Prevent unnecessary overlapping chunks
            # after reaching the end of the page
            if end >= len(words):
                break

    return chunks
