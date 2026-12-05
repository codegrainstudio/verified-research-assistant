from backend.models.state import initialize_state

from backend.models.schemas import (
    Evidence,
    ResearchReport
)

from backend.models.slr_schemas import (
    SLRReviewResult,
    StudyComparisonMatrix
)

from backend.agents.researcher_agent import (
    get_paper_source_id
)

from backend.agents.verifier_agent import (
    verifier_agent_node,
    MAX_EVIDENCE
)

from backend.agents.writer_agent import (
    writer_agent_node
)


SYNTHESIS_FIELDS = [

    "objective",
    "methodology",
    "dataset",
    "findings",
    "limitations"

]


def normalize_text(text: str) -> str:
    """Normalize whitespace for evidence validation."""

    return " ".join(text.split())


def generate_literature_synthesis(
    review: SLRReviewResult,
    matrix: StudyComparisonMatrix
) -> dict:
    """
    Generate a literature synthesis using only verified
    evidence from human-approved research studies.
    """

    # Prevent synthesis before human approval
    if not review.approved:

        raise ValueError(
            "SLR screening must be approved first."
        )

    # Build a lookup of approved research records
    approved_records = {

        record.record_id: record

        for record in review.records

        if record.final_decision == "include"

    }

    matrix_ids = [
        row.record_id
        for row in matrix.rows
    ]

    # Validate matrix completeness and record uniqueness
    if (

        set(matrix_ids) != set(approved_records)

        or len(matrix_ids) != len(set(matrix_ids))

    ):

        raise ValueError(
            "Comparison matrix does not match approved studies."
        )

    if (
        matrix.research_question
        != review.protocol.research_question
    ):

        raise ValueError(
            "Research question mismatch."
        )

    evidence = []

    warnings = []

    # STEP 1: Convert validated study fields into evidence
    for row in matrix.rows:

        paper = approved_records[
            row.record_id
        ].paper

        abstract = normalize_text(
            paper.abstract or ""
        )

        passages = []

        # Revalidate every extracted field against the abstract
        for field in SYNTHESIS_FIELDS:

            value = getattr(row, field)

            if not value:

                continue

            quote = normalize_text(value)

            if (
                row.evidence_level == "abstract"
                and quote
                and quote in abstract
            ):

                passages.append(
                    f"{field.capitalize()}: {quote}"
                )

            else:

                warnings.append(
                    f"{row.record_id}: "
                    f"Unsupported {field} rejected."
                )

        # Skip records without usable evidence
        if not passages:

            continue

        evidence.append(

            Evidence(

                evidence_id=f"SLR-{row.record_id}",

                source_id=get_paper_source_id(paper),

                source_title=paper.title,

                passage="\n".join(passages),

                source_url=paper.url,

                page_number=None

            )
        )

    # STEP 2: Initialize shared agent state
    state = initialize_state(

        review.protocol.research_question

    )

    state.update({

        "input_valid": True,

        "approved": True,

        "status": "research_completed",

        "papers": review.included_papers,

        "evidence": evidence

    })

    # STEP 3: Verify candidate synthesis claims
    state.update(
        verifier_agent_node(state)
    )

    if state["status"] == "verification_failed":

        return {

            "status": "synthesis_failed",

            "report": None,

            "total_tokens": state["total_tokens"],

            "estimated_cost": state["estimated_cost"],

            "errors": state["errors"],

            "execution_logs": state["execution_logs"]

        }

    # STEP 4: Generate a report from supported claims only
    # Do not perform additional searches outside the
    # human-approved SLR research collection.
    state.update(
        writer_agent_node(state)
    )

    if not state.get("final_report"):

        return {

            "status": "synthesis_failed",

            "report": None,

            "total_tokens": state["total_tokens"],

            "estimated_cost": state["estimated_cost"],

            "errors": state["errors"],

            "execution_logs": state["execution_logs"]

        }

    report = ResearchReport.model_validate(
        state["final_report"]
    )

    # STEP 5: Record methodological limitations
    limitations = list(report.limitations)

    limitations.append(

        "This synthesis is based on available research "
        "abstracts rather than full-text assessment."

    )

    limitations.append(

        "Results reported using different datasets and "
        "evaluation metrics are not directly comparable."

    )

    limitations.append(

        "No statistical meta-analysis was performed."

    )

    missing_studies = (
        len(approved_records) - len(evidence)
    )

    if missing_studies:

        limitations.append(

            f"{missing_studies} included studies had "
            "no usable extracted evidence."

        )

    if len(evidence) > MAX_EVIDENCE:

        limitations.append(

            f"Verification was limited to a maximum of "
            f"{MAX_EVIDENCE} evidence passages."

        )

    limitations.extend(warnings)

    report = report.model_copy(

        update={
            "limitations": limitations
        }

    )

    # STEP 6: Return synthesis and execution metrics
    return {

        "status": (

            "synthesis_completed"

            if report.claims

            else "insufficient_evidence"

        ),

        "report": report,

        "total_included": len(approved_records),

        "studies_with_evidence": len(evidence),

        "studies_without_evidence": missing_studies,

        "supported_claims": len(report.claims),

        "unsupported_claims": len(
            state["unsupported_claims"]
        ),

        "input_tokens": state["input_tokens"],

        "output_tokens": state["output_tokens"],

        "total_tokens": state["total_tokens"],

        "estimated_cost": state["estimated_cost"],

        "execution_logs": state["execution_logs"],

        "errors": state["errors"]

    }