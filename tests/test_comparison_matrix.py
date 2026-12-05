from backend.models.schemas import ResearchPaper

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


protocol = SLRProtocol(

    research_question=(
        "How does RAG improve factual accuracy?"
    ),

    search_query="Retrieval Augmented Generation"
)


# Synthetic research records
papers = [

    ResearchPaper(

        paper_id="P001",

        title="Dense Retrieval for RAG",

        authors=["Test Author A"],

        year=2025,

        abstract=(

            "The method uses dense retrieval. "

            "Experiments use HotpotQA. "

            "The system achieved 85% accuracy."

        ),

        source="Test"
    ),

    ResearchPaper(

        paper_id="P002",

        title="Graph-Based RAG",

        authors=["Test Author B"],

        year=2026,

        abstract=(

            "The method uses knowledge graphs. "

            "The system achieved an F1-score of 0.89."

        ),

        source="Test"
    ),

    ResearchPaper(

        paper_id="P003",

        title="Clinical RAG Applications",

        authors=["Test Author C"],

        year=2024,

        abstract="",

        source="Test"
    )

]


screening = screen_research_papers(
    papers,
    protocol
)


review = approve_slr_screening(

    screening,

    protocol,

    [

        SLRReviewDecision(

            record_id=f"S{index:04d}",

            decision="include",

            reason="Relevant to the research question."

        )

        for index in range(1, 4)

    ]
)


# Simulate previously extracted study information
studies = [

    ExtractedStudy(

        record_id="S0001",

        paper=papers[0],

        methodology="The method uses dense retrieval.",

        dataset="Experiments use HotpotQA.",

        findings="The system achieved 85% accuracy.",

        evidence_level="abstract",

        status="partially_extracted"
    ),

    ExtractedStudy(

        record_id="S0002",

        paper=papers[1],

        methodology="The method uses knowledge graphs.",

        findings=(
            "The system achieved an F1-score of 0.89."
        ),

        # Intentionally invalid dataset
        dataset="ImageNet",

        evidence_level="abstract",

        status="partially_extracted"
    ),

    ExtractedStudy(

        record_id="S0003",

        paper=papers[2],

        evidence_level="unavailable",

        status="no_evidence"
    )

]


matrix = build_comparison_matrix(
    review,
    studies
)


print("Total studies:", matrix.total_studies)

print(
    "Studies with evidence:",
    matrix.studies_with_evidence
)

print(
    "Studies without evidence:",
    matrix.studies_without_evidence
)


print("\nCOMPARISON MATRIX")
print("=" * 60)


for row in matrix.rows:

    print("\nRecord:", row.record_id)
    print("Title:", row.title)
    print("Year:", row.year)
    print("Methodology:", row.methodology)
    print("Dataset:", row.dataset)
    print("Findings:", row.findings)
    print("Limitations:", row.limitations)
    print("Evidence level:", row.evidence_level)
    print("Status:", row.extraction_status)
    print("Warnings:", row.warnings)


print("\nFIELD COVERAGE")
print("-" * 60)


for field, count in matrix.field_coverage.items():

    percentage = (

        count / matrix.total_studies

    ) * 100

    print(
        f"{field}: {count}/{matrix.total_studies} "
        f"({percentage:.2f}%)"
    )


assert matrix.total_studies == 3

assert matrix.studies_with_evidence == 2

assert matrix.studies_without_evidence == 1

assert matrix.field_coverage["methodology"] == 2

assert matrix.field_coverage["dataset"] == 1

assert matrix.field_coverage["findings"] == 2

assert matrix.rows[1].dataset is None

assert matrix.rows[2].extraction_status == "no_evidence"

assert matrix.rows[0].title == papers[0].title


print("\nComparison matrix generation: PASS")
print("Source metadata preservation: PASS")
print("Field coverage calculation: PASS")
print("Unsupported information rejection: PASS")
print("Missing evidence representation: PASS")


# Test incomplete study collection
try:

    build_comparison_matrix(
        review,
        studies[:2]
    )

except ValueError:

    print("Missing study protection: PASS")

else:

    raise AssertionError(
        "Missing studies were accepted."
    )


# Test unapproved records
try:

    build_comparison_matrix(

        review,

        studies + [

            studies[0].model_copy(
                update={"record_id": "UNKNOWN"}
            )

        ]
    )

except ValueError:

    print("Unapproved study protection: PASS")

else:

    raise AssertionError(
        "Unapproved study was accepted."
    )


print("\nStudy comparison matrix tests passed!")