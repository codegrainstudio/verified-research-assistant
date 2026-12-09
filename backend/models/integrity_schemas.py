from pydantic import BaseModel, Field
from typing import Literal


class PublicationNotice(BaseModel):
    """Publication integrity notice."""

    source: str
    notice_type: str
    notice_doi: str | None = None
    notice_url: str | None = None


class PublicationIntegrityResult(BaseModel):
    """Publication integrity assessment."""

    doi: str | None = None

    status: Literal[
        "no_issues_found",
        "retracted",
        "corrected",
        "withdrawn",
        "expression_of_concern",
        "review_required",
        "unknown"
    ]

    checked_sources: list[str] = Field(
        default_factory=list
    )

    notices: list[PublicationNotice] = Field(
        default_factory=list
    )

    errors: list[str] = Field(
        default_factory=list
    )

    checked_at: str

    safe_to_use_as_evidence: bool = False