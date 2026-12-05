from collections import Counter

from backend.models.slr_schemas import (
    SLRReviewResult,
    StudyComparisonMatrix,
    SLRFlowData
)


def build_slr_flow(
    review: SLRReviewResult,
    matrix: StudyComparisonMatrix
) -> SLRFlowData:
    """
    Generate a PRISMA-style screening flow using
    actual research records and human review decisions.
    """

    # Require completed human review
    if not review.approved:

        raise ValueError(
            "SLR screening must be approved first."
        )

    identified = review.total_identified

    duplicates = review.duplicates_removed

    screened = len(review.records)

    # Count final human-approved decisions
    included = sum(

        record.final_decision == "include"

        for record in review.records

    )

    excluded = sum(

        record.final_decision == "exclude"

        for record in review.records

    )

    # Validate screening count consistency
    if (

        identified != duplicates + screened

        or screened != included + excluded

        or screened != review.total_screened

        or included != review.included

        or excluded != review.excluded

    ):

        raise ValueError(
            "Inconsistent SLR screening statistics."
        )

    # Verify that the comparison matrix matches
    # the human-approved study collection
    approved_ids = {

        record.record_id

        for record in review.records

        if record.final_decision == "include"

    }

    matrix_ids = {

        row.record_id

        for row in matrix.rows

    }

    if (

        approved_ids != matrix_ids

        or len(matrix.rows) != included

        or matrix.total_studies != included

    ):

        raise ValueError(
            "Comparison matrix does not match included studies."
        )

    if (
        matrix.research_question
        != review.protocol.research_question
    ):

        raise ValueError(
            "Research question mismatch."
        )

    # Count studies containing usable extracted information
    with_evidence = sum(

        any([

            row.objective,

            row.methodology,

            row.dataset,

            row.findings,

            row.limitations

        ])

        for row in matrix.rows

    )

    without_evidence = included - with_evidence

    # Aggregate actual human exclusion reasons
    exclusion_reasons = Counter(

        record.human_reason.strip()

        for record in review.records

        if record.final_decision == "exclude"

    )

    # Generate Mermaid diagram from validated counts
    diagram = f"""
flowchart TD
    A["Records identified (n={identified})"]

    A --> B["Records screened (n={screened})"]

    A --> C["Duplicates removed (n={duplicates})"]

    B --> D["Studies included (n={included})"]

    B --> E["Records excluded (n={excluded})"]

    D --> F["Studies with extracted evidence (n={with_evidence})"]

    D --> G["Studies without extracted evidence (n={without_evidence})"]

    classDef primary fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef success fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef excluded fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef warning fill:#fef3c7,stroke:#d97706,color:#78350f

    class A,B primary
    class D,F success
    class C,E excluded
    class G warning
"""

    return SLRFlowData(

        records_identified=identified,

        duplicates_removed=duplicates,

        records_screened=screened,

        records_excluded=excluded,

        studies_included=included,

        studies_with_evidence=with_evidence,

        studies_without_evidence=without_evidence,

        exclusion_reasons=dict(exclusion_reasons),

        mermaid_diagram=diagram.strip()

    )