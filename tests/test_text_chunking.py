
from backend.rag.pdf_loader import extract_pdf_text
from backend.rag.text_chunker import chunk_document


# Extract text from the sample research PDF
document = extract_pdf_text("sample.pdf")

# Divide the extracted text into chunks
chunks = chunk_document(
    document,
    chunk_size=180,
    overlap=35
)

print("Total PDF pages:", document["total_pages"])
print("Original words:", document["total_words"])
print("Total chunks:", len(chunks))

# Verify maximum chunk length
print(
    "Maximum chunk size:",
    max(chunk.word_count for chunk in chunks)
)

# Display metadata of the first chunk
first = chunks[0]

print("\nFirst chunk information:")
print("Filename:", first.filename)
print("Page number:", first.page_number)
print("Word count:", first.word_count)

print("\nText preview:")
print(first.text[:300])

# Verify chunk size constraint
assert all(
    chunk.word_count <= 180
    for chunk in chunks
)

print("\nText chunking test passed!")
