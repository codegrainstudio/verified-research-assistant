from typing import Literal

from pydantic import BaseModel, Field, model_validator

from backend.models.schemas import (
    ResearchPaper,
    ResearchReport
)


class SLRProtocol(BaseModel):

    research_question: str

    search_query: str

    year_from: int | None = None
    year_to: int | None = None

    open_access_only: bool = False
    require_abstract: bool = True

    inclusion_criteria: list[str] = Field(
        default_factory=list
    )

    exclusion_criteria: list[str] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_protocol(self):

        if not self.research_question.strip():
            raise ValueError("Research question cannot be empty.")

        if not self.search_query.strip():
            raise ValueError("Search query cannot be empty.")

        if (
            self.year_from is not None
            and self.year_to is not None
            and self.year_from > self.year_to
        ):
            raise ValueError("Invalid publication year range.")

        return self


class ScreeningDecision(BaseModel):

    paper: ResearchPaper

    status: Literal[
        "eligible",
        "excluded",
        "manual_review"
    ]

    reasons: list[str] = Field(
        default_factory=list
    )


class ScreeningResult(BaseModel):

    total_identified: int
    duplicates_removed: int
    total_screened: int

    eligible: int
    excluded: int
    manual_review: int

    decisions: list[ScreeningDecision]


class SemanticDecision(BaseModel):

    record_id: str

    status: Literal[
        "eligible",
        "excluded",
        "manual_review"
    ]

    reason: str

    evidence_quote: str | None


class SemanticScreeningOutput(BaseModel):

    decisions: list[SemanticDecision]


class SLRReviewDecision(BaseModel):

    record_id: str

    decision: Literal["include", "exclude"]

    reason: str


class ReviewedRecord(BaseModel):

    record_id: str

    paper: ResearchPaper

    preliminary_status: Literal[
        "eligible",
        "excluded",
        "manual_review"
    ]

    preliminary_reasons: list[str]

    final_decision: Literal["include", "exclude"]

    human_reason: str


class SLRReviewResult(BaseModel):

    protocol: SLRProtocol

    total_identified: int
    duplicates_removed: int
    total_screened: int

    included: int
    excluded: int

    approved: bool

    records: list[ReviewedRecord]

    included_papers: list[ResearchPaper]


class StudyExtractionDecision(BaseModel):

    record_id: str

    objective: str | None = None
    methodology: str | None = None
    dataset: str | None = None
    findings: str | None = None
    limitations: str | None = None


class StudyExtractionOutput(BaseModel):

    studies: list[StudyExtractionDecision]


class ExtractedStudy(BaseModel):

    record_id: str

    paper: ResearchPaper

    objective: str | None = None
    methodology: str | None = None
    dataset: str | None = None
    findings: str | None = None
    limitations: str | None = None

    evidence_level: Literal["abstract", "unavailable"]

    status: Literal[
        "extracted",
        "partially_extracted",
        "no_evidence",
        "failed"
    ]

    warnings: list[str] = Field(
        default_factory=list
    )


class StudyComparisonRow(BaseModel):

    record_id: str

    title: str
    authors: list[str]

    year: int | None = None
    doi: str | None = None
    url: str | None = None

    objective: str | None = None
    methodology: str | None = None
    dataset: str | None = None
    findings: str | None = None
    limitations: str | None = None

    evidence_level: str
    extraction_status: str

    warnings: list[str] = Field(
        default_factory=list
    )


class StudyComparisonMatrix(BaseModel):

    research_question: str

    total_studies: int

    studies_with_evidence: int
    studies_without_evidence: int

    field_coverage: dict[str, int]

    rows: list[StudyComparisonRow]


class SLRFlowData(BaseModel):
    """Structured screening statistics for visualization."""

    records_identified: int
    duplicates_removed: int
    records_screened: int
    records_excluded: int
    studies_included: int

    studies_with_evidence: int
    studies_without_evidence: int

    exclusion_reasons: dict[str, int]

    mermaid_diagram: str


class SLRReport(BaseModel):
    """Complete structured literature review report."""

    title: str

    status: Literal[
        "completed",
        "partial",
        "insufficient_evidence"
    ]

    # Human-approved research records
    review: SLRReviewResult

    # Structured study comparison
    comparison_matrix: StudyComparisonMatrix

    # Study screening statistics and diagram
    flow: SLRFlowData

    # Verified literature synthesis
    synthesis: ResearchReport | None = None

    # Formatted report for display and export
    markdown_report: str

    # API usage and cost tracking
    total_tokens: int = 0
    estimated_cost: float = 0.0

    errors: list[str] = Field(
        default_factory=list
    )