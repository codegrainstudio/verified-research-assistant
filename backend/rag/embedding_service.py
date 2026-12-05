
import os

from openai import OpenAI
from dotenv import load_dotenv


# Load environment configuration
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small"
)

EMBEDDING_DIMENSIONS = int(
    os.getenv("EMBEDDING_DIMENSIONS", "512")
)

# Process multiple chunks in a single API request
EMBEDDING_BATCH_SIZE = 32


def generate_embeddings(texts: list[str]) -> dict:
    """
    Generate semantic embeddings for multiple text passages.
    """

    # Validate API configuration
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is missing.")

    # Validate input texts
    if not texts:
        raise ValueError("No texts provided for embedding.")

    if any(not text.strip() for text in texts):
        raise ValueError("Empty text cannot be embedded.")

    # Initialize OpenAI client
    client = OpenAI(
        api_key=OPENAI_API_KEY,
        timeout=60.0,
        max_retries=2
    )

    embeddings = []
    total_tokens = 0

    # Process texts in smaller batches
    for start in range(
        0,
        len(texts),
        EMBEDDING_BATCH_SIZE
    ):

        batch = texts[
            start:start + EMBEDDING_BATCH_SIZE
        ]

        # Generate embedding vectors
        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=batch,
            dimensions=EMBEDDING_DIMENSIONS,
            encoding_format="float"
        )

        # Preserve the original input order
        ordered_data = sorted(
            response.data,
            key=lambda item: item.index
        )

        for item in ordered_data:

            embeddings.append(item.embedding)

        # Track actual embedding token usage
        total_tokens += response.usage.total_tokens

    return {
        "model": EMBEDDING_MODEL,
        "dimensions": EMBEDDING_DIMENSIONS,
        "embeddings": embeddings,
        "total_embeddings": len(embeddings),
        "total_tokens": total_tokens
    }


def generate_query_embedding(query: str) -> list[float]:
    """
    Generate a semantic vector for a research question.
    """

    result = generate_embeddings([query])

    return result["embeddings"][0]
