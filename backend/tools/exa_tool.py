
import os
import requests

from uuid import uuid5, NAMESPACE_URL
from urllib.parse import urlparse
from dotenv import load_dotenv

from backend.models.schemas import Evidence


# Load the Exa API key
load_dotenv()

EXA_API_KEY = os.getenv("EXA_API_KEY")

# Official Exa search endpoint
EXA_API_URL = "https://api.exa.ai/search"


def search_exa(
    query: str,
    limit: int = 5,
    trusted_domains: list[str] | None = None
) -> list[Evidence]:
    """
    Search the web using Exa AI and return
    standardized evidence objects.
    """

    # Validate search input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 10:
        raise ValueError("Limit must be between 1 and 10.")

    # Validate API key availability
    if not EXA_API_KEY:
        raise ValueError("EXA_API_KEY is missing.")

    # Configure API authentication
    headers = {
        "x-api-key": EXA_API_KEY,
        "Content-Type": "application/json"
    }

    # Configure a lightweight search request
    payload = {
        "query": query,
        "type": "lite",
        "numResults": limit,

        # Retrieve relevant evidence passages
        "contents": {
            "highlights": True
        }
    }

    # Apply trusted domain filtering
    if trusted_domains:
        payload["includeDomains"] = trusted_domains

    # Send the search request
    response = requests.post(
        EXA_API_URL,
        headers=headers,
        json=payload,
        timeout=60
    )

    # Handle authentication failure
    if response.status_code == 401:
        raise RuntimeError("Invalid Exa API key.")

    # Handle insufficient API credits
    if response.status_code == 402:
        raise RuntimeError("Exa API credits unavailable.")

    # Handle rate limits
    if response.status_code == 429:
        raise RuntimeError("Exa rate limit reached.")

    # Handle other API errors
    if not response.ok:
        raise RuntimeError(
            f"Exa API returned HTTP {response.status_code}"
        )

    # Extract search results
    data = response.json()

    evidence_list = []

    for item in data.get("results", []):

        title = item.get("title")
        url = item.get("url")

        # Extract relevant evidence passages
        highlights = item.get("highlights") or []

        passage = "\n".join(highlights).strip()

        # Skip incomplete results
        if not title or not url or not passage:
            continue

        # Validate the source URL
        parsed_url = urlparse(url)

        if parsed_url.scheme not in {"http", "https"}:
            continue

        host = (parsed_url.hostname or "").lower()

        if not host:
            continue

        # Verify trusted domains locally
        if trusted_domains:

            allowed = any(
                host == domain.lower()
                or host.endswith("." + domain.lower())
                for domain in trusted_domains
            )

            if not allowed:
                continue

        # Generate a consistent evidence identifier
        identifier = uuid5(
            NAMESPACE_URL,
            url + "\n" + passage
        )

        # Convert results into our Evidence schema
        evidence = Evidence(
            evidence_id=f"WEB-{identifier.hex}",
            source_id=url,
            source_title=title,
            passage=passage,
            source_url=url,
            page_number=None
        )

        evidence_list.append(evidence)

    return evidence_list[:limit]
