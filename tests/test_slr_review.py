from backend.models.schemas import ResearchPaper

from backend.models.slr_schemas import (
    SLRProtocol,
    SLRReviewDecision
)

from backend.services.slr_service import (
    screen_research_papers
)

from backend.services.slr_review_service import (
    get_review_records,
    approve_slr_screening
)


protocol = SLRProtocol(

    research_question="How does RAG improve factual accuracy?",

    search_query="Retrieval Augmented Generation",

    year_from=2023,

    require_abstract=True
)


# Synthetic research records
papers = [

    ResearchPaper(
        paper_id="P001",
        title="RAG Accuracy Evaluation",
        abstract="Evaluation of RAG factual accuracy.",
        year=2025,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P002",
        title="Early Language Models",
        abstract="Research on early language models.",
        year=2020,
        source="Test"
    ),

    ResearchPaper(
        paper_id="P003",
        title="Medical RAG Applications",
        abstract="",
        year=2025,
        source="Test"
    )

]


screening = screen_research_papers(
    papers,
    protocol
)


records = get_review_records(screening)

print("PRELIMINARY SCREENING")
print("=" * 50)

for record in records:

    print(
        record["record_id"],
        "|",
        record["paper"]["title"],
        "|",
        record["status"]
    )


# Simulated decisions made by a human reviewer
human_decisions = [

    SLRReviewDecision(
        record_id="S0001",
        decision="include",
        reason="Relevant to the research question."
    ),

    SLRReviewDecision(
        record_id="S0002",
        decision="exclude",
        reason="Outside the publication year range."
    ),

    SLRReviewDecision(
        record_id="S0003",
        decision="include",
        reason="Relevant after additional manual inspection."
    )

]


result = approve_slr_screening(
    screening,
    protocol,
    human_decisions
)


print("\nFINAL SCREENING")
print("=" * 50)

for record in result.records:

    print("\nRecord ID:", record.record_id)
    print("Title:", record.paper.title)
    print("Original status:", record.preliminary_status)
    print("Final decision:", record.final_decision)
    print("Human reason:", record.human_reason)


print("\nTotal screened:", result.total_screened)
print("Included:", result.included)
print("Excluded:", result.excluded)
print("Human approved:", result.approved)


assert result.approved is True

assert result.included == 2

assert result.excluded == 1

assert len(result.included_papers) == 2

assert result.records[2].preliminary_status == "manual_review"

assert result.records[2].final_decision == "include"

assert screening.decisions[2].status == "manual_review"

print("\nHuman approval: PASS")
print("Manual decision override: PASS")
print("Preliminary screening preservation: PASS")
print("Audit trail preservation: PASS")


# Test invalid review submissions
def expect_rejection(decisions):

    try:

        approve_slr_screening(
            screening,
            protocol,
            decisions
        )

    except ValueError:

        return True

    raise AssertionError(
        "Invalid review should not be approved."
    )


# Test incomplete review
assert expect_rejection(
    human_decisions[:2]
)

print("Incomplete review protection: PASS")


# Test duplicate decisions
assert expect_rejection(
    human_decisions + [human_decisions[0]]
)

print("Duplicate decision protection: PASS")


# Test unknown record ID
assert expect_rejection(

    human_decisions + [

        SLRReviewDecision(
            record_id="UNKNOWN",
            decision="include",
            reason="Invalid record."
        )

    ]
)

print("Unknown record protection: PASS")


# Test missing human reason
assert expect_rejection([

    human_decisions[0].model_copy(
        update={"reason": " "}
    ),

    *human_decisions[1:]

])

print("Missing reason protection: PASS")


# Verify final screening count
assert result.total_screened == (
    result.included + result.excluded
)

print("Final screening consistency: PASS")

print("\nSLR human review tests passed!")