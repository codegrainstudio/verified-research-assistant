from typing import Literal

from pydantic import BaseModel, Field


class ResearchSearchRequest(BaseModel):

    query: str = Field(
        min_length=1,
        max_length=500
    )

    limit: int = Field(
        default=15,
        ge=1,
        le=50
    )

    sources: list[str] | None = None

    publisher: str | None = None

    year_from: int | None = Field(
        default=None,
        ge=1600,
        le=2100
    )

    year_to: int | None = Field(
        default=None,
        ge=1600,
        le=2100
    )

    open_access_only: bool = False

    sort_by: Literal[
        "relevance",
        "recent",
        "citations"
    ] = "relevance"

    parallel: bool = True


class DOIRequest(BaseModel):

    doi: str = Field(
        min_length=1,
        max_length=500
    )


class CitationRequest(DOIRequest):

    style: Literal[
        "apa",
        "ieee",
        "bibtex"
    ] = "apa"

    output_format: Literal[
        "plain",
        "html"
    ] = "plain"


class DocumentExportRequest(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=300
    )

    content: str = Field(
        min_length=1,
        max_length=200000
    )

    file_format: Literal[
        "pdf",
        "docx"
    ]


class BibtexExportRequest(BaseModel):

    dois: list[str] = Field(
        min_length=1,
        max_length=20
    )