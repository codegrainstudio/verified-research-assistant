from unittest.mock import patch
from types import SimpleNamespace
from unittest.mock import patch

from backend.models.schemas import ResearchPaper

from backend.models.slr_schemas import (
    SLRProtocol,
    SLRReviewDecision,
    StudyExtractionDecision,
    StudyExtractionOutput
)

from backend.services.slr_service import (
    screen_research_papers
)

from backend.services.slr_review_service import (
    approve_slr_screening
)

from backend.services.study_extraction_service import (
    extract_study_data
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
        doi="10.0000/test-rag-001",

        title="RAG Factual Accuracy Study",

        year=2025,

        source="Test",

        abstract=(

            "This study evaluates factual accuracy. "

            "The method uses dense retrieval. "

            "Experiments use the HotpotQA dataset. "

            "The system achieved 85% accuracy. "

            "Evaluation was limited to English questions."

        )
    ),

    ResearchPaper(

        paper_id="P002",

        doi="10.0000/test-rag-002",
        title="Clinical RAG Applications",

        year=2025,

        source="Test",

        abstract=""
    ),

    ResearchPaper(

        paper_id="P003",

        title="Satellite Image Analysis",

        year=2024,

        source="Test",

        abstract="Evaluation of satellite imagery."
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
            record_id="S0001",
            decision="include",
            reason="Relevant research."
        ),

        SLRReviewDecision(
            record_id="S0002",
            decision="include",
            reason="Relevant after manual review."
        ),

        SLRReviewDecision(
            record_id="S0003",
            decision="exclude",
            reason="Unrelated research topic."
        )

    ]
)


# Simulate an AI-generated extraction
mock_output = StudyExtractionOutput(

    studies=[

        StudyExtractionDecision(

            record_id="S0001",

            objective=(
                "This study evaluates factual accuracy."
            ),

            methodology=(
                "The method uses dense retrieval."
            ),

            dataset=(
                "Experiments use the HotpotQA dataset."
            ),

            # Intentionally fabricated result
            findings=(
                "The system achieved 99% accuracy."
            ),

            limitations=(
                "Evaluation was limited to English questions."
            )

        )

    ]
)


mock_response = {

    "parsed": mock_output,

    "model": "gpt-6-luna",

    "input_tokens": 300,

    "output_tokens": 150,

    "total_tokens": 450

}


with patch(
    "backend.services.study_extraction_service."
    "check_integrity_cached",

    return_value=SimpleNamespace(
        status="no_issues_found",
        errors=[],
        safe_to_use_as_evidence=True
    )

) as mock_integrity, patch(

    "backend.services.study_extraction_service."
    "generate_structured_response",

    return_value=mock_response

) as mock_llm:

    result = extract_study_data(review)

    assert mock_integrity.call_count == 2
    assert mock_llm.call_count == 1


studies = result["studies"]


print("Total included:", result["total_included"])
print("Total processed:", result["total_processed"])


for study in studies:

    print("\n" + "=" * 50)

    print("Title:", study.paper.title)

    print("Status:", study.status)

    print("Evidence level:", study.evidence_level)

    print("Objective:", study.objective)

    print("Methodology:", study.methodology)

    print("Dataset:", study.dataset)

    print("Findings:", study.findings)

    print("Limitations:", study.limitations)

    print("Warnings:", study.warnings)


assert len(studies) == 2

assert studies[0].objective is not None

assert studies[0].methodology is not None

assert studies[0].dataset is not None

assert studies[0].findings is None

assert studies[0].limitations is not None

assert studies[0].status == "partially_extracted"

assert studies[1].status == "no_evidence"

assert studies[1].evidence_level == "unavailable"

assert result["total_tokens"] == 450

assert not result["errors"]


print("\nApproved paper extraction: PASS")
print("Excluded paper protection: PASS")
print("Methodology extraction: PASS")
print("Dataset extraction: PASS")
print("Fabricated finding rejection: PASS")
print("Missing abstract handling: PASS")
print("Evidence level tracking: PASS")
print("Token and cost tracking: PASS")


# Reject extraction without human approval
try:

    extract_study_data(

        review.model_copy(
            update={"approved": False}
        )

    )

except ValueError:

    print("Human approval protection: PASS")

else:

    raise AssertionError(
        "Unapproved extraction was accepted."
    )


print("\nStudy data extraction tests passed!")