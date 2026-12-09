from pydantic import BaseModel, Field
from typing import Literal


class CitationAuthor(BaseModel):
    """Preserve original author name structure."""

    given_name: str | None = None
    family_name: str | None = None
    literal_name: str | None = None
    orcid: str | None = None

    # Preserve database-supplied author names
    display_name: str | None = None
    raw_name: str | None = None


class CitationMetadata(BaseModel):
    """Publication metadata retrieved from academic databases."""

    source: str

    doi: str | None = None
    title: str | None = None

    authors: list[CitationAuthor] = Field(
        default_factory=list
    )

    year: int | None = None
    journal: str | None = None
    publisher: str | None = None

    volume: str | None = None
    issue: str | None = None
    pages: str | None = None
    article_number: str | None = None

    publication_type: str | None = None
    publication_date: str | None = None

    url: str | None = None


class CitationMetadataResult(BaseModel):
    """Result of an academic metadata lookup."""

    source: str

    status: Literal[
        "found",
        "not_found",
        "missing_doi",
        "invalid_doi",
        "error"
    ]

    metadata: CitationMetadata | None = None

    errors: list[str] = Field(default_factory=list)
    
class CitationFieldComparison(BaseModel):
    """Comparison of an individual metadata field."""

    field: str

    crossref_value: str | None = None

    openalex_value: str | None = None

    status: Literal[
        "match",
        "conflict",
        "variation",
        "missing"
    ]

    explanation: str = ""


class CitationVerificationResult(BaseModel):
    """Complete result of cross-database citation verification."""

    doi: str | None = None

    status: Literal[
        "verified",
        "partial",
        "conflict",
        "unverified"
    ]

    crossref: CitationMetadataResult

    openalex: CitationMetadataResult

    comparisons: list[CitationFieldComparison] = Field(
        default_factory=list
    )

    matched_fields: int = 0

    conflicting_fields: int = 0

    variation_fields: int = 0

    missing_fields: int = 0

    verified_at: str

    errors: list[str] = Field(default_factory=list)