# These imports are optional at module-load time so metadata and BibTeX
# helpers remain usable when the CSL rendering dependencies are absent.
import re
try:
    from citeproc import (  # type: ignore[import-not-found]
        Citation,
        CitationItem,
        CitationStylesBibliography,
        CitationStylesStyle,
        formatter,
    )
except ImportError:
    Citation = None
    CitationItem = None
    CitationStylesBibliography = None
    CitationStylesStyle = None
    formatter = None

try:
    from citeproc.source.json import CiteProcJSON  # type: ignore[import-not-found]
except ImportError:
    CiteProcJSON = None

try:
    from citeproc_styles import get_style_filepath  # type: ignore[import-not-found]
except ImportError:
    get_style_filepath = None

from backend.models.citation_schemas import (
    CitationMetadata,
    CitationVerificationResult
)

from backend.services.citation_service import (
    escape_bibtex
)


# Map Crossref publication types to CSL types
CSL_TYPE_MAP = {

    "journal-article": "article-journal",

    "proceedings-article": "paper-conference",

    "book": "book",

    "book-chapter": "chapter",

    "dissertation": "thesis",

    "report": "report",

    "posted-content": "manuscript"

}


def get_verified_metadata(
    verification: CitationVerificationResult
) -> CitationMetadata:

    """Allow verified bibliographic records only."""

    # Reject incomplete or conflicting metadata
    if verification.status != "verified":

        raise ValueError(
            "Citation requires verified metadata."
        )

    metadata = verification.crossref.metadata

    if metadata is None:

        raise ValueError(
            "Registered citation metadata is unavailable."
        )

    if not metadata.doi or not metadata.title:

        raise ValueError(
            "Required citation metadata is missing."
        )

    return metadata


def metadata_to_csl(
    metadata: CitationMetadata
) -> dict:

    """Convert registered publication metadata to CSL JSON."""

    authors = []

    # STEP 1: Preserve structured author names
    for author in metadata.authors:

        if author.literal_name:

            # Do not guess how organization names should split
            raise ValueError(
                "Organizational authors require manual review."
            )

        if not author.family_name:

            raise ValueError(
                "Structured author surname is missing."
            )

        author_data = {

            "family": author.family_name

        }

        if author.given_name:

            author_data["given"] = author.given_name

        authors.append(author_data)

    # STEP 2: Map publication type
    publication_type = CSL_TYPE_MAP.get(
        metadata.publication_type
    )

    if publication_type is None:

        raise ValueError(
            "Unsupported publication type for CSL formatting."
        )

    # STEP 3: Prepare standard bibliographic fields
    record = {

        "id": metadata.doi,

        "type": publication_type,

        "title": metadata.title,

        "author": authors,

        "DOI": metadata.doi

    }

    # STEP 4: Preserve publication date
    if metadata.publication_date:

        date_parts = [

            int(part)

            for part in metadata.publication_date.split("-")

        ]

        record["issued"] = {

            "date-parts": [date_parts]

        }

    elif metadata.year:

        record["issued"] = {

            "date-parts": [[metadata.year]]

        }

    # STEP 5: Add available publication metadata
    optional_fields = {

        "container-title": metadata.journal,

        "publisher": metadata.publisher,

        "volume": metadata.volume,

        "issue": metadata.issue,

        "page": (
            metadata.pages
            or metadata.article_number
        ),

        "URL": metadata.url

    }

    for field, value in optional_fields.items():

        if value:

            record[field] = value

    return record


