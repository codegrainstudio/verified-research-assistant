from typing import Literal

from pydantic import BaseModel, Field

from backend.models.schemas import (
    VerifiedClaim,
    ResearchPaper,
    Evidence
)


class ExtractedAuditClaim(BaseModel):
    """Candidate factual claim extracted from a document."""

    chunk_id: str

    original_quote: str

    citation_marker: str | None


class AuditExtractionOutput(BaseModel):
    """Structured output returned by the language model."""

    claims: list[ExtractedAuditClaim]


class DocumentAuditClaim(BaseModel):
    """Document claim with traceable source information."""

    claim_id: str

    document_id: str

    chunk_id: str

    page_number: int

    original_quote: str

    citation_marker: str | None = None

    citation_status: Literal[
        "marker_detected",
        "no_marker_detected"
    ]

    # Verification is performed in a later stage
    verification: VerifiedClaim | None = None


class DocumentAuditResult(BaseModel):
    """Complete document auditing result."""

    document_id: str

    filename: str

    total_pages: int

    audited_pages: list[int] = Field(
        default_factory=list
    )

    total_claims: int = 0

    supported_claims: int = 0

    partially_supported_claims: int = 0

    contradicted_claims: int = 0

    insufficient_evidence_claims: int = 0

    conflicting_evidence_claims: int = 0

    unverified_claims: int = 0

    missing_citation_markers: int = 0

    claims: list[DocumentAuditClaim] = Field(
        default_factory=list
    )

    status: Literal[
        "initialized",
        "claims_extracted",
        "verification_completed",
        "awaiting_human_review",
        "completed",
        "partial",
        "failed"
    ] = "initialized"

    # Track actual API consumption
    input_tokens: int = 0

    output_tokens: int = 0

    total_tokens: int = 0

    estimated_cost: float = 0.0

    errors: list[str] = Field(
        default_factory=list
    )


class AuditCorrectionDecision(BaseModel):
    """Human decision regarding an identified document claim."""

    claim_id: str

    action: Literal[
        "keep",
        "remove",
        "replace",
        "add_citation"
    ]

    reason: str

    replacement_text: str | None = None

    approved_evidence_ids: list[str] = Field(
        default_factory=list
    )


class AuditReviewResult(BaseModel):
    """Record of human-approved document corrections."""

    document_id: str

    approved: bool = False

    decisions: list[AuditCorrectionDecision] = Field(
        default_factory=list
    )

    # Independently verified replacement statements
    verified_replacements: list[VerifiedClaim] = Field(
        default_factory=list
    )

    # Replacement verification API usage
    total_tokens: int = 0

    estimated_cost: float = 0.0
    
class AuditEvidenceBundle(BaseModel):
    """External evidence retrieved for an individual document claim."""

    claim_id: str

    search_query: str

    status: Literal[
        "success",
        "partial",
        "no_evidence",
        "failed"
    ]

    papers: list[ResearchPaper] = Field(
        default_factory=list
    )

    evidence: list[Evidence] = Field(
        default_factory=list
    )

    self_references_removed: int = 0

    warnings: list[str] = Field(
        default_factory=list
    )

    errors: list[str] = Field(
        default_factory=list
    )
    
class AuditCorrectionSuggestion(BaseModel):
    """Proposed correction requiring human review."""

    claim_id: str

    page_number: int

    original_text: str

    verification_status: str

    suggested_action: Literal[
        "keep",
        "review",
        "replace",
        "add_citation"
    ]

    reason: str

    suggested_replacement: str | None = None

    evidence_ids: list[str] = Field(
        default_factory=list
    )

    requires_human_approval: bool = True

    replacement_requires_verification: bool = False
    
class CorrectedPage(BaseModel):
    """Corrected text associated with an original PDF page."""

    page_number: int

    text: str


class AppliedAuditChange(BaseModel):
    """Traceable record of an applied document correction."""

    claim_id: str

    page_number: int

    action: str

    original_text: str

    corrected_text: str

    reason: str


class CorrectedAuditDocument(BaseModel):
    """Corrected document draft without modifying the source PDF."""

    document_id: str

    filename: str

    total_pages: int

    total_changes: int

    pages: list[CorrectedPage]

    changes: list[AppliedAuditChange]

    references: list[Evidence]

    corrected_text: str