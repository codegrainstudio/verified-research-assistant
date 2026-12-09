
import os
import requests
from dotenv import load_dotenv

from backend.models.schemas import ResearchPaper

from backend.core.http_client import retrying_get
# Load optional OpenAlex API key
load_dotenv()

OPENALEX_API_KEY = os.getenv("OPENALEX_API_KEY")

OPENALEX_API_URL = "https://api.openalex.org/works"
PUBLISHERS_API_URL = "https://api.openalex.org/publishers"


def make_openalex_request(url: str, params: dict) -> dict:
    """
    Reusable function for sending OpenAlex API requests.
    """

    params = params.copy()

    if OPENALEX_API_KEY:
        params["api_key"] = OPENALEX_API_KEY

    response = retrying_get(
        url,
        params=params,
        timeout=(5, 20)
    )

    if response.status_code == 429:
        raise RuntimeError("OpenAlex rate limit reached.")

    if not response.ok:
        raise RuntimeError(
            f"OpenAlex API returned HTTP {response.status_code}"
        )

    return response.json()


def reconstruct_abstract(inverted_index: dict | None) -> str:
    """
    Convert an abstract inverted index into readable text.
    """

    if not inverted_index:
        return ""

    words = []

    for word, positions in inverted_index.items():
        for position in positions:
            words.append((position, word))

    words.sort(key=lambda item: item[0])

    return " ".join(word for position, word in words)


def find_publishers(name: str) -> list[dict]:
    """
    Find publisher IDs using their names.
    """

    if not name.strip():
        raise ValueError("Publisher name cannot be empty.")

    data = make_openalex_request(
        PUBLISHERS_API_URL,
        {
            "search": name,
            "per-page": 5,
            "select": "id,display_name"
        }
    )

    return data.get("results", [])


def search_openalex(
    query: str,
    limit: int = 15,
    publisher_id: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    open_access_only: bool = False,
    sort_by: str = "relevance"
) -> list[ResearchPaper]:
    """
    Search academic papers with optional publisher,
    publication year, open-access and sorting filters.
    """

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    # Define the metadata fields required by our application
    params = {
        "search": query,
        "per-page": limit,
        "select": (
            "id,title,publication_year,publication_date,"
            "doi,authorships,abstract_inverted_index,"
            "primary_location,best_oa_location,"
            "type,cited_by_count,open_access"
        )
    }

   
    # Store all selected search filters
    filters = []

    # Apply publisher filter
    if publisher_id:

        publisher_id = publisher_id.rstrip("/").split("/")[-1]

        if not (
            publisher_id.startswith("P")
            and publisher_id[1:].isdigit()
        ):
            raise ValueError("Invalid OpenAlex publisher ID.")

        filters.append(
            "primary_location.source."
            f"host_organization_lineage:{publisher_id}"
        )

    # Validate publication year range
    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    # Filter by starting publication year
    if year_from:
        filters.append(
            f"from_publication_date:{year_from}-01-01"
        )

    # Filter by ending publication year
    if year_to:
        filters.append(
            f"to_publication_date:{year_to}-12-31"
        )

    # Include only open-access papers if requested
    if open_access_only:
        filters.append("open_access.is_oa:true")

    # Combine all selected filters
    if filters:
        params["filter"] = ",".join(filters)

    # Define supported sorting options
    sorting_options = {
        "relevance": "relevance_score:desc",
        "recent": "publication_date:desc",
        "citations": "cited_by_count:desc"
    }

    if sort_by not in sorting_options:
        raise ValueError("Invalid sorting option.")

    # Apply selected sorting method
    params["sort"] = sorting_options[sort_by]


    data = make_openalex_request(
        OPENALEX_API_URL,
        params
    )

    papers = []

    for item in data.get("results", []):

        if not item.get("id") or not item.get("title"):
            continue

        # Extract publication and access locations
        primary_location = item.get("primary_location") or {}
        oa_location = item.get("best_oa_location") or {}

        source_info = primary_location.get("source") or {}

        open_access = item.get("open_access") or {}

        # Normalize DOI
        doi = item.get("doi")

        if doi:
            doi = doi.removeprefix("https://doi.org/")

        # Extract author names
        authors = []

        for authorship in item.get("authorships", []):

            author = authorship.get("author") or {}

            if author.get("display_name"):
                authors.append(author["display_name"])

        # Distinguish publishers from repository hosts
        host_id = source_info.get("host_organization") or ""

        publisher = None

        if host_id.split("/")[-1].startswith("P"):
            publisher = source_info.get(
                "host_organization_name"
            )

        # Create a structured research paper object
        paper = ResearchPaper(
            paper_id=item["id"].split("/")[-1],
            title=item["title"],
            authors=authors,

            year=item.get("publication_year"),
            publication_date=item.get("publication_date"),

            abstract=reconstruct_abstract(
                item.get("abstract_inverted_index")
            ),

            doi=doi,

            url=(
                primary_location.get("landing_page_url")
                or item["id"]
            ),

            pdf_url=oa_location.get("pdf_url"),

            # Enhanced publication metadata
            publisher=publisher,
            journal=source_info.get("display_name"),
            publication_type=item.get("type"),
            citation_count=item.get("cited_by_count"),
            	citation_count_source="OpenAlex" if item.get("cited_by_count") is not None else None,
            is_open_access=open_access.get("is_oa"),

            source="OpenAlex",
            retrieval_sources=["OpenAlex"]
        )

        papers.append(paper)

    return papers
