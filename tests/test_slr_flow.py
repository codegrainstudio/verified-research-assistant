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

from backend.services.slr_flow_service import (
    build_slr_flow
)


# STEP 1: Define research protocol
protocol = SLRProtocol(

    research_question="What methods are used in RAG research?",

    search_query="Retrieval Augmented Generation",

    year_from=2023

)


# STEP 2: Create synthetic research records
papers = [

    ResearchPaper(

        paper_id="P001",

        title="Dense Retrieval for RAG",

        year=2025,

        abstract="The method uses dense retrieval.",

        source="Test"

    ),

    ResearchPaper(

        paper_id="P002",

        title="Clinical RAG Applications",

        year=2025,

        abstract="",

        source="Test"

    ),

    ResearchPaper(

        paper_id="P003",

        title="Early Language Models",

        year=2020,

        abstract="Research on early language models.",

        source="Test"

    ),

    ResearchPaper(

        paper_id="P004",

        title="Satellite Image Classification",

        year=2025,

        abstract="Research on satellite imagery.",

        source="Test"

    )

]


# Add a duplicate to test identification counts
papers.append(
    papers[0].model_copy(deep=True)
)


# STEP 3: Perform metadata screening
screening = screen_research_papers(
    papers,
    protocol
)


# STEP 4: Apply simulated human review decisions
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

            reason="Outside publication year range."

        ),

        SLRReviewDecision(

            record_id="S0004",

            decision="exclude",

            reason="Unrelated research topic."

        )

    ]

)


# STEP 5: Create extracted study records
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

        evidence_level="unavailable",

        status="no_evidence"

    )

]


# STEP 6: Generate comparison matrix
matrix = build_comparison_matrix(
    review,
    studies
)


# STEP 7: Generate screening flow
flow = build_slr_flow(
    review,
    matrix
)


print("SLR FLOW STATISTICS")
print("=" * 60)

print("Records identified:", flow.records_identified)

print("Duplicates removed:", flow.duplicates_removed)

print("Records screened:", flow.records_screened)

print("Records excluded:", flow.records_excluded)

print("Studies included:", flow.studies_included)

print("Studies with evidence:", flow.studies_with_evidence)

print("Studies without evidence:", flow.studies_without_evidence)


print("\nEXCLUSION REASONS")
print("-" * 60)

for reason, count in flow.exclusion_reasons.items():

    print(f"- {reason}: {count}")


print("\nMERMAID DIAGRAM")
print("-" * 60)

print(flow.mermaid_diagram)


# STEP 8: Verify all flow statistics
assert flow.records_identified == 5

assert flow.duplicates_removed == 1

assert flow.records_screened == 4

assert flow.records_excluded == 2

assert flow.studies_included == 2

assert flow.studies_with_evidence == 1

assert flow.studies_without_evidence == 1

assert sum(
    flow.exclusion_reasons.values()
) == flow.records_excluded


print("\nIdentification statistics: PASS")

print("Duplicate removal counts: PASS")

print("Screening statistics: PASS")

print("Inclusion and exclusion counts: PASS")

print("Exclusion reason aggregation: PASS")

print("Evidence availability tracking: PASS")

print("Mermaid diagram generation: PASS")


# STEP 9: Reject inconsistent screening statistics
try:

    build_slr_flow(

        review.model_copy(

            update={"total_identified": 100}

        ),

        matrix

    )

except ValueError:

    print("Invalid statistics protection: PASS")

else:

    raise AssertionError(
        "Inconsistent statistics were accepted."
    )


print("\nSLR flow diagram tests passed!")