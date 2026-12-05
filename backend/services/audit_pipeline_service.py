from backend.services.audit_extraction_service import (
    extract_document_claims
)

from backend.services.audit_evidence_service import (
    retrieve_claim_evidence
)

from backend.services.audit_verification_service import (
    verify_document_claims
)

from backend.services.audit_correction_service import (
    generate_correction_suggestions
)


def prepare_document_audit(
    file_path: str,
    source_title: str | None = None,
    source_doi: str | None = None,
    max_chunks: int | None = None,
    max_claims: int | None = 10,
    evidence_limit: int = 5,
    allow_external_search: bool = False
) -> dict:
    """
    Execute document extraction, external research,
    claim verification and correction recommendations.
    """

    # Require authorization before external processing
    if not allow_external_search:

        raise ValueError(
            "External document processing is not authorized."
        )

    if max_claims is not None and max_claims < 1:

        raise ValueError(
            "Maximum claims must be greater than zero."
        )

    if not 1 <= evidence_limit <= 15:

        raise ValueError(
            "Evidence limit must be between 1 and 15."
        )

    # STEP 1: Extract factual document claims
    audit = extract_document_claims(

        file_path=file_path,

        max_chunks=max_chunks

    )

    if audit.status == "failed":

        return {

            "status": "failed",

            "audit": audit,

            "evidence_bundles": [],

            "suggestions": [],

            "errors": audit.errors

        }

    # STEP 2: Select claims for external verification
    selected_claims = (

        audit.claims[:max_claims]

        if max_claims is not None

        else audit.claims

    )

    evidence_bundles = []

    # STEP 3: Retrieve external academic evidence
    for claim in selected_claims:

        bundle = retrieve_claim_evidence(

            claim=claim,

            limit=evidence_limit,

            source_title=source_title,

            source_doi=source_doi,

            allow_external_search=allow_external_search

        )

        evidence_bundles.append(bundle)

    # STEP 4: Verify claims using the Verifier Agent
    verified_audit = verify_document_claims(

        audit,

        evidence_bundles

    )

    # STEP 5: Generate human-reviewable recommendations
    suggestions = generate_correction_suggestions(
        verified_audit
    )

    return {

        "status": (

            "awaiting_human_review"

            if verified_audit.claims

            else "no_claims"

        ),

        "audit": verified_audit,

        "evidence_bundles": evidence_bundles,

        "suggestions": suggestions,

        "total_claims": verified_audit.total_claims,

        "claims_selected_for_verification": len(
            selected_claims
        ),

        "total_tokens": verified_audit.total_tokens,

        "estimated_cost": verified_audit.estimated_cost,

        "errors": verified_audit.errors

    }