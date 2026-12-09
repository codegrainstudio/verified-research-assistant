
import requests
from backend.core.http_client import retrying_get
import re
from html import unescape

from backend.models.schemas import ResearchPaper


# Official Europe PMC search endpoint
EUROPE_PMC_API_URL = (
    "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
)


def clean_abstract(text: str) -> str:
    """
    Remove HTML tags and clean abstract text.
    """

    text = re.sub(r"<[^>]+>", " ", text)

    return " ".join(unescape(text).split())


def search_europe_pmc(
    query: str,
    limit: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    open_access_only: bool = False
) -> list[ResearchPaper]:
    """
    Search Europe PMC and return structured
    biomedical research papers.
    """

    # Validate search input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    # Build the search query
    search_query = f"({query})"

    # Apply publication date filter
    if year_from or year_to:

        start_year = year_from or 1900
        end_year = year_to or 3000

        search_query += (
            f" AND FIRST_PDATE:"
            f"[{start_year}-01-01 TO {end_year}-12-31]"
        )

    # Filter open-access articles if requested
    if open_access_only:
        search_query += " AND OPEN_ACCESS:Y"

    # Request complete publication metadata
    params = {
        "query": search_query,
        "format": "json",
        "resultType": "core",
        "pageSize": limit
    }

    # Send API request
    response = retrying_get(
        EUROPE_PMC_API_URL,
        params=params,
        headers={
            "User-Agent": "VerifiedResearchAssistant/1.0"
        },
        timeout=(5, 25)
    )

    # Handle API rate limits
    if response.status_code == 429:
        raise RuntimeError("Europe PMC rate limit reached.")

    response.raise_for_status()

    # Extract publication records
    data = response.json()

    items = data.get(
        "resultList", {}
    ).get("result", [])

    papers = []

    for item in items:

        record_id = item.get("id")
        record_source = item.get("source")
        title = item.get("title")

        if not record_id or not title or not record_source:
            continue

        # Extract author names
        authors = []

        author_list = item.get("authorList") or {}

        for author in author_list.get("author", []):

            name = author.get("fullName")

            if name:
                authors.append(name)

        # Extract journal information
        journal_info = item.get("journalInfo") or {}
        journal_data = journal_info.get("journal") or {}

        journal = (
            journal_data.get("title")
            or item.get("journalTitle")
        )

        # Extract publication year
        year_text = str(item.get("pubYear") or "")

        year = int(year_text) if year_text.isdigit() else None

        # Extract publication type
        pub_types = item.get("pubTypeList") or {}
        publication_types = pub_types.get("pubType") or []

        publication_type = (
            publication_types[0] if publication_types else None
        )

        # Identify open-access status
        oa_status = item.get("isOpenAccess")

        if oa_status == "Y":
            is_open_access = True
        elif oa_status == "N":
            is_open_access = False
        else:
            is_open_access = None

        # Extract an explicitly open-access PDF link
        pdf_url = None

        full_text = item.get("fullTextUrlList") or {}

        for link in full_text.get("fullTextUrl", []):

            if (
                link.get("documentStyle", "").lower() == "pdf"
                and link.get("availabilityCode") == "OA"
            ):
                pdf_url = link.get("url")
                break

        # Convert metadata into our common schema
        paper = ResearchPaper(
            paper_id=f"{record_source}:{record_id}",
            title=title,
            authors=authors,
            year=year,

            abstract=clean_abstract(
                item.get("abstractText") or ""
            ),

            doi=item.get("doi"),

            url=(
                f"https://europepmc.org/article/"
                f"{record_source}/{record_id}"
            ),

            pdf_url=pdf_url,
            journal=journal,
            publication_type=publication_type,

            publication_date=item.get(
                "firstPublicationDate"
            ),

            citation_count=item.get("citedByCount"),
            citation_count_source="Europe PMC" if item.get("citedByCount") is not None else None,
            is_open_access=is_open_access,

            source="Europe PMC",
            retrieval_sources=["Europe PMC"]
        )

        papers.append(paper)

    return papers
