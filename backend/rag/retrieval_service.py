
import time

from backend.models.schemas import Evidence

from backend.rag.embedding_service import (
    generate_embeddings
)

from backend.rag.vector_store import (
    document_exists,
    search_similar_chunks
)


def retrieve_document_evidence(
    query: str,
    document_id: str,
    limit: int = 5
) -> dict:
    """
    Retrieve semantically relevant evidence from
    an indexed research document.
    """

    start_time = time.perf_counter()

    # Validate the research question
    if not query.strip():
        raise ValueError("Research query cannot be empty.")

    # Validate document identification
    if not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    # Validate retrieval limit
    if not 1 <= limit <= 20:
        raise ValueError(
            "Limit must be between 1 and 20."
        )

    # Check whether the document is indexed
    # before making an embedding API request
    if not document_exists(document_id):

        raise ValueError(
            "Document is not indexed in the vector database."
        )

    # STEP 1: Generate a query embedding
    embedding_result = generate_embeddings([query])

    query_embedding = (
        embedding_result["embeddings"][0]
    )

    embedding_tokens = (
        embedding_result["total_tokens"]
    )

    # STEP 2: Retrieve semantically relevant chunks
    retrieved_chunks = search_similar_chunks(
        query_embedding=query_embedding,
        document_id=document_id,
        limit=limit
    )

    evidence_list = []
    retrieval_details = []

    # STEP 3: Convert chunks into evidence objects
    for chunk in retrieved_chunks:

        evidence_id = f"PDF-{chunk['chunk_id']}"

        evidence = Evidence(
            evidence_id=evidence_id,

            source_id=chunk["document_id"],

            source_title=chunk["filename"],

            passage=chunk["text"],

            # Local documents do not require public URLs
            source_url=None,

            page_number=chunk["page_number"],

            source_kind="uploaded_pdf"
            
        )

        evidence_list.append(evidence)

        # Preserve retrieval and relevance metadata
        retrieval_details.append({
            "evidence_id": evidence_id,
            "chunk_id": chunk["chunk_id"],
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"],
            "word_count": chunk["word_count"],

            "similarity": round(
                chunk["similarity"], 4
            )
        })

    # STEP 4: Measure total retrieval time
    execution_time = round(
        time.perf_counter() - start_time,
        2
    )

    # Return standardized RAG evidence
    return {
        "status": (
            "success" if evidence_list
            else "no_results"
        ),

        "query": query,
        "document_id": document_id,

        "total_results": len(evidence_list),

        "embedding_tokens": embedding_tokens,

        "execution_time": execution_time,

        "evidence": evidence_list,

        "retrieval_details": retrieval_details
    }
