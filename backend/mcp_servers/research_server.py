
from fastmcp import FastMCP

# Import our existing research services and tools
from backend.services.research_service import (
    search_research_papers
)

from backend.tools.crossref_tool import verify_doi
from backend.tools.tavily_tool import search_web

from backend.core.publishers import (
    get_available_publishers
)

from backend.rag.retrieval_service import (
    retrieve_document_evidence
)
# Initialize our custom MCP server
mcp = FastMCP("Verified Research Assistant")


# TOOL 1: Academic research paper discovery
@mcp.tool
def search_papers(
    query: str,
    limit: int = 10,
    sources: list[str] | None = None,
    publisher: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    open_access_only: bool = False,
    sort_by: str = "relevance"
) -> dict:
    """
Search academic research papers using arXiv,
OpenAlex, Crossref, PubMed, Europe PMC,
Semantic Scholar, CORE and DataCite.

Supports source selection, publisher filtering,
publication years, open-access filtering,
metadata merging and relevance-based ranking.
"""

    # Execute our existing unified research engine
    result = search_research_papers(
        query=query,
        limit=limit,
        sources=sources,
        publisher=publisher,
        year_from=year_from,
        year_to=year_to,
        open_access_only=open_access_only,
        sort_by=sort_by,
        parallel=True
    )

    # Convert Pydantic objects into JSON-compatible data
    result["papers"] = [
        paper.model_dump(mode="json")
        for paper in result["papers"]
    ]

    return result


# TOOL 2: DOI and citation metadata verification
@mcp.tool
def verify_citation(doi: str) -> dict:
    """
    Look up a DOI in Crossref and return its
    registered publication metadata.
    """

    paper = verify_doi(doi)

    if paper is None:
        return {
            "found": False,
            "doi": doi,
            "message": "DOI not found in Crossref."
        }

    return {
        "found": True,
        "paper": paper.model_dump(mode="json")
    }


# TOOL 3: General web evidence retrieval
@mcp.tool
def search_web_evidence(
    query: str,
    limit: int = 5
) -> dict:
    """
    Search the web for relevant information
    and return source URLs and evidence passages.
    """

    evidence = search_web(
        query=query,
        limit=limit
    )

    return {
        "query": query,
        "total_results": len(evidence),
        "evidence": [
            item.model_dump(mode="json")
            for item in evidence
        ]
    }


# TOOL 4: Retrieve supported academic publishers
@mcp.tool
def get_publishers() -> list[str]:
    """
    Return the academic publishers available
    for publisher-specific research searches.
    """

    return get_available_publishers()


# TOOL 5: Search uploaded research documents
@mcp.tool
def search_document(
    query: str,
    document_id: str,
    limit: int = 5
) -> dict:
    """
    Retrieve semantically relevant evidence from an
    already indexed research PDF.

    Returns original source passages, PDF page numbers
    and semantic similarity scores.
    """

    # Execute our existing RAG retrieval service
    result = retrieve_document_evidence(
        query=query,
        document_id=document_id,
        limit=limit
    )

    # Convert Pydantic objects into JSON-compatible data
    result["evidence"] = [
        item.model_dump(mode="json")
        for item in result["evidence"]
    ]

    return result


# Start the MCP server using standard input/output
if __name__ == "__main__":
    mcp.run(transport="stdio")
