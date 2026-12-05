
from backend.rag import vector_store

from backend.rag.embedding_service import (
    EMBEDDING_DIMENSIONS
)

from backend.rag.vector_store import (
    search_similar_chunks
)


# Reuse our previously created test database
vector_store.VECTOR_DB_PATH = (
    vector_store.VECTOR_DB_PATH / "test"
)


# Create a simulated query embedding
query_vector = [0.0] * EMBEDDING_DIMENSIONS

query_vector[0] = 1.0


# Retrieve the most similar document chunks
results = search_similar_chunks(
    query_embedding=query_vector,
    document_id="TEST-DOC-001",
    limit=2
)

print("Retrieved chunks:", len(results))

for index, item in enumerate(results, start=1):

    print(f"\nResult {index}")

    print("Chunk ID:", item["chunk_id"])
    print("Page:", item["page_number"])
    print("Text:", item["text"])

    print(
        "Similarity:",
        round(item["similarity"], 4)
    )


# Verify retrieval accuracy using simulated vectors
assert len(results) == 2

assert results[0]["chunk_id"] == "TEST-CHUNK-001"

assert results[0]["similarity"] > 0.99

assert (
    results[0]["similarity"]
    > results[1]["similarity"]
)

# Verify document isolation
other_results = search_similar_chunks(
    query_embedding=query_vector,
    document_id="UNKNOWN-DOCUMENT",
    limit=2
)

assert len(other_results) == 0

print("\nDocument isolation test passed!")
print("Similarity search test passed!")
