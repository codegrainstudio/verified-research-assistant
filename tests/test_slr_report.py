from unittest.mock import patch

from backend.models.schemas import (
    ResearchPaper,
    ResearchReport,
    VerifiedClaim,
    Evidence
)

from backend.models.slr_schemas import (
    SLRProtocol,
    SLRReviewDecision,
    ExtractedStudy
)

from backend.services.slr_service import (
    screen_research_papers
)

from backend.services.slr_review_service import (
    approve_slr_screening
)

from backend.services.comparison_matrix_service import (
    build_comparison_matrix
)

from backend.services.slr_report_service import (
    generate_slr_report
)


# STEP 1: Define research protocol
protocol = SLRProtocol(

    research_question="What methods are used in RAG research?",

    search_query="Retrieval Augmented Generation",

    year_from=2023,

    inclusion_criteria=[
        "Research related to RAG"
    ],

    exclusion_criteria=[
        "Unrelated research"
    ]

)


# STEP 2: Create a synthetic research paper
paper = ResearchPaper(

    paper_id="P001",

    title="Dense Retrieval for RAG",

    authors=["Test Author"],

    year=2025,

    abstract="The method uses dense retrieval.",

    source="Test"

)


# STEP 3: Screen and approve study
screening = screen_research_papers(
    [paper],
    protocol
)

review = approve_slr_screening(

    screening,

    protocol,

    [

        SLRReviewDecision(

            record_id="S0001",

            decision="include",

            reason="Relevant to the research topic."

        )

    ]

)


# STEP 4: Generate comparison matrix
matrix = build_comparison_matrix(

    review,

    [

        ExtractedStudy(

            record_id="S0001",

            paper=paper,

            methodology="The method uses dense retrieval.",

            evidence_level="abstract",

            status="partially_extracted"

        )

    ]

)


# STEP 5: Simulate verified synthesis output
synthesis = ResearchReport(

    title="RAG Research Methods",

    summary="The study uses dense retrieval. [1]",

    claims=[

        VerifiedClaim(

            claim_id="C001",

            claim="The study uses dense retrieval.",

            status="supported",

            evidence_ids=["SLR-S0001"],

            explanation="Supported by the abstract."

        )

    ],

    references=[paper],

    evidence_references=[

        Evidence(

            evidence_id="SLR-S0001",

            source_id="Test:P001",

            source_title=paper.title,

            passage=paper.abstract

        )

    ],

    limitations=[
        "Abstract-based synthesis."
    ]

)


# STEP 6: Generate report without actual API charges
with patch(

    "backend.services.slr_report_service."
    "generate_literature_synthesis",

    return_value={

        "status": "synthesis_completed",

        "report": synthesis,

        "total_tokens": 500,

        "estimated_cost": 0.0001,

        "errors": []

    }

):

    report = generate_slr_report(
        review,
        matrix
    )


# STEP 7: Display complete report
print("Status:", report.status)

print("Total included studies:", report.flow.studies_included)

print("Total tokens:", report.total_tokens)

print(
    "Estimated cost:",
    f"${report.estimated_cost:.6f}"
)

print("\nCOMPLETE SLR REPORT")
print("=" * 60)

print(report.markdown_report)


# STEP 8: Validate report structure
assert report.status == "completed"

assert report.flow.studies_included == 1

assert report.synthesis is not None

assert "## 1. Research Question" in report.markdown_report

assert "## 5. Study Selection" in report.markdown_report

assert "## 6. Study Comparison Matrix" in report.markdown_report

assert "## 8. Literature Synthesis" in report.markdown_report

assert "## 10. Synthesis References" in report.markdown_report

assert "## 12. Human Review Audit Trail" in report.markdown_report

assert "```mermaid" in report.markdown_report

assert "The study uses dense retrieval. [1]" in report.markdown_report

assert not report.errors


print("\nSLR report generation: PASS")

print("Research protocol integration: PASS")

print("Screening statistics integration: PASS")

print("Comparison matrix integration: PASS")

print("PRISMA-style diagram integration: PASS")

print("Verified synthesis integration: PASS")

print("Reference preservation: PASS")

print("Human review audit trail: PASS")

print("Methodological limitations: PASS")

print("\nComplete SLR report tests passed!")