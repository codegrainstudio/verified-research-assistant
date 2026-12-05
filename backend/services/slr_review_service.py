from backend.models.slr_schemas import (
    SLRProtocol,
    ScreeningResult,
    SLRReviewDecision,
    ReviewedRecord,
    SLRReviewResult
)


def get_review_records(
    screening: ScreeningResult
) -> list[dict]:
    """
    Prepare preliminary screening results for human review.
    """

    return [

        {
            "record_id": f"S{index:04d}",
            "paper": item.paper.model_dump(),
            "status": item.status,
            "reasons": item.reasons
        }

        for index, item in enumerate(
            screening.decisions,
            start=1
        )

    ]


def approve_slr_screening(
    screening: ScreeningResult,
    protocol: SLRProtocol,
    human_decisions: list[SLRReviewDecision]
) -> SLRReviewResult:
    """
    Finalize SLR screening through explicit human decisions.
    """

    review_records = get_review_records(screening)

    expected_ids = {
        item["record_id"]
        for item in review_records
    }

    decision_map = {}

    # Validate human decisions
    for item in human_decisions:

        decision = SLRReviewDecision.model_validate(
            item
        )

        if decision.record_id not in expected_ids:

            raise ValueError(
                f"Unknown record: {decision.record_id}"
            )

        if decision.record_id in decision_map:

            raise ValueError(
                f"Duplicate decision: {decision.record_id}"
            )

        if not decision.reason.strip():

            raise ValueError(
                "A human review reason is required."
            )

        decision_map[decision.record_id] = decision

    # Prevent incomplete review approval
    if set(decision_map) != expected_ids:

        raise ValueError(
            "All screening records must be reviewed."
        )

    if not expected_ids:

        raise ValueError(
            "No research records available for review."
        )

    reviewed_records = []

    included_papers = []

    # Apply approved human decisions
    for index, item in enumerate(
        screening.decisions,
        start=1
    ):

        record_id = f"S{index:04d}"

        decision = decision_map[record_id]

        reviewed = ReviewedRecord(

            record_id=record_id,

            paper=item.paper,

            preliminary_status=item.status,

            preliminary_reasons=item.reasons.copy(),

            final_decision=decision.decision,

            human_reason=decision.reason.strip()
        )

        reviewed_records.append(reviewed)

        if decision.decision == "include":

            included_papers.append(item.paper)

    return SLRReviewResult(

        protocol=protocol,

        total_identified=screening.total_identified,

        duplicates_removed=screening.duplicates_removed,

        total_screened=screening.total_screened,

        included=len(included_papers),

        excluded=(
            screening.total_screened
            - len(included_papers)
        ),

        approved=True,

        records=reviewed_records,

        included_papers=included_papers
    )