from backend.models.audit_schemas import (
    DocumentAuditResult,
    AuditCorrectionSuggestion
)


def generate_correction_suggestions(
    audit: DocumentAuditResult
) -> list[AuditCorrectionSuggestion]:
    """
    Generate correction recommendations without
    modifying the original document.
    """

    suggestions = []

    for claim in audit.claims:

        verification = claim.verification

        # Default to manual review for unverified claims
        action = "review"

        status = "unverified"

        reason = "The claim requires verification."

        replacement = None

        evidence_ids = []

        requires_verification = False

        if verification is not None:

            status = verification.status

            evidence_ids = verification.evidence_ids.copy()

            # Supported claims without visible citation markers
            if status == "supported":

                if (
                    claim.citation_status
                    == "no_marker_detected"
                    and evidence_ids
                ):

                    action = "add_citation"

                    reason = (
                        "Supporting evidence is available, "
                        "but no citation marker was detected."
                    )

                else:

                    action = "keep"

                    reason = (
                        "The claim is supported by "
                        "retrieved evidence."
                    )

            # Claims that conflict with retrieved evidence
            elif status == "contradicted":

                reason = verification.explanation

                if (
                    verification.corrected_claim
                    and evidence_ids
                ):

                    action = "replace"

                    replacement = (
                        verification.corrected_claim
                    )

                    # A proposed correction is not automatically verified
                    requires_verification = True

            # Claims containing only partially supported information
            elif status == "partially_supported":

                action = "review"

                reason = (
                    "Only part of the claim is supported. "
                    + verification.explanation
                )

                if (
                    verification.corrected_claim
                    and evidence_ids
                ):

                    replacement = (
                        verification.corrected_claim
                    )

                    requires_verification = True

            # Missing evidence is not proof that a claim is false
            elif status == "insufficient_evidence":

                action = "review"

                reason = (

                    "Insufficient evidence was retrieved. "
                    "Additional research or manual review "
                    "is required."

                )

            # Conflicting research findings require human judgment
            elif status == "conflicting_evidence":

                action = "review"

                reason = (

                    "Retrieved evidence contains conflicting "
                    "findings. "

                    + verification.explanation

                )

        # Preserve the original claim and its page location
        suggestion = AuditCorrectionSuggestion(

            claim_id=claim.claim_id,

            page_number=claim.page_number,

            original_text=claim.original_quote,

            verification_status=status,

            suggested_action=action,

            reason=reason,

            suggested_replacement=replacement,

            evidence_ids=evidence_ids,

            requires_human_approval=True,

            replacement_requires_verification=(
                requires_verification
            )

        )

        suggestions.append(suggestion)

    return suggestions