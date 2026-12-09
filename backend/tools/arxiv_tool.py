
import re
import time
import requests
import xml.etree.ElementTree as ET

from threading import Lock
from datetime import datetime

from backend.models.schemas import ResearchPaper


# Official arXiv API endpoint
ARXIV_API_URL = "https://export.arxiv.org/api/query"

# XML namespaces
NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom"
}

# Control request intervals within this process
REQUEST_LOCK = Lock()
LAST_REQUEST_TIME = 0.0
MIN_REQUEST_INTERVAL = 3.0


def make_arxiv_request(params: dict) -> bytes:
    """
    Send an arXiv request with controlled request intervals.
    """

    global LAST_REQUEST_TIME

    # Prevent simultaneous requests within this process
    with REQUEST_LOCK:

        elapsed = time.monotonic() - LAST_REQUEST_TIME

        if elapsed < MIN_REQUEST_INTERVAL:
            time.sleep(MIN_REQUEST_INTERVAL - elapsed)

        try:

            response = requests.get(
                ARXIV_API_URL,
                params=params,
                headers={
                    "User-Agent": "VerifiedResearchAssistant/1.0"
                },
                timeout=(5, 25)
            )

        finally:
            LAST_REQUEST_TIME = time.monotonic()

    # Detect rate limiting
    if response.status_code == 429:
        raise RuntimeError("arXiv rate limit reached.")

    # Detect other HTTP errors
    response.raise_for_status()

    return response.content


def search_arxiv(
    query: str,
    limit: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    sort_by: str = "relevance",
    category: str | None = None,
    query_mode: str = "phrase"
) -> list[ResearchPaper]:
    """
    Search arXiv using publication dates,
    categories, keywords and sorting options.
    """

    # Validate search parameters
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    # Remove quotation marks from the user query
    clean_query = query.replace('"', " ").strip()

    if not clean_query:
        raise ValueError("Search query cannot be empty.")

    # Build the search expression
    if query_mode == "phrase":

        search_query = f'all:"{clean_query}"'

    elif query_mode == "keywords":

        # Extract individual keywords
        keywords = re.findall(r"\w+", clean_query)

        if not keywords:
            raise ValueError("No valid search keywords.")

        # Require all keywords to be present
        search_query = " AND ".join(
            f'all:"{word}"' for word in keywords
        )

    else:
        raise ValueError("Invalid query mode.")

    # Apply subject category filter
    if category:

        if not re.fullmatch(r"[A-Za-z0-9.-]+", category):
            raise ValueError("Invalid arXiv category.")

        search_query += f" AND cat:{category}"

    # Apply submission date range
    if year_from or year_to:

        start_year = year_from or 1991
        end_year = year_to or datetime.now().year

        if start_year > end_year:
            raise ValueError("Invalid submission year range.")

        start_date = f"{start_year}01010000"
        end_date = f"{end_year}12312359"

        search_query += (
            f" AND submittedDate:"
            f"[{start_date} TO {end_date}]"
        )

    # Supported arXiv sorting methods
    sorting_options = {
        "relevance": "relevance",
        "recent": "submittedDate",
        "updated": "lastUpdatedDate"
    }

    if sort_by not in sorting_options:
        raise ValueError("Invalid sorting option.")

    # Define the API request parameters
    params = {
        "search_query": search_query,
        "start": 0,
        "max_results": limit,
        "sortBy": sorting_options[sort_by],
        "sortOrder": "descending"
    }

    # Retrieve and parse the Atom XML response
    content = make_arxiv_request(params)

    root = ET.fromstring(content)

    papers = []

    for entry in root.findall("atom:entry", NAMESPACES):

        paper_url = entry.findtext(
            "atom:id", "", NAMESPACES
        )

        # Reject invalid API entries
        if "/abs/" not in paper_url:
            raise ValueError("arXiv returned an invalid paper entry.")

        title = entry.findtext(
            "atom:title", "", NAMESPACES
        )

        abstract = entry.findtext(
            "atom:summary", "", NAMESPACES
        )

        published = entry.findtext(
            "atom:published", "", NAMESPACES
        )

        doi = entry.findtext(
            "arxiv:doi", None, NAMESPACES
        )

        journal_reference = entry.findtext(
            "arxiv:journal_ref", None, NAMESPACES
        )

        # Extract authors
        authors = [
            author.findtext("atom:name", "", NAMESPACES)
            for author in entry.findall(
                "atom:author", NAMESPACES
            )
        ]

        # Extract academic categories
        categories = [
            item.get("term")
            for item in entry.findall(
                "atom:category", NAMESPACES
            )
            if item.get("term")
        ]

        # Find the available PDF link
        pdf_url = None

        for link in entry.findall("atom:link", NAMESPACES):

            if link.get("title") == "pdf":
                pdf_url = link.get("href")
                break

        # Convert metadata into our common schema
        paper = ResearchPaper(
            paper_id=paper_url.split("/abs/", 1)[1],
            title=" ".join(title.split()),
            authors=authors,

            year=int(published[:4]) if published else None,

            publication_date=(
                published[:10] if published else None
            ),

            abstract=" ".join(abstract.split()),

            doi=doi,
            url=paper_url,
            pdf_url=pdf_url,

            # arXiv submission metadata
            publisher=None,
            publication_type="preprint",
            journal_reference=journal_reference,
            categories=categories,

            # arXiv does not provide citation counts
            citation_count=None,

            # Free-to-read repository copy
            is_open_access=True,

            source="arXiv",
            retrieval_sources=["arXiv"]
        )

        papers.append(paper)

    return papers
