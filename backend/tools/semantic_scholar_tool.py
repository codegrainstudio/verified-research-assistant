
import os
import requests
from backend.core.http_client import retrying_get
from dotenv import load_dotenv

from backend.models.schemas import ResearchPaper


# Load optional Semantic Scholar API key
load_dotenv()

SEMANTIC_SCHOLAR_API_KEY = os.getenv(
    "SEMANTIC_SCHOLAR_API_KEY"
)

# Official paper search endpoint
SEMANTIC_SCHOLAR_URL = (
    "https://api.semanticscholar.org/graph/v1/paper/search"
)


def search_semantic_scholar(
    query: str,
    limit: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    open_access_only: bool = False
) -> list[ResearchPaper]:
    """
    Retrieve relevant research papers from Semantic Scholar
    and convert them into structured ResearchPaper objects.
    """

    # Validate user input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    # Specify the required research paper fields
    params = {
        "query": query,
        "limit": limit,
        "fields": (
            "paperId,title,authors,year,abstract,"
            "externalIds,url,openAccessPdf,"
            "citationCount,isOpenAccess,"
            "publicationDate,venue"
        )
    }

    # Apply publication year filters
    if year_from or year_to:
        params["year"] = (
            f"{year_from or ''}-{year_to or ''}"
        )

    # Apply open-access filter
    if open_access_only:
        params["openAccessPdf"] = ""

    # Use an API key if available
    headers = {}

    if SEMANTIC_SCHOLAR_API_KEY:
        headers["x-api-key"] = SEMANTIC_SCHOLAR_API_KEY

    # Send search request
    response = retrying_get(
        SEMANTIC_SCHOLAR_URL,
        params=params,
        headers=headers,
        timeout=(5, 20)
    )

    # Handle API rate limits
    if response.status_code == 429:
        raise RuntimeError(
            "Semantic Scholar rate limit reached. "
            "Try again later or configure an API key."
        )

    # Detect other HTTP errors
    response.raise_for_status()

    # Convert API response into a Python dictionary
    data = response.json()

    papers = []

    # Process each retrieved research paper
    for item in data.get("data", []):

        # Extract external identifiers such as DOI
        external_ids = item.get("externalIds") or {}

        # Extract open-access PDF information
        pdf_info = item.get("openAccessPdf") or {}

        # Skip records without essential metadata
        if not item.get("paperId") or not item.get("title"):
            continue

        # Convert metadata into our common schema
        paper = ResearchPaper(
            paper_id=item["paperId"],
            title=item["title"],
            authors=[
                author["name"]
                for author in (item.get("authors") or [])
                if author.get("name")
            ],
            year=item.get("year"),
            abstract=item.get("abstract") or "",
            doi=external_ids.get("DOI"),
            url=item.get("url"),
            pdf_url=pdf_info.get("url"),
            citation_count=item.get("citationCount"),
            citation_count_source="Semantic Scholar" if item.get("citationCount") is not None else None,
is_open_access=item.get("isOpenAccess"),
publication_date=item.get("publicationDate"),
journal=item.get("venue"),
source="Semantic Scholar",
retrieval_sources=["Semantic Scholar"]
        )

        papers.append(paper)

    return papers
