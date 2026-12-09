import os
import re
import unicodedata
import requests

from urllib.parse import quote

from backend.models.citation_schemas import (
    CitationAuthor,
    CitationMetadata,
    CitationMetadataResult
)

from backend.services.paper_service import normalize_doi


CROSSREF_API = "https://api.crossref.org"
OPENALEX_API = "https://api.openalex.org"


def first_value(values: list | None):

    """Safely retrieve the first metadata value."""

    return values[0] if values else None


def extract_publication_date(record: dict):

    """Extract available publication date without guessing."""

    for field in [
        "published",
        "issued",
        "published-print",
        "published-online"
    ]:

        date_parts = (
            record.get(field, {})
            .get("date-parts", [])
        )

        if date_parts and date_parts[0]:

            parts = date_parts[0]

            if not parts or not isinstance(parts[0], int):

                continue

            year = parts[0]

            date = str(year)

            if len(parts) > 1 and isinstance(parts[1], int):

                date += f"-{parts[1]:02d}"

                if len(parts) > 2 and isinstance(parts[2], int):

                    date += f"-{parts[2]:02d}"

            return year, date

    return None, None


def parse_crossref_metadata(
    record: dict
) -> CitationMetadata:

    """Convert Crossref response into structured metadata."""

    authors = []

    # STEP 1: Preserve registered author information
    for author in record.get("author", []):

        if not isinstance(author, dict):

            continue

        if not any(
            author.get(field)
            for field in ["given", "family", "name"]
        ):

            continue

        authors.append(

            CitationAuthor(

                given_name=author.get("given"),

                family_name=author.get("family"),

                literal_name=author.get("name"),

                orcid=author.get("ORCID")

            )

        )

    # STEP 2: Extract publication date
    year, publication_date = (
        extract_publication_date(record)
    )

    # STEP 3: Extract registered bibliographic metadata
    return CitationMetadata(

        source="Crossref",

        doi=normalize_doi(record.get("DOI")),

        title=first_value(record.get("title")),

        authors=authors,

        year=year,

        journal=first_value(
            record.get("container-title")
        ),

        publisher=record.get("publisher"),

        volume=record.get("volume"),

        issue=record.get("issue"),

        pages=record.get("page"),

        article_number=record.get("article-number"),

        publication_type=record.get("type"),

        publication_date=publication_date,

        url=record.get("URL")

    )


def fetch_crossref_metadata(
    doi: str | None
) -> CitationMetadataResult:

    """Retrieve registered metadata using an exact DOI lookup."""

    doi = normalize_doi(doi)

    # STEP 1: Handle missing DOI
    if not doi:

        return CitationMetadataResult(

            source="Crossref",

            status="missing_doi",

            errors=["No DOI was supplied."]

        )

    # STEP 2: Validate basic DOI structure
    if not re.fullmatch(
        r"10\.\d{4,9}/\S+",
        doi
    ):

        return CitationMetadataResult(

            source="Crossref",

            status="invalid_doi",

            errors=["Invalid DOI format."]

        )

    # STEP 3: Prepare API request
    encoded_doi = quote(doi, safe="")

    endpoint = (
        f"{CROSSREF_API}/works/{encoded_doi}"
    )

    email = os.getenv("CROSSREF_EMAIL")

    parameters = {}

    if email:

        parameters["mailto"] = email

    headers = {

        "User-Agent": "VerifiedResearchAssistant/1.0",

        "Accept": "application/json"

    }

    try:

        response = requests.get(

            endpoint,

            params=parameters,

            headers=headers,

            timeout=20

        )

        # STEP 4: Handle DOI not registered with Crossref
        if response.status_code == 404:

            return CitationMetadataResult(

                source="Crossref",

                status="not_found",

                errors=[
                    "DOI record not found in Crossref."
                ]

            )

        response.raise_for_status()

        record = response.json()["message"]

        metadata = parse_crossref_metadata(record)

        # STEP 5: Confirm returned DOI matches requested DOI
        if metadata.doi != doi:

            return CitationMetadataResult(

                source="Crossref",

                status="error",

                errors=[
                    "Returned DOI does not match requested DOI."
                ]

            )

        # STEP 6: Return registered metadata
        return CitationMetadataResult(

            source="Crossref",

            status="found",

            metadata=metadata

        )

    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError
    ) as error:

        return CitationMetadataResult(

            source="Crossref",

            status="error",

            errors=[str(error)]

        )


