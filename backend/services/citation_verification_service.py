import re
import unicodedata

from datetime import datetime, timezone

from backend.models.citation_schemas import (
    CitationAuthor,
    CitationMetadataResult,
    CitationFieldComparison,
    CitationVerificationResult
)

from backend.services.citation_metadata_service import (
    fetch_crossref_metadata,
    fetch_openalex_metadata
)

from backend.services.paper_service import normalize_doi


# Core fields required for strong bibliographic agreement
CORE_FIELDS = {

    "doi",
    "title",
    "authors",
    "year"

}


def normalize_metadata_text(value) -> str:

    """Normalize harmless formatting differences."""

    if value is None:
        return ""

    value = unicodedata.normalize(
        "NFKC",
        str(value)
    ).casefold()

    # Normalize punctuation and whitespace
    value = re.sub(
        r"[^\w\s]",
        " ",
        value
    )

    return " ".join(value.split())


def author_full_name(
    author: CitationAuthor
) -> str:

    """Retrieve original author name without guessing."""

    return (

        author.raw_name

        or author.literal_name

        or " ".join(
            part for part in [
                author.given_name,
                author.family_name
            ]
            if part
        )

        or author.display_name

        or ""

    )


def compare_metadata_field(
    field: str,
    crossref_value,
    openalex_value
) -> CitationFieldComparison:

    """Compare one metadata field from both databases."""

    first = (
        str(crossref_value)
        if crossref_value is not None
        else None
    )

    second = (
        str(openalex_value)
        if openalex_value is not None
        else None
    )

    # STEP 1: Missing metadata is not a contradiction
    if not first or not second:

        status = "missing"

        explanation = (
            "Metadata unavailable in one or both databases."
        )

    else:

        # DOI requires strict normalized identifier matching
        if field == "doi":

            matched = (
                normalize_doi(first)
                == normalize_doi(second)
            )

        else:

            matched = (
                normalize_metadata_text(first)
                == normalize_metadata_text(second)
            )

        # STEP 2: Detect matching values
        if matched:

            status = "match"

            explanation = (
                "Both databases contain matching metadata."
            )

        # STEP 3: Handle database-specific classifications
        elif field in {

            "publisher",
            "publication_type",
            "publication_date"

        }:

            status = "variation"

            explanation = (
                "Different database values; "
                "manual review may be required."
            )

        # STEP 4: Detect substantive metadata disagreement
        else:

            status = "conflict"

            explanation = (
                "Metadata differs between academic databases."
            )

    return CitationFieldComparison(

        field=field,

        crossref_value=first,

        openalex_value=second,

        status=status,

        explanation=explanation

    )


def compare_authors(
    crossref_authors: list[CitationAuthor],
    openalex_authors: list[CitationAuthor]
) -> CitationFieldComparison:

    """Compare original author names and author order."""

    first_names = [

        author_full_name(author)

        for author in crossref_authors

    ]

    second_names = [

        author_full_name(author)

        for author in openalex_authors

    ]

    first_text = "; ".join(first_names)

    second_text = "; ".join(second_names)

    # Missing author information
    if (
        not first_names
        or not second_names
        or not all(first_names)
        or not all(second_names)
    ):

        status = "missing"

        explanation = (
            "Complete author information is unavailable."
        )

    # Compare authors without changing their order
    elif [

        normalize_metadata_text(name)

        for name in first_names

    ] == [

        normalize_metadata_text(name)

        for name in second_names

    ]:

        status = "match"

        explanation = (
            "Original author names and author order match."
        )

    else:

        status = "conflict"

        explanation = (
            "Author names, author count or author order differ."
        )

    return CitationFieldComparison(

        field="authors",

        crossref_value=first_text,

        openalex_value=second_text,

        status=status,

        explanation=explanation

    )


def compare_citation_metadata(
    crossref: CitationMetadataResult,
    openalex: CitationMetadataResult
) -> CitationVerificationResult:

    """Compare bibliographic records without additional API calls."""

    comparisons = []

    first = crossref.metadata

    second = openalex.metadata

    errors = [

        f"Crossref: {error}"

        for error in crossref.errors

    ] + [

        f"OpenAlex: {error}"

        for error in openalex.errors

    ]

    doi = (

        first.doi if first

        else second.doi if second

        else None

    )

    # STEP 1: Ensure both records are available
    if (
        crossref.status == "found"
        and openalex.status == "found"
        and first is not None
        and second is not None
    ):

        fields = [

            "doi",
            "title",
            "year",
            "journal",
            "publisher",
            "volume",
            "issue",
            "pages",
            "publication_type",
            "publication_date"

        ]

        # STEP 2: Compare individual metadata fields
        for field in fields:

            comparisons.append(

                compare_metadata_field(

                    field,

                    getattr(first, field),

                    getattr(second, field)

                )

            )

        # STEP 3: Compare original author metadata
        comparisons.append(

            compare_authors(

                first.authors,

                second.authors

            )

        )

    # STEP 4: Calculate verification statistics
    matched = sum(

        item.status == "match"

        for item in comparisons

    )

    conflicts = sum(

        item.status == "conflict"

        for item in comparisons

    )

    variations = sum(

        item.status == "variation"

        for item in comparisons

    )

    missing = sum(

        item.status == "missing"

        for item in comparisons

    )

    matched_core_fields = {

        item.field

        for item in comparisons

        if item.status == "match"

    }

    # STEP 5: Determine overall verification status
    if conflicts > 0:

        status = "conflict"

    elif CORE_FIELDS.issubset(
        matched_core_fields
    ):

        status = "verified"

    elif (

        crossref.status == "found"

        or openalex.status == "found"

    ):

        status = "partial"

    else:

        status = "unverified"

    # STEP 6: Return transparent verification result
    return CitationVerificationResult(

        doi=doi,

        status=status,

        crossref=crossref,

        openalex=openalex,

        comparisons=comparisons,

        matched_fields=matched,

        conflicting_fields=conflicts,

        variation_fields=variations,

        missing_fields=missing,

        verified_at=datetime.now(
            timezone.utc
        ).isoformat(),

        errors=errors

    )


def verify_citation_metadata(
    doi: str | None
) -> CitationVerificationResult:

    """Retrieve and cross-check metadata from both databases."""

    crossref = fetch_crossref_metadata(doi)

    openalex = fetch_openalex_metadata(doi)

    return compare_citation_metadata(

        crossref,

        openalex

    )