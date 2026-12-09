import requests
from backend.core.http_client import retrying_get
import re

from html import unescape

from backend.models.schemas import ResearchPaper


DATACITE_API_URL = "https://api.datacite.org/dois"


def search_datacite(
    query: str,
    limit: int = 15,
    year_from: int | None = None,
    year_to: int | None = None
) -> list[ResearchPaper]:

    """Search scholarly records registered with DataCite."""

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    # Restrict search to text-based scholarly publications
    search_query = (
        f"({query}) AND "
        "(types.resourceTypeGeneral:Text OR "
        "types.resourceTypeGeneral:JournalArticle OR "
        "types.resourceTypeGeneral:ConferencePaper OR "
        "types.resourceTypeGeneral:Preprint OR "
        "types.resourceTypeGeneral:Dissertation)"
    )

    if year_from or year_to:

        start = year_from or "*"
        end = year_to or "*"

        search_query += (
            f" AND publicationYear:[{start} TO {end}]"
        )

    params = {
        "query": search_query,
        "page[size]": limit
    }

    response = retrying_get(
        DATACITE_API_URL,
        params=params,
        headers={
            "User-Agent": "VerifiedResearchAssistant/1.0"
        },
        timeout=(5, 20)
    )

    if response.status_code == 429:
        raise RuntimeError("DataCite rate limit reached.")

    response.raise_for_status()

    papers = []

    for item in response.json().get("data", []):

        attributes = item.get("attributes") or {}

        doi = attributes.get("doi")

        titles = attributes.get("titles") or []

        title = next(
            (
                entry.get("title")
                for entry in titles
                if entry.get("title")
            ),
            None
        )

        if not doi or not title:
            continue

        # Extract original author names
        authors = []

        for creator in attributes.get("creators") or []:

            given = creator.get("givenName")

            family = creator.get("familyName")

            name = " ".join(
                part for part in [given, family]
                if part
            )

            name = name or creator.get("name")

            if name:
                authors.append(name)

        # Extract registered abstract
        abstract = ""

        for description in (
            attributes.get("descriptions") or []
        ):

            if description.get("descriptionType") == "Abstract":

                abstract = description.get(
                    "description", ""
                )

                break

        abstract = unescape(
            re.sub(r"<[^>]+>", " ", abstract)
        )

        publication_types = attributes.get("types") or {}

        paper = ResearchPaper(
            paper_id=f"DataCite:{doi}",
            title=title,
            authors=authors,
            year=attributes.get("publicationYear"),
            abstract=" ".join(abstract.split()),
            doi=doi,
            url=attributes.get("url") or f"https://doi.org/{doi}",
            publisher=attributes.get("publisher"),
            publication_type=publication_types.get(
                "resourceTypeGeneral"
            ),
            source="DataCite",
            retrieval_sources=["DataCite"]
        )

        papers.append(paper)

    return papers