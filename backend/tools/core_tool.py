import os
import requests
from backend.core.http_client import retrying_get

from dotenv import load_dotenv

from backend.models.schemas import ResearchPaper

load_dotenv()


CORE_API_URL = (
    "https://api.core.ac.uk/v3/search/outputs"
)


def search_core(
    query: str,
    limit: int = 15,
    year_from: int | None = None,
    year_to: int | None = None,
    open_access_only: bool = False
) -> list[ResearchPaper]:

    """Retrieve research outputs from CORE."""

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    # Retrieve optional API credentials
    api_key = os.getenv("CORE_API_KEY")

    if not api_key:
        raise RuntimeError("CORE_API_KEY is not configured.")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "VerifiedResearchAssistant/1.0"
    }

    params = {
        "q": query,
        "limit": limit
    }

    # Execute research search
    response = retrying_get(
        CORE_API_URL,
        params=params,
        headers=headers,
        timeout=(5, 20)
    )

    if response.status_code == 429:
        raise RuntimeError("CORE rate limit reached.")

    response.raise_for_status()

    papers = []

    for item in response.json().get("results", []):

        title = item.get("title")

        record_id = item.get("id")

        if not title or not record_id:
            continue

        # Extract publication year
        year_text = str(
            item.get("yearPublished") or ""
        )

        year = (
            int(year_text)
            if year_text.isdigit()
            else None
        )

        # Apply publication year filters
        if year_from and (
            year is None or year < year_from
        ):
            continue

        if year_to and (
            year is None or year > year_to
        ):
            continue

        # Preserve available author names
        authors = []

        for author in item.get("authors") or []:

            if isinstance(author, dict):

                name = author.get("name")

            else:

                name = str(author)

            if name:
                authors.append(name)

        # Retrieve available download link
        pdf_url = item.get("downloadUrl") or None

        # Do not assume open access from metadata alone
        oa_status = True if pdf_url else None

        if open_access_only and oa_status is not True:
            continue

        # Normalize CORE publication type
        publication_type = item.get("documentType")

        if isinstance(publication_type, list):
            publication_type = ", ".join(
                value.strip()
                for value in publication_type
                if isinstance(value, str) and value.strip()
            ) or None

        elif not isinstance(publication_type, str):
            publication_type = None

        paper = ResearchPaper(
            paper_id=f"CORE:{record_id}",
            title=title,
            authors=authors,
            year=year,
            abstract=item.get("abstract") or "",
            doi=item.get("doi") or None,
            url=f"https://core.ac.uk/outputs/{record_id}",
            pdf_url=pdf_url,
            publisher=item.get("publisher"),
            is_open_access=oa_status,
            publication_type=publication_type,
            source="CORE",
            retrieval_sources=["CORE"]
        )

        papers.append(paper)

    return papers[:limit]