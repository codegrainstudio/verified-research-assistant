from backend.models.slr_schemas import (
    SLRProtocol,
    SLRReviewDecision
)

from backend.services.research_service import (
    search_research_papers
)

from backend.services.slr_service import (
    screen_research_papers
)

from backend.services.semantic_screening_service import (
    screen_semantically
)

from backend.services.slr_review_service import (
    get_review_records,
    approve_slr_screening
)

from backend.services.study_extraction_service import (
    extract_study_data
)

from backend.services.comparison_matrix_service import (
    build_comparison_matrix
)

from backend.services.slr_report_service import (
    generate_slr_report
)


def prepare_slr_review(
    protocol: SLRProtocol,
    limit: int = 15,
    sources: list[str] | None = None
) -> dict:
    """
    Search research papers and prepare preliminary
    screening results for human approval.
    """

    # Validate the maximum number of candidate papers
    if not 1 <= limit <= 50:

        raise ValueError(
            "Paper limit must be between 1 and 50."
        )

    # STEP 1: Search actual academic databases
    search_result = search_research_papers(

        query=protocol.search_query,

        limit=limit,

        sources=sources,

        parallel=True

    )

    papers = search_result.get("papers", [])

    if not papers:

        return {

            "status": "no_papers",

            "protocol": protocol,

            "total_papers": 0,

            "review_records": [],

            "total_tokens": 0,

            "estimated_cost": 0.0,

            "errors": search_result.get(
                "errors", []
            )

        }

    # STEP 2: Apply metadata screening
    metadata_screening = screen_research_papers(

        papers,

        protocol

    )

    # STEP 3: Apply AI-based semantic screening
    semantic_result = screen_semantically(

        metadata_screening,

        protocol

    )

    screening = semantic_result["screening"]

    # STEP 4: Prepare records for human review
    review_records = get_review_records(
        screening
    )

    # Preserve original search statistics separately
    search_summary = {

        "query": protocol.search_query,

        "status": search_result.get("status"),

        "total_retrieved": search_result.get(
            "total_retrieved"
        ),

        "total_unique": search_result.get(
            "total_unique"
        ),

        "total_returned": len(papers),

        "sources": search_result.get(
            "sources", {}
        )

    }

    return {

        "status": "awaiting_human_review",

        "protocol": protocol,

        "search_summary": search_summary,

        "screening": screening,

        "review_records": review_records,

        "total_papers": len(papers),

        "total_tokens": semantic_result[
            "total_tokens"
        ],

        "estimated_cost": semantic_result[
            "estimated_cost"
        ],

        "errors": (

            search_result.get("errors", [])

            + semantic_result["errors"]

        )

    }


def complete_slr_review(
    prepared_review: dict,
    human_decisions: list[SLRReviewDecision]
) -> dict:
    """
    Complete the SLR workflow after explicit human review.
    """

    # Prevent processing before preliminary screening
    if prepared_review["status"] != "awaiting_human_review":

        raise ValueError(
            "No SLR screening awaiting human review."
        )

    # STEP 1: Apply human screening decisions
    review = approve_slr_screening(

        prepared_review["screening"],

        prepared_review["protocol"],

        human_decisions

    )

    # STEP 2: Extract evidence from included studies
    extraction = extract_study_data(
        review
    )

    # STEP 3: Generate study comparison matrix
    matrix = build_comparison_matrix(

        review,

        extraction["studies"]

    )

    # STEP 4: Generate the complete SLR report
    report = generate_slr_report(

        review,

        matrix

    )

    # Calculate cumulative LLM token consumption
    total_tokens = (

        prepared_review["total_tokens"]

        + extraction["total_tokens"]

        + report.total_tokens

    )

    # Calculate cumulative estimated API cost
    estimated_cost = (

        prepared_review["estimated_cost"]

        + extraction["estimated_cost"]

        + report.estimated_cost

    )

    # Preserve errors from all pipeline stages
    errors = (

        prepared_review["errors"]

        + extraction["errors"]

        + report.errors

    )

    # Document the scope of the candidate collection
    search_summary = prepared_review["search_summary"]

    scope_note = (

        "\n\n## 13. Search Scope and API Usage\n\n"

        f"- Search query: {search_summary['query']}\n"

        f"- Search results retrieved: "
        f"{search_summary['total_retrieved']}\n"

        f"- Search results returned for screening: "
        f"{search_summary['total_returned']}\n"

        f"- Total LLM tokens: {total_tokens}\n"

        f"- Estimated API cost: ${estimated_cost:.8f}\n\n"

        "The screening flow covers the bounded candidate "
        "collection returned by the search engine, not "
        "every record available in academic databases."

    )

    # Update final report with complete pipeline metrics
    report = report.model_copy(

        update={

            "status": (

                "partial"

                if errors and report.status == "completed"

                else report.status

            ),

            "total_tokens": total_tokens,

            "estimated_cost": estimated_cost,

            "errors": errors,

            "markdown_report": (
                report.markdown_report
                + scope_note
            )

        }

    )

    return {

        "status": report.status,

        "review": review,

        "studies": extraction["studies"],

        "matrix": matrix,

        "report": report,

        "search_summary": search_summary,

        "total_tokens": total_tokens,

        "estimated_cost": estimated_cost,

        "errors": errors

    }