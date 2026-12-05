
import time

from backend.rag.pdf_loader import extract_pdf_text
from backend.rag.text_chunker import chunk_document

from backend.rag.embedding_service import (
    generate_embeddings
)

from backend.rag.vector_store import (
    get_vector_collection,
    store_document_chunks
)


def index_pdf(file_path: str) -> dict:
    """
    Extract, chunk, embed and index a PDF document.

    Existing embeddings are reused to minimize API costs.
    """

    start_time = time.perf_counter()

    # STEP 1: Extract text from the PDF
    document = extract_pdf_text(file_path)

    document_id = document["document_id"]

    # STEP 2: Create overlapping page-wise chunks
    chunks = chunk_document(document)

    if not chunks:
        raise ValueError(
            "No extractable text found in the PDF."
        )

    # STEP 3: Load the persistent vector collection
    collection = get_vector_collection()

    # Retrieve previously indexed chunk identifiers
    existing_records = collection.get(
        where={
            "document_id": document_id
        },
        include=["metadatas"]
    )

    existing_ids = set(existing_records["ids"])

    expected_ids = {
        chunk.chunk_id
        for chunk in chunks
    }

    # Detect records from a different chunking configuration
    if existing_ids - expected_ids:
        raise RuntimeError(
            "Existing document index uses a different "
            "chunking configuration."
        )

    # Identify chunks that still require embeddings
    missing_chunks = [
        chunk for chunk in chunks
        if chunk.chunk_id not in existing_ids
    ]

    reused_chunks = len(chunks) - len(missing_chunks)

    embedding_tokens = 0
    newly_indexed = 0

    # STEP 4: Generate embeddings only for missing chunks
    if missing_chunks:

        texts = [
            chunk.text
            for chunk in missing_chunks
        ]

        embedding_result = generate_embeddings(texts)

        embedding_tokens = (
            embedding_result["total_tokens"]
        )

        # STEP 5: Store generated vectors in ChromaDB
        storage_result = store_document_chunks(
            chunks=missing_chunks,
            embeddings=embedding_result["embeddings"]
        )

        newly_indexed = storage_result["stored_chunks"]

    # STEP 6: Verify that all expected chunks are indexed
    final_records = collection.get(
        where={
            "document_id": document_id
        },
        include=["metadatas"]
    )

    indexed_ids = set(final_records["ids"])

    if indexed_ids != expected_ids:
        raise RuntimeError(
            "Document indexing is incomplete."
        )

    # STEP 7: Measure execution time
    execution_time = round(
        time.perf_counter() - start_time,
        2
    )

    # Return structured indexing statistics
    return {
        "status": "success",

        "document_id": document_id,

        "filename": document["filename"],
        "title": document["title"],

        "total_pages": document["total_pages"],
        "total_words": document["total_words"],

        "total_chunks": len(chunks),
        "newly_indexed_chunks": newly_indexed,
        "reused_chunks": reused_chunks,

        "embedding_tokens": embedding_tokens,

        "already_indexed": not missing_chunks,

        "requires_ocr": document["requires_ocr"],

        "execution_time": execution_time
    }
