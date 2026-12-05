from backend.models.state import initialize_state

from backend.models.schemas import VerifiedClaim

from backend.models.audit_schemas import (
    DocumentAuditResult,
    AuditEvidenceBundle,
    AuditCorrectionDecision,
    AuditReviewResult
)

from backend.agents.verifier_agent import (
    verifier_agent_node
)


def approve_document_corrections(
    audit: DocumentAuditResult,
    evidence_bundles: list[AuditEvidenceBundle],
    decisions: list[AuditCorrectionDecision]
) -> AuditReviewResult:
    """
    Validate human correction decisions and independently
    verify replacement claims before approving changes.
    """

    claim_map = {
        claim.claim_id: claim
        for claim in audit.claims
    }

    bundle_map = {}

    decision_map = {}

    # STEP 1: Validate evidence bundle ownership
    for bundle in evidence_bundles:

        if bundle.claim_id not in claim_map:

            raise ValueError(
                "Unknown evidence bundle claim."
            )

        if bundle.claim_id in bundle_map:

            raise ValueError(
                "Duplicate evidence bundle."
            )

        bundle_map[bundle.claim_id] = bundle

    # STEP 2: Validate all human correction decisions
    for item in decisions:

        decision = AuditCorrectionDecision.model_validate(
            item
        )

        claim_id = decision.claim_id

        if claim_id not in claim_map:

            raise ValueError(
                "Unknown document claim."
            )

        if claim_id in decision_map:

            raise ValueError(
                "Duplicate correction decision."
            )

        if not decision.reason.strip():

            raise ValueError(
                "A human review reason is required."
            )

        claim = claim_map[claim_id]

        evidence_ids = set(
            decision.approved_evidence_ids
        )

        # Validate evidence references for citations and replacements
        if decision.action in {
            "add_citation",
            "replace"
        }:

            bundle = bundle_map.get(claim_id)

            if bundle is None or bundle.status == "failed":

                raise ValueError(
                    "Usable evidence bundle is required."
                )

            available_ids = {

                item.evidence_id

                for item in bundle.evidence

            }

            if (
                not evidence_ids
                or not evidence_ids.issubset(available_ids)
            ):

                raise ValueError(
                    "Invalid approved evidence references."
                )

        # Only supported claims can receive new citations
        if decision.action == "add_citation":

            verification = claim.verification

            if (

                verification is None

                or verification.status != "supported"

                or not evidence_ids.issubset(
                    set(verification.evidence_ids)
                )

            ):

                raise ValueError(
                    "Citation must support a verified claim."
                )

        # Validate proposed replacement text
        if decision.action == "replace":

            if not (
                decision.replacement_text or ""
            ).strip():

                raise ValueError(
                    "Replacement text is required."
                )

            if (

                decision.replacement_text.strip()

                == claim.original_quote.strip()

            ):

                raise ValueError(
                    "Replacement must differ from original text."
                )

        decision_map[claim_id] = decision

    # Require an explicit decision for every audited claim
    if set(decision_map) != set(claim_map):

        raise ValueError(
            "All audited claims must be reviewed."
        )

    if not claim_map:

        raise ValueError(
            "No document claims available for review."
        )

    result = AuditReviewResult(

        document_id=audit.document_id,

        approved=False

    )

    # STEP 3: Independently verify replacement statements
    for claim_id, decision in decision_map.items():

        if decision.action != "replace":

            continue

        bundle = bundle_map[claim_id]

        # Restrict verification to human-selected evidence
        selected_evidence = [

            item

            for item in bundle.evidence

            if item.evidence_id
            in decision.approved_evidence_ids

        ]

        state = initialize_state(

            "Verify the following proposed correction: "
            + decision.replacement_text

        )

        state.update({

            "input_valid": True,

            "approved": True,

            "status": "research_completed",

            "candidate_claims": [
                decision.replacement_text
            ],

            "papers": bundle.papers,

            "evidence": selected_evidence

        })

        # Reuse the existing Verifier Agent
        state.update(
            verifier_agent_node(state)
        )

        result.total_tokens += state["total_tokens"]

        result.estimated_cost += state["estimated_cost"]

        verified_claims = state.get(
            "verified_claims", []
        )

        if (
            state["status"] == "verification_failed"
            or len(verified_claims) != 1
        ):

            raise ValueError(
                f"Replacement verification failed: {claim_id}"
            )

        verification = VerifiedClaim.model_validate(
            verified_claims[0]
        )

        # Prevent approval of unsupported replacement text
        if (

            verification.status != "supported"

            or not verification.evidence_ids

            or not set(
                verification.evidence_ids
            ).issubset(
                set(decision.approved_evidence_ids)
            )

        ):

            raise ValueError(
                f"Replacement is not supported: {claim_id}"
            )

        # Preserve the original document claim identifier
        verification = verification.model_copy(

            update={
                "claim_id": claim_id
            }

        )

        result.verified_replacements.append(
            verification
        )

    # STEP 4: Preserve reviewed decisions in document order
    result.decisions = [

        decision_map[claim.claim_id]

        for claim in audit.claims

    ]

    result.approved = True

    # Original document remains unchanged
    return result