
from urllib.parse import (
    urlsplit,
    parse_qsl,
    urlencode
)

from backend.models.schemas import Evidence


# Common website tracking parameters
TRACKING_PARAMETERS = {
    "fbclid",
    "gclid",
    "msclkid",
    "__hstc",
    "__hssc",
    "__hsfp",
    "_ga",
    "mc_cid",
    "mc_eid"
}


def normalize_url(url: str) -> str:
    """
    Generate a normalized URL comparison key
    for web evidence deduplication.
    """

    parsed = urlsplit(url.strip())

    # Normalize the website hostname
    host = (parsed.hostname or "").lower()

    if parsed.port:
        host += f":{parsed.port}"

    # Normalize trailing slashes
    path = parsed.path.rstrip("/") or "/"

    # Extract query parameters
    parameters = parse_qsl(
        parsed.query,
        keep_blank_values=True
    )

    # Remove tracking parameters
    clean_parameters = []

    for key, value in parameters:

        if key.lower().startswith("utm_"):
            continue

        if key.lower() in TRACKING_PARAMETERS:
            continue

        clean_parameters.append((key, value))

    # Reconstruct the cleaned query
    clean_query = urlencode(clean_parameters)

    # Create comparison key without protocol or fragment
    normalized = host + path

    if clean_query:
        normalized += "?" + clean_query

    return normalized


def deduplicate_web_evidence(
    evidence_list: list[Evidence]
) -> list[Evidence]:
    """
    Remove duplicate webpages and retain the record
    containing the more detailed evidence passage.
    """

    unique_evidence = {}

    for evidence in evidence_list:

        url = evidence.source_url

        if not url:
            continue

        # Generate a normalized source identifier
        normalized_url = normalize_url(url)

        if not normalized_url:
            continue

        # Add a new unique webpage
        if normalized_url not in unique_evidence:

            unique_evidence[normalized_url] = evidence

        else:

            existing = unique_evidence[normalized_url]

            # Keep the more detailed evidence passage
            if len(evidence.passage) > len(existing.passage):

                unique_evidence[normalized_url] = evidence

    return list(unique_evidence.values())
