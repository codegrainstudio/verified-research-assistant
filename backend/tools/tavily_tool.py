
import os
import requests

from dotenv import load_dotenv
from backend.models.schemas import Evidence


# Load the Tavily API key
load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Official Tavily search endpoint
TAVILY_API_URL = "https://api.tavily.com/search"


def search_web(
    query: str,
    limit: int = 5
) -> list[Evidence]:
    """
    Search the web using Tavily and convert retrieved
    results into structured evidence objects.
    """

    # Validate the search query
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    # Control the number of search results
    if not 1 <= limit <= 10:
        raise ValueError("Limit must be between 1 and 10.")

    # Validate API key availability
    if not TAVILY_API_KEY:
        raise ValueError("TAVILY_API_KEY is missing.")

    # Configure API authentication
    headers = {
        "Authorization": f"Bearer {TAVILY_API_KEY}",
        "Content-Type": "application/json"
    }

    # Configure a lightweight and cost-efficient search
    payload = {
        "query": query,
        "search_depth": "basic",
        "topic": "general",
        "max_results": limit,

        # Prevent automatic upgrades to advanced search
        "auto_parameters": False,

        # Retrieve evidence instead of generated answers
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False
    }

    # Send the search request
    response = requests.post(
        TAVILY_API_URL,
        headers=headers,
        json=payload,
        timeout=60
    )

    # Handle authentication errors
    if response.status_code == 401:
        raise RuntimeError("Invalid Tavily API key.")

    # Handle API rate limits
    if response.status_code == 429:
        raise RuntimeError("Tavily rate limit reached.")

    # Handle other API errors
    if not response.ok:
        raise RuntimeError(
            f"Tavily API returned HTTP {response.status_code}"
        )

    # Extract search results
    data = response.json()

    evidence_list = []

    for index, item in enumerate(
        data.get("results", []),
        start=1
    ):

        title = item.get("title")
        url = item.get("url")
        content = item.get("content")

        # Skip incomplete evidence records
        if not title or not url or not content:
            continue

        # Convert search result into our Evidence schema
        evidence = Evidence(
            evidence_id=f"WEB-{index}",
            source_id=url,
            source_title=title,
            passage=content,
            source_url=url,
            page_number=None
        )

        evidence_list.append(evidence)

    return evidence_list
