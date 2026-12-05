from backend.models.state import initialize_state

from backend.models.schemas import VerifiedClaim

from backend.models.audit_schemas import (
    DocumentAuditResult,
    AuditEvidenceBundle
)

from backend.agents.verifier_agent import (
    verifier_agent_node
)


def verify_document_claims(
    audit: DocumentAuditResult,
    evidence_bundles: list[AuditEvidenceBundle]
) -> DocumentAuditResult:
    """
    Verify extracted document claims against retrieved
    external academic evidence.
    """

    # Preserve the original extraction result
    result = audit.model_copy(deep=True)

    bundle_map = {}

    known_claim_ids = {
        claim.claim_id
        for claim in result.claims
    }

    # Validate evidence bundle identifiers
    for item in evidence_bundles:

        bundle = AuditEvidenceBundle.model_validate(
            item
        )

        if bundle.claim_id not in known_claim_ids:

            raise ValueError(
                "Evidence belongs to an unknown claim."
            )

        if bundle.claim_id in bundle_map:

            raise ValueError(
                "Duplicate evidence bundle."
            )

        bundle_map[bundle.claim_id] = bundle

    # STEP 1: Verify each document claim independently
    for claim in result.claims:

        # Avoid repeated verification and duplicate API costs
        if claim.verification is not None:

            continue

        bundle = bundle_map.get(
            claim.claim_id
        )

        if bundle is None:

            continue

        result.errors.extend(bundle.errors)

        # A retrieval failure does not prove a claim is false
        if bundle.status == "failed":

            continue

        # Handle absence of supporting evidence without an API call
        if not bundle.evidence:

            claim.verification = VerifiedClaim(

                claim_id=claim.claim_id,

                claim=claim.original_quote,

                status="insufficient_evidence",

                evidence_ids=[],

                explanation=(
                    "No usable external academic evidence "
                    "was retrieved."
                )

            )

            continue

        # STEP 2: Initialize isolated verification state
        state = initialize_state(

            "Evaluate the following document claim: "
            + claim.original_quote

        )

        state.update({

            "input_valid": True,

            "approved": True,

            "status": "research_completed",

            "candidate_claims": [
                claim.original_quote
            ],

            "papers": bundle.papers,

            "evidence": bundle.evidence

        })

        try:

            # Reuse the existing Verifier Agent
            state.update(
                verifier_agent_node(state)
            )

            # STEP 3: Accumulate actual API usage
            result.input_tokens += state["input_tokens"]

            result.output_tokens += state["output_tokens"]

            result.total_tokens += state["total_tokens"]

            result.estimated_cost += state["estimated_cost"]

            result.errors.extend(
                state["errors"]
            )

            if state["status"] == "verification_failed":

                continue

            verified = state.get(
                "verified_claims", []
            )

            if len(verified) != 1:

                continue

            decision = VerifiedClaim.model_validate(
                verified[0]
            )

            # Preserve the original document claim identifier
            claim.verification = decision.model_copy(

                update={

                    "claim_id": claim.claim_id,

                    "claim": claim.original_quote

                }

            )

        except Exception as error:

            result.errors.append(

                f"{claim.claim_id}: "
                f"{type(error).__name__}"

            )

    # STEP 4: Calculate verification statistics
    statuses = [

        claim.verification.status

        for claim in result.claims

        if claim.verification is not None

    ]

    result.total_claims = len(result.claims)

    result.supported_claims = statuses.count(
        "supported"
    )

    result.partially_supported_claims = statuses.count(
        "partially_supported"
    )

    result.contradicted_claims = statuses.count(
        "contradicted"
    )

    result.insufficient_evidence_claims = statuses.count(
        "insufficient_evidence"
    )

    result.conflicting_evidence_claims = statuses.count(
        "conflicting_evidence"
    )

    result.unverified_claims = (
        result.total_claims - len(statuses)
    )

    # Preserve incomplete extraction or verification status
    if (

        audit.status == "partial"

        or result.unverified_claims

        or result.errors

    ):

        result.status = "partial"

    else:

        result.status = "verification_completed"

    return result