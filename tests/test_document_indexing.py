
from backend.rag.document_indexer import index_pdf


# Index the original research PDF
result = index_pdf("sample.pdf")

print("Status:", result["status"])
print("Document ID:", result["document_id"])
print("Filename:", result["filename"])
print("Total pages:", result["total_pages"])
print("Total words:", result["total_words"])
print("Total chunks:", result["total_chunks"])

print(
    "Newly indexed chunks:",
    result["newly_indexed_chunks"]
)

print("Reused chunks:", result["reused_chunks"])
print("Embedding tokens:", result["embedding_tokens"])
print("Already indexed:", result["already_indexed"])

print(
    "Execution time:",
    result["execution_time"],
    "seconds"
)

# Verify complete indexing
assert (
    result["newly_indexed_chunks"]
    + result["reused_chunks"]
    == result["total_chunks"]
)

print("\nDocument indexing test passed!")
