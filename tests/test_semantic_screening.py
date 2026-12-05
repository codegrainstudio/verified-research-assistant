from unittest.mock import patch

from backend.models.schemas import ResearchPaper

from backend.models.slr_schemas import (
    SLRProtocol,
    SemanticDecision,
    SemanticScreeningOutput
)

from backend.services.slr_service import (
    screen_research_papers
)

from backend.services.semantic_screening_service import (
    screen_semantically
)


protocol = SLRProtocol(

    research_question="How does RAG improve factual accuracy?",

    search_query="Retrieval Augmented Generation",

    year_from=2023,

    inclusion_criteria=[
        "Research evaluating RAG factual accuracy"
    ],

    exclusion_criteria=[
        "Research unrelated to RAG"
    ]
)


# Synthetic test records
papers = [

    ResearchPaper(
        paper_id="P001",
        title="RAG Factual Accuracy Evaluation",
        abstract="This study evaluates RAG factual accuracy.",
        year=2025,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P002",
        title="Satellite Image Classification",
        abstract="This study evaluates satellite imagery.",
        year=2025,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P003",
        title="Generative AI Reliability",
        abstract="This study investigates AI reliability.",
        year=2025,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P004",
        title="Early Language Models",
        abstract="An early language model study.",
        year=2020,
        source="Test"
    )

]


metadata_result = screen_research_papers(
    papers,
    protocol
)


# Simulated AI response with one fabricated quotation
mock_output = SemanticScreeningOutput(

    decisions=[

        SemanticDecision(
            record_id="S0001",
            status="eligible",
            reason="Directly relevant to the research question.",
            evidence_quote=(
                "This study evaluates RAG factual accuracy."
            )
        ),

        SemanticDecision(
            record_id="S0002",
            status="excluded",
            reason="Focuses on unrelated satellite imagery.",
            evidence_quote=(
                "This study evaluates satellite imagery."
            )
        ),

        SemanticDecision(
            record_id="S0003",
            status="eligible",
            reason="Claims direct relevance to RAG.",
            evidence_quote="RAG improved accuracy by 90%."
        )

    ]
)


# Mock OpenAI response to avoid API charges
mock_response = {

    "parsed": mock_output,

    "model": "gpt-6-luna",

    "input_tokens": 500,

    "output_tokens": 100,

    "total_tokens": 600

}


with patch(

    "backend.services.semantic_screening_service."
    "generate_structured_response",

    return_value=mock_response

):

    result = screen_semantically(
        metadata_result,
        protocol
    )


screening = result["screening"]

print("Total screened:", screening.total_screened)
print("Eligible:", screening.eligible)
print("Excluded:", screening.excluded)
print("Manual review:", screening.manual_review)

print("\nSCREENING DECISIONS")
print("-" * 50)

for item in screening.decisions:

    print("\nTitle:", item.paper.title)

    print("Status:", item.status)

    for reason in item.reasons:
        print("-", reason)


assert screening.eligible == 1
assert screening.excluded == 2
assert screening.manual_review == 1

assert screening.decisions[2].status == "manual_review"

assert result["requires_human_review"] is True

assert result["total_tokens"] == 600

assert not result["errors"]


print("\nSemantic relevance screening: PASS")
print("Irrelevant paper exclusion: PASS")
print("Fabricated quotation detection: PASS")
print("Metadata exclusion preservation: PASS")
print("Human review requirement: PASS")
print("Token and cost tracking: PASS")

print("\nSemantic screening tests passed!")