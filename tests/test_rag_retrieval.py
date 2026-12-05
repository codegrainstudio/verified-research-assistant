
from backend.rag.pdf_loader import extract_pdf_text

from backend.rag.retrieval_service import (
    retrieve_document_evidence
)


# Identify the previously indexed research PDF
document = extract_pdf_text("sample.pdf")

document_id = document["document_id"]

# Ask a question related to the actual research paper
query = (
    "What is the proposed IRUNet architecture "
    "and how does it classify Sentinel-2 imagery?"
)

result = retrieve_document_evidence(
    query=query,
    document_id=document_id,
    limit=5
)

print("Status:", result["status"])
print("Query:", result["query"])
print("Retrieved evidence:", result["total_results"])
print("Embedding tokens:", result["embedding_tokens"])

print(
    "Execution time:",
    result["execution_time"],
    "seconds"
)

# Display retrieved evidence with page references
for index, (evidence, details) in enumerate(
    zip(
        result["evidence"],
        result["retrieval_details"]
    ),
    start=1
):

    print(f"\nRESULT {index}")
    print("-" * 40)

    print("Source:", evidence.source_title)
    print("Page:", evidence.page_number)
    print("Similarity:", details["similarity"])

    print("Evidence preview:")
    print(evidence.passage[:250])

# Verify that evidence was retrieved
assert result["total_results"] > 0

assert all(
    item.source_id == document_id
    for item in result["evidence"]
)

print("\nRAG evidence retrieval test passed!")
