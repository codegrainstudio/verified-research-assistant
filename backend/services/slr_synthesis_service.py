from backend.models.state import initialize_state

from backend.services.paper_service import normalize_doi
from backend.services.evidence_integrity_service import screen_evidence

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
    evidence_papers = {}

    warnings = []

    # STEP 1: Convert validated study fields into evidence
    for row in matrix.rows:

        paper = approved_records[
            row.record_id
        ].paper

        # Only successful, integrity-screened extraction rows can be used.
        if (
            row.evidence_level != "abstract"
            or row.extraction_status not in {
                "extracted", "partially_extracted"
            }
        ):
            warnings.append(
                f"{row.record_id}: No usable extracted evidence."
            )
            continue

        doi = normalize_doi(paper.doi)
        if not doi:
            warnings.append(
                f"{row.record_id}: DOI unavailable; synthesis blocked."
            )
            continue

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

                source_url=paper.url or f"https://doi.org/{doi}",
                source_doi=doi,
                source_kind="academic_abstract",
                page_number=None

            )
        )

        evidence_papers[f"SLR-{row.record_id}"] = paper

    # Recheck the gate before any claim-generation or verification call.
    # The integrity service caches completed checks, so valid repeated
    # checks do not require duplicate network requests within the TTL.
    screening = screen_evidence(evidence)
    warnings.extend(screening["warnings"])

    for item in screening["accepted"]:
        if item.integrity_status != "no_issues_found":
            warnings.append(
                f"{item.evidence_id}: Integrity not cleared: "
                f"{item.integrity_status}."
            )

    evidence = [
        item for item in screening["accepted"]
        if item.integrity_status == "no_issues_found"
    ]

    # Never give the agents blocked studies as background metadata.
    cleared_papers = [
        evidence_papers[item.evidence_id]
        for item in evidence
    ]

    if not evidence:
        return {
            "status": "insufficient_evidence",
            "report": None,
            "total_included": len(approved_records),
            "studies_with_evidence": 0,
            "studies_without_evidence": len(approved_records),
            "supported_claims": 0,
            "unsupported_claims": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "estimated_cost": 0.0,
            "execution_logs": ["SLR synthesis skipped: no cleared evidence."],
            "errors": list(dict.fromkeys(warnings))
        }

    # STEP 2: Initialize shared agent state
    state = initialize_state(

        review.protocol.research_question

    )

    state.update({

        "input_valid": True,

        "approved": True,

        "status": "research_completed",

        "papers": cleared_papers,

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

            "errors": list(dict.fromkeys(state["errors"] + warnings)),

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

            "errors": list(dict.fromkeys(state["errors"] + warnings)),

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

        "errors": list(dict.fromkeys(state["errors"] + warnings))

    }