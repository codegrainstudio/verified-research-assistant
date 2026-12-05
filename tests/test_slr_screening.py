from backend.models.schemas import ResearchPaper

from backend.models.slr_schemas import SLRProtocol

from backend.services.slr_service import (
    screen_research_papers
)


protocol = SLRProtocol(

    research_question=(
        "How does RAG improve factual accuracy?"
    ),

    search_query="Retrieval Augmented Generation",

    year_from=2023,
    year_to=2026,

    open_access_only=True,
    require_abstract=True,

    inclusion_criteria=[
        "Studies related to RAG",
        "Studies evaluating factual accuracy"
    ],

    exclusion_criteria=[
        "Studies outside the publication year range"
    ]
)


# Synthetic research records
papers = [

    ResearchPaper(
        paper_id="P001",
        title="Retrieval Augmented Generation Evaluation",
        year=2025,
        abstract="Evaluation of RAG factual accuracy.",
        is_open_access=True,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P002",
        title="Early Neural Language Models",
        year=2020,
        abstract="An early language model study.",
        is_open_access=True,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P003",
        title="Advanced Retrieval Techniques",
        year=2024,
        abstract="Evaluation of retrieval techniques.",
        is_open_access=False,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P004",
        title="Medical RAG Applications",
        year=2025,
        abstract="",
        is_open_access=True,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P005",
        title="Reliable Generative AI Systems",
        year=None,
        abstract="Research on generative AI reliability.",
        is_open_access=None,
        source="Test"
    )

]

# Add duplicate record
papers.append(
    papers[0].model_copy(deep=True)
)


result = screen_research_papers(
    papers,
    protocol
)


print("Total identified:", result.total_identified)
print("Duplicates removed:", result.duplicates_removed)
print("Total screened:", result.total_screened)
print("Eligible:", result.eligible)
print("Excluded:", result.excluded)
print("Manual review:", result.manual_review)


print("\nSCREENING DECISIONS")
print("=" * 50)

for item in result.decisions:

    print("\nTitle:", item.paper.title)
    print("Status:", item.status)

    for reason in item.reasons:
        print("-", reason)


assert result.total_identified == 6
assert result.duplicates_removed == 1
assert result.total_screened == 5
assert result.eligible == 1
assert result.excluded == 2
assert result.manual_review == 2

# Verify screening count consistency
assert result.total_identified == (
    result.duplicates_removed
    + result.total_screened
)

assert result.total_screened == (
    result.eligible
    + result.excluded
    + result.manual_review
)

print("\nDeduplication: PASS")
print("Publication year filtering: PASS")
print("Open access filtering: PASS")
print("Missing metadata handling: PASS")
print("Screening count consistency: PASS")

print("\nSLR screening tests passed!")