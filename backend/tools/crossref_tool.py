
import requests
from backend.core.http_client import retrying_get
from urllib.parse import quote

from backend.models.schemas import ResearchPaper


# Official Crossref API endpoint
CROSSREF_API_URL = "https://api.crossref.org/works"

# Identify common non-research content
EXCLUDED_TITLES = {
    "acknowledgments",
    "acknowledgements",
    "preface",
    "foreword",
    "table of contents",
    "index",
    "copyright",
    "editorial"
}

# Publication types supported by our research search
ALLOWED_TYPES = {
    "journal-article",
    "proceedings-article",
    "posted-content",
    "book-chapter"
}


def parse_crossref_paper(item: dict) -> ResearchPaper:
    """
    Convert Crossref metadata into our common
    ResearchPaper schema.
    """

    # Extract publication title
    titles = item.get("title") or []

    # Extract journal or conference name
    journals = item.get("container-title") or []

    # Extract author names
    authors = []

    for author in item.get("author", []):

        name = " ".join(
            part for part in [
                author.get("given"),
                author.get("family")
            ] if part
        )

        if name:
            authors.append(name)

    # Extract publication date
    published = item.get("published") or {}
    date_parts = published.get("date-parts") or [[]]
    parts = date_parts[0]

    year = parts[0] if parts else None

    # Preserve the available date precision
    publication_date = "-".join(
        str(part).zfill(2) for part in parts
    ) if parts else None

    # Return standardized metadata
    return ResearchPaper(
        paper_id=item["DOI"],
        title=titles[0] if titles else "",
        authors=authors,
        year=year,
        doi=item["DOI"],
        url=item.get("URL"),
        source="Crossref",

        # Enhanced publication metadata
        publisher=item.get("publisher"),
        journal=journals[0] if journals else None,
        publication_type=item.get("type"),
        publication_date=publication_date,

        # Number of citations indexed by Crossref
        citation_count=item.get("is-referenced-by-count"),
        	citation_count_source="Crossref" if item.get("is-referenced-by-count") is not None else None,

        # Unknown unless verified by another source
        is_open_access=None,

        retrieval_sources=["Crossref"]
    )


def verify_doi(doi: str) -> ResearchPaper | None:
    """
    Verify a DOI and retrieve its registered metadata.
    """

    doi = doi.strip()
    doi = doi.removeprefix("https://doi.org/")
    doi = doi.removeprefix("http://doi.org/")

    if not doi:
        raise ValueError("DOI cannot be empty.")

    encoded_doi = quote(doi, safe="/")

    response = retrying_get(
        f"{CROSSREF_API_URL}/{encoded_doi}",
        headers={
            "User-Agent": "VerifiedResearchAssistant/1.0"
        },
        timeout=(5, 20)
    )

    if response.status_code == 404:
        return None

    if response.status_code == 429:
        raise RuntimeError("Crossref rate limit reached.")

    response.raise_for_status()

    item = response.json()["message"]

    # Use the common metadata parser
    return parse_crossref_paper(item)



def search_crossref(
    query: str,
    limit: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    sort_by: str = "relevance",
    publication_type: str | None = None
) -> list[ResearchPaper]:
    """
    Search academic publications using advanced
    date, publication type and sorting filters.
    """

    # Validate search input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    # Define supported sorting options
    sorting_options = {
        "relevance": "score",
        "recent": "published",
        "citations": "is-referenced-by-count"
    }

    if sort_by not in sorting_options:
        raise ValueError("Invalid sorting option.")

    # Define API search parameters
    # Retrieve relevant candidates before applying local sorting
    params = {
    "query.bibliographic": query,
    "rows": min(limit * 3, 60),
    "sort": "score",
    "order": "desc"
}

    # Store selected search filters
    filters = []

    # Filter by starting publication year
    if year_from:
        filters.append(
            f"from-pub-date:{year_from}-01-01"
        )

    # Filter by ending publication year
    if year_to:
        filters.append(
            f"until-pub-date:{year_to}-12-31"
        )

    # Filter by publication type
    if publication_type:

        if publication_type not in ALLOWED_TYPES:
            raise ValueError("Unsupported publication type.")

        filters.append(f"type:{publication_type}")

    # Combine filters into the API request
    if filters:
        params["filter"] = ",".join(filters)

    # Send the request to Crossref
    response = retrying_get(
        CROSSREF_API_URL,
        params=params,
        headers={
            "User-Agent": "VerifiedResearchAssistant/1.0"
        },
        timeout=(5, 15)
    )

    # Detect API rate limits
    if response.status_code == 429:
        raise RuntimeError("Crossref rate limit reached.")

    # Detect other HTTP errors
    response.raise_for_status()

    # Extract academic publication records
    items = response.json()["message"]["items"]

    papers = []

    for item in items:

        titles = item.get("title") or []

        # Skip incomplete records
        if not titles or not item.get("DOI"):
            continue

        # Normalize title
        title = titles[0].strip().lower()
        title = title.rstrip(".:")

        # Exclude non-research content
        if title in EXCLUDED_TITLES:
            continue

        # Keep supported publication types
        if item.get("type") not in ALLOWED_TYPES:
            continue

        # Convert metadata into our common schema
        paper = parse_crossref_paper(item)

        papers.append(paper)

            # Normalize the research query into keywords
    query_words = set(query.lower().split())

    # Remove weakly related results using title keyword overlap
    relevant_papers = []

    for paper in papers:

        title_words = set(
            paper.title.lower().replace("-", " ").split()
        )

        matched_words = query_words & title_words

        relevance = len(matched_words) / len(query_words)

        if relevance >= 0.6:
            relevant_papers.append(paper)

    # Apply sorting only to relevant candidates
    if sort_by == "citations":

        relevant_papers.sort(
            key=lambda paper: (
    paper.citation_count
    if paper.citation_count is not None
    else -1
),
            reverse=True
        )

    elif sort_by == "recent":

        relevant_papers.sort(
            key=lambda paper: paper.publication_date or "",
            reverse=True
        )

    return relevant_papers[:limit]

