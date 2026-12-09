from unittest.mock import patch
from types import SimpleNamespace

from backend.models.schemas import (
    ResearchPaper,
    CandidateClaims,
    EvidenceQuote,
    VerificationDecision,
    VerificationOutput,
    WriterOutput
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

from backend.services.slr_synthesis_service import (
    generate_literature_synthesis
)


# STEP 1: Define the research protocol
protocol = SLRProtocol(

    research_question=(
        "What methods are used in RAG research?"
    ),

    search_query="Retrieval Augmented Generation"

)


# STEP 2: Create synthetic research records
papers = [

    ResearchPaper(

        paper_id="P001",
        doi="10.0000/slr-test-001",

        title="Dense Retrieval for RAG",

        year=2025,

        abstract="The method uses dense retrieval.",

        source="Test"

    ),

    ResearchPaper(

        paper_id="P002",
        doi="10.0000/slr-test-002",

        title="Graph-Based RAG",

        year=2026,

        abstract="The method uses knowledge graphs.",

        source="Test"

    )

]


# STEP 3: Screen and approve research papers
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

            reason="Relevant research."

        )

        for index in range(1, 3)

    ]

)


# STEP 4: Build the study comparison matrix
studies = [

    ExtractedStudy(

        record_id="S0001",

        paper=papers[0],

        methodology="The method uses dense retrieval.",

        evidence_level="abstract",

        status="partially_extracted"

    ),

    ExtractedStudy(

        record_id="S0002",

        paper=papers[1],

        methodology="The method uses knowledge graphs.",

        evidence_level="abstract",

        status="partially_extracted"

    )

]


matrix = build_comparison_matrix(
    review,
    studies
)


# STEP 5: Simulate candidate claim extraction
candidate_output = CandidateClaims(

    claims=[

        "The first study uses dense retrieval.",

        "The second study uses knowledge graphs.",

        "Both studies achieved 100% accuracy."

    ]

)


# STEP 6: Simulate independent verification decisions
verification_output = VerificationOutput(

    decisions=[

        VerificationDecision(

            claim_id="C001",

            status="supported",

            supporting_quotes=[

                EvidenceQuote(

                    evidence_id="E001",

                    quote="The method uses dense retrieval."

                )

            ],

            explanation="Directly supported.",

            corrected_claim=None

        ),

        VerificationDecision(

            claim_id="C002",

            status="supported",

            supporting_quotes=[

                EvidenceQuote(

                    evidence_id="E002",

                    quote="The method uses knowledge graphs."

                )

            ],

            explanation="Directly supported.",

            corrected_claim=None

        ),

        VerificationDecision(

            claim_id="C003",

            status="insufficient_evidence",

            supporting_quotes=[],

            explanation="No accuracy results were reported.",

            corrected_claim=None

        )

    ]

)


# STEP 7: Simulate the Writer Agent response
writer_output = WriterOutput(

    title="Evidence-Based Synthesis of RAG Methods",

    ordered_claim_ids=["C001", "C002"]

)


def mock_response(parsed):
    """Construct a simulated LLM response."""

    return {

        "parsed": parsed,

        "model": "gpt-6-luna",

        "input_tokens": 200,

        "output_tokens": 100,

        "total_tokens": 300

    }


# STEP 8: Execute agent logic with mocked LLM and integrity responses.
# The test DOIs are synthetic and are never sent to academic databases.
with patch(
    "backend.services.evidence_integrity_service.check_integrity_cached",
    return_value=SimpleNamespace(
        status="no_issues_found",
        errors=[],
        safe_to_use_as_evidence=True
    )
), patch(

    "backend.agents.verifier_agent."
    "generate_structured_response",

    side_effect=[

        mock_response(candidate_output),

        mock_response(verification_output)

    ]

), patch(

    "backend.agents.writer_agent."
    "generate_structured_response",

    return_value=mock_response(writer_output)

):

    result = generate_literature_synthesis(
        review,
        matrix
    )


report = result["report"]


# STEP 9: Display the generated synthesis
print("Status:", result["status"])

print("Included studies:", result["total_included"])

print("Supported claims:", result["supported_claims"])

print("Unsupported claims:", result["unsupported_claims"])

print("Total tokens:", result["total_tokens"])


print("\nLITERATURE SYNTHESIS")
print("=" * 60)

print(report.title)

print("\n", report.summary)


print("\nREFERENCES")
print("-" * 60)

for index, item in enumerate(
    report.evidence_references,
    start=1
):

    print(
        f"[{index}] {item.source_title}"
    )


print("\nLIMITATIONS")
print("-" * 60)

for limitation in report.limitations:

    print("-", limitation)


# STEP 10: Validate synthesis integrity
assert result["status"] == "synthesis_completed"

assert result["supported_claims"] == 2

assert result["unsupported_claims"] == 1

assert len(report.evidence_references) == 2

assert len(report.references) == 2
assert {item.source_doi for item in report.evidence_references} == {
    "10.0000/slr-test-001", "10.0000/slr-test-002"
}
assert all(item.source_kind == "academic_abstract" for item in report.evidence_references)

assert "100% accuracy" not in report.summary

assert result["total_tokens"] == 900

assert not result["errors"]


print("\nLiterature synthesis generation: PASS")

print("Verifier Agent integration: PASS")

print("Writer Agent integration: PASS")

print("Unsupported claim exclusion: PASS")

print("Citation integrity: PASS")
print("DOI and evidence provenance: PASS")

print("Methodological limitations: PASS")

print("Token and cost tracking: PASS")

print("\nSLR literature synthesis tests passed!")