def parse_openalex_metadata(
    record: dict
) -> CitationMetadata:

    """Convert OpenAlex work into citation metadata."""

    authors = []

    # STEP 1: Retrieve authors without guessing surnames
    for authorship in record.get("authorships", []):

        if not isinstance(authorship, dict):

            continue

        author = authorship.get("author") or {}

        if not isinstance(author, dict):

            author = {}

        display_name = author.get("display_name")

        raw_name = authorship.get("raw_author_name")

        if not display_name and not raw_name:
            continue

        authors.append(

            CitationAuthor(

                display_name=display_name,

                raw_name=raw_name,

                orcid=author.get("orcid")

            )

        )

    # STEP 2: Retrieve journal and publisher information
    location = record.get("primary_location") or {}

    publication_source = location.get("source") or {}

    # STEP 3: Retrieve bibliographic information
    bibliography = record.get("biblio") or {}

    first_page = bibliography.get("first_page")

    last_page = bibliography.get("last_page")

    pages = None

    if first_page and last_page:

        pages = (
            f"{first_page}-{last_page}"
            if first_page != last_page
            else first_page
        )

    elif first_page:

        pages = first_page

    # STEP 4: Assemble structured metadata
    return CitationMetadata(

        source="OpenAlex",

        doi=normalize_doi(record.get("doi")),

        title=(
            record.get("title")
            or record.get("display_name")
        ),

        authors=authors,

        year=record.get("publication_year"),

        journal=publication_source.get(
            "display_name"
        ),

        publisher=publication_source.get(
            "host_organization_name"
        ),

        volume=bibliography.get("volume"),

        issue=bibliography.get("issue"),

        pages=pages,

        publication_type=record.get("type"),

        publication_date=record.get(
            "publication_date"
        ),

        url=(
            record.get("doi")
            or location.get("landing_page_url")
        )

    )


def fetch_openalex_metadata(
    doi: str | None
) -> CitationMetadataResult:

    """Retrieve OpenAlex metadata through an exact DOI."""

    doi = normalize_doi(doi)

    # STEP 1: Handle missing DOI
    if not doi:

        return CitationMetadataResult(

            source="OpenAlex",

            status="missing_doi",

            errors=["No DOI was supplied."]

        )

    # STEP 2: Validate DOI structure
    if not re.fullmatch(
        r"10\.\d{4,9}/\S+",
        doi
    ):

        return CitationMetadataResult(

            source="OpenAlex",

            status="invalid_doi",

            errors=["Invalid DOI format."]

        )

    # STEP 3: Prepare exact DOI lookup
    encoded_doi = quote(doi, safe="/")

    endpoint = (
        f"{OPENALEX_API}/works/"
        f"https://doi.org/{encoded_doi}"
    )

    parameters = {}

    api_key = os.getenv("OPENALEX_API_KEY")

    email = os.getenv("OPENALEX_EMAIL")

    if api_key:

        parameters["api_key"] = api_key

    if email:

        parameters["mailto"] = email

    headers = {

        "User-Agent": "VerifiedResearchAssistant/1.0",

        "Accept": "application/json"

    }

    try:

        response = requests.get(

            endpoint,

            params=parameters,

            headers=headers,

            timeout=20

        )

        # STEP 4: Handle missing academic records
        if response.status_code == 404:

            return CitationMetadataResult(

                source="OpenAlex",

                status="not_found",

                errors=[
                    "DOI record not found in OpenAlex."
                ]

            )

        # Avoid exposing API keys in error messages
        if not response.ok:

            return CitationMetadataResult(

                source="OpenAlex",

                status="error",

                errors=[
                    f"OpenAlex HTTP error: "
                    f"{response.status_code}"
                ]

            )

        record = response.json()

        metadata = parse_openalex_metadata(record)

        # STEP 5: Confirm DOI identity
        if metadata.doi != doi:

            return CitationMetadataResult(

                source="OpenAlex",

                status="error",

                errors=[
                    "Returned DOI does not match requested DOI."
                ]

            )

        # STEP 6: Return structured metadata
        return CitationMetadataResult(

            source="OpenAlex",

            status="found",

            metadata=metadata

        )

    except requests.RequestException as error:

        return CitationMetadataResult(

            source="OpenAlex",

            status="error",

            errors=[
                f"Network request failed: "
                f"{type(error).__name__}"
            ]

        )

    except (ValueError, KeyError, TypeError) as error:

        return CitationMetadataResult(

            source="OpenAlex",

            status="error",

            errors=[
                f"Metadata parsing failed: "
                f"{type(error).__name__}"
            ]

        )