def generate_verified_bibliography(
    verifications: list[CitationVerificationResult],
    style: str = "apa",
    output_format: str = "plain"
) -> str:

    """Generate a bibliography using standard CSL styles."""

    style = style.strip().lower()

    if style not in {"apa", "ieee"}:

        raise ValueError(
            "Supported CSL styles are APA and IEEE."
        )

    if output_format not in {"plain", "html"}:

        raise ValueError(
            "Output format must be plain or html."
        )

    if not verifications:

        return ""

    records = []

    used_dois = set()

    # STEP 1: Prepare verified CSL records
    for verification in verifications:

        metadata = get_verified_metadata(
            verification
        )

        # Avoid duplicate references
        if metadata.doi in used_dois:

            continue

        used_dois.add(metadata.doi)

        records.append(
            metadata_to_csl(metadata)
        )

    # STEP 2: Initialize CSL data source
    source = CiteProcJSON(records)

    # STEP 3: Load predefined citation style
    style_path = get_style_filepath(style)

    citation_style = CitationStylesStyle(
        style_path,
        validate=False
    )

    # STEP 4: Select plain text or HTML formatting
    selected_formatter = (

        formatter.html

        if output_format == "html"

        else formatter.plain

    )

    bibliography = CitationStylesBibliography(

        citation_style,

        source,

        selected_formatter

    )

    # STEP 5: Register references
    for record in records:

        bibliography.register(

            Citation([

                CitationItem(record["id"])

            ])

        )

    # STEP 6: Generate formatted bibliography
    entries = [
        str(entry)
        for entry in bibliography.bibliography()
    ]

    # Ensure spacing after IEEE reference numbers
    if style == "ieee":
        entries = [
            re.sub(
                r"^(\[\d+\])\s*",
                r"\1 ",
                entry
            )
            for entry in entries
        ]

    return "\n\n".join(entries)


def generate_verified_citation(
    verification: CitationVerificationResult,
    style: str = "apa",
    output_format: str = "plain"
) -> str:

    """Generate one standardized verified reference."""

    return generate_verified_bibliography(

        [verification],

        style=style,

        output_format=output_format

    )


def generate_verified_bibtex(
    verification: CitationVerificationResult
) -> str:

    """Generate BibTeX using verified structured metadata."""

    metadata = get_verified_metadata(
        verification
    )

    # Map publication types to BibTeX entry types
    entry_types = {

        "journal-article": "article",

        "proceedings-article": "inproceedings",

        "book": "book",

        "book-chapter": "incollection",

        "dissertation": "phdthesis",

        "report": "techreport",

        "posted-content": "misc"

    }

    # Avoid incorrectly assuming a dissertation is doctoral
    if metadata.publication_type == "dissertation":

        entry_type = "misc"

    else:

        entry_type = entry_types.get(
            metadata.publication_type,
            "misc"
        )

    authors = []

    # Preserve original family and given names
    for author in metadata.authors:

        if author.literal_name:

            authors.append(

                "{" + escape_bibtex(
                    author.literal_name
                ) + "}"

            )

        elif author.family_name:

            name = author.family_name

            if author.given_name:

                name += f", {author.given_name}"

            authors.append(
                escape_bibtex(name)
            )

        else:

            raise ValueError(
                "Structured author name is missing."
            )

    # Create a stable DOI-based citation key
    from hashlib import sha256

    key = "ref_" + sha256(

        metadata.doi.encode("utf-8")

    ).hexdigest()[:16]

    fields = {

        "title": metadata.title,

        "year": metadata.year,

        "volume": metadata.volume,

        "number": metadata.issue,

        "pages": (
            metadata.pages
            or metadata.article_number
        ),

        "doi": metadata.doi,

        "url": metadata.url

    }

    if entry_type == "article":

        fields["journal"] = metadata.journal

    elif entry_type in {
        "inproceedings",
        "incollection"
    }:

        fields["booktitle"] = metadata.journal

    if metadata.publisher:

        fields["publisher"] = metadata.publisher

    lines = [f"@{entry_type}{{{key},"]

    if authors:

        author_text = " and ".join(authors)

        lines.append(
            f"  author = {{{author_text}}},"
        )

    # Include only available fields
    for field, value in fields.items():

        if value is not None and value != "":

            safe_value = escape_bibtex(
                str(value)
            )

            lines.append(
                f"  {field} = {{{safe_value}}},"
            )

    lines.append("}")

    return "\n".join(lines)