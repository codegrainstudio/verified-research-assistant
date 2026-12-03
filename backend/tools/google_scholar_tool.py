
from urllib.parse import urlencode


# Google Scholar search URL
GOOGLE_SCHOLAR_URL = "https://scholar.google.com/scholar"


def generate_scholar_search_link(query: str) -> str:
    """
    Generate a Google Scholar link for a research topic.
    """

    # Validate the search query
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    # Encode the query for safe use in a URL
    params = {
        "q": query.strip()
    }

    return f"{GOOGLE_SCHOLAR_URL}?{urlencode(params)}"


def generate_scholar_paper_link(title: str) -> str:
    """
    Generate an exact-title Google Scholar search link
    for an individual research paper.
    """

    if not title.strip():
        raise ValueError("Paper title cannot be empty.")

    # Search using the exact paper title
    clean_title = title.strip().replace('"', "")

    params = {
        "q": f'"{clean_title}"'
    }

    return f"{GOOGLE_SCHOLAR_URL}?{urlencode(params)}"
