
from backend.models.schemas import DocumentChunk

from backend.rag.embedding_service import (
    EMBEDDING_DIMENSIONS
)

from backend.rag.vector_store import (
    store_document_chunks,
    document_exists
)

from backend.rag import vector_store


# Use an isolated test database
vector_store.VECTOR_DB_PATH = (
    vector_store.VECTOR_DB_PATH / "test"
)


# Create simulated document chunks
chunks = [
    DocumentChunk(
        chunk_id="TEST-CHUNK-001",
        document_id="TEST-DOC-001",
        filename="test.pdf",
        page_number=1,
        chunk_index=0,
        text="Deep learning for satellite image classification.",
        word_count=7
    ),
    DocumentChunk(
        chunk_id="TEST-CHUNK-002",
        document_id="TEST-DOC-001",
        filename="test.pdf",
        page_number=2,
        chunk_index=0,
        text="UNet architecture for image segmentation.",
        word_count=5
    )
]


# Generate simulated vectors for offline testing
vector1 = [0.0] * EMBEDDING_DIMENSIONS
vector2 = [0.0] * EMBEDDING_DIMENSIONS

vector1[0] = 1.0
vector2[1] = 1.0


# Store test chunks
result = store_document_chunks(
    chunks,
    [vector1, vector2]
)

print("Status:", result["status"])
print("Stored chunks:", result["stored_chunks"])

print(
    "Total database chunks:",
    result["total_collection_chunks"]
)

print(
    "Embedding dimensions:",
    result["embedding_dimensions"]
)

# Check whether the document is available
exists = document_exists("TEST-DOC-001")

print("Document exists:", exists)

assert result["stored_chunks"] == 2
assert result["total_collection_chunks"] == 2
assert exists is True

print("\nVector storage test passed!")
