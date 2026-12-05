
import chromadb

from pathlib import Path
from hashlib import sha256

from backend.models.schemas import DocumentChunk

from backend.rag.embedding_service import (
    EMBEDDING_MODEL,
    EMBEDDING_DIMENSIONS
)


# Locate the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Persistent vector database storage location
VECTOR_DB_PATH = PROJECT_ROOT / "vector_store"

# Keep embeddings from different models separated
model_identifier = sha256(
    EMBEDDING_MODEL.encode("utf-8")
).hexdigest()[:12]

COLLECTION_NAME = (
    f"research_{model_identifier}_{EMBEDDING_DIMENSIONS}"
)


def get_vector_collection():
    """
    Initialize the persistent ChromaDB vector store
    and return the research document collection.
    """

    # Create storage directory when necessary
    VECTOR_DB_PATH.mkdir(
        parents=True,
        exist_ok=True
    )

    # Initialize a persistent local database
    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_PATH)
    )

    # Create or load the existing collection
    collection = client.get_or_create_collection(

        name=COLLECTION_NAME,

        # We generate our own OpenAI embeddings
        embedding_function=None,

        # Use cosine distance for similarity search
        configuration={
            "hnsw": {
                "space": "cosine"
            }
        }
    )

    return collection


def store_document_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]]
) -> dict:
    """
    Store document chunks, embeddings and metadata
    in the persistent vector database.
    """

    # Validate input
    if not chunks:
        raise ValueError("No document chunks provided.")

    # Each chunk must have a corresponding embedding
    if len(chunks) != len(embeddings):
        raise ValueError(
            "Chunk and embedding counts do not match."
        )

    # Validate vector dimensions
    if any(
        len(vector) != EMBEDDING_DIMENSIONS
        for vector in embeddings
    ):
        raise ValueError("Invalid embedding dimensions.")

    collection = get_vector_collection()

    # Store chunks using consistent identifiers
    collection.upsert(

        ids=[
            chunk.chunk_id
            for chunk in chunks
        ],

        embeddings=embeddings,

        documents=[
            chunk.text
            for chunk in chunks
        ],

        metadatas=[
            {
                "document_id": chunk.document_id,
                "filename": chunk.filename,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
                "word_count": chunk.word_count
            }
            for chunk in chunks
        ]
    )

    # Return storage statistics
    return {
        "status": "success",
        "stored_chunks": len(chunks),
        "total_collection_chunks": collection.count(),
        "embedding_model": EMBEDDING_MODEL,
        "embedding_dimensions": EMBEDDING_DIMENSIONS
    }


def document_exists(document_id: str) -> bool:
    """
    Check whether a document has indexed chunks.
    """

    collection = get_vector_collection()

    result = collection.get(
        where={
            "document_id": document_id
        },
        limit=1,
        include=["metadatas"]
    )

    return bool(result["ids"])


def search_similar_chunks(
    query_embedding: list[float],
    document_id: str,
    limit: int = 5
) -> list[dict]:
    """
    Retrieve the most semantically relevant chunks
    from a specific research document.
    """

    # Validate query embedding dimensions
    if len(query_embedding) != EMBEDDING_DIMENSIONS:

        raise ValueError(
            "Invalid query embedding dimensions."
        )

    # Validate document identifier
    if not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    # Validate retrieval limit
    if not 1 <= limit <= 20:
        raise ValueError(
            "Limit must be between 1 and 20."
        )

    # Load persistent vector collection
    collection = get_vector_collection()

    # Return empty results if no records exist
    if collection.count() == 0:
        return []

    # Search similar vectors from the selected document
    results = collection.query(

        query_embeddings=[query_embedding],

        n_results=min(
            limit,
            collection.count()
        ),

        # Prevent retrieval from unrelated documents
        where={
            "document_id": document_id
        },

        # Retrieve text, metadata and cosine distances
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_chunks = []

    # Extract the results of our single query
    ids = results["ids"][0]
    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    # Process each retrieved chunk
    for index, chunk_id in enumerate(ids):

        metadata = metadatas[index]
        distance = float(distances[index])

        # Convert cosine distance into similarity score
        similarity = 1.0 - distance

        retrieved_chunks.append({

            "chunk_id": chunk_id,

            "document_id": metadata["document_id"],

            "filename": metadata["filename"],

            "page_number": metadata["page_number"],

            "chunk_index": metadata["chunk_index"],

            "text": documents[index],

            "word_count": metadata["word_count"],

            "distance": distance,

            "similarity": similarity
        })

    return retrieved_chunks
