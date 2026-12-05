
from backend.rag.embedding_service import (
    generate_embeddings
)


# Use short sample texts to minimize API usage
texts = [
    "Deep learning for satellite image classification.",
    "UNet architecture for image segmentation.",
    "Blockchain and smart contract development."
]

result = generate_embeddings(texts)

print("Embedding model:", result["model"])
print("Dimensions:", result["dimensions"])
print("Total embeddings:", result["total_embeddings"])
print("Total tokens:", result["total_tokens"])

# Display the first five numerical values
print(
    "First vector preview:",
    result["embeddings"][0][:5]
)

# Verify output shapes
assert result["total_embeddings"] == len(texts)

assert all(
    len(vector) == result["dimensions"]
    for vector in result["embeddings"]
)

print("\nEmbedding test passed!")
