from backend.models.schemas import VerifiedClaim

from backend.models.audit_schemas import (
    DocumentAuditClaim,
    DocumentAuditResult
)

from backend.services.audit_correction_service import (
    generate_correction_suggestions
)


def create_claim(
    claim_id,
    text,
    status=None,
    citation_marker=None,
    correction=None,
    evidence_ids=None
):
    """Create synthetic claims for correction testing."""

    verification = None

    if status is not None:

        verification = VerifiedClaim(

            claim_id=claim_id,

            claim=text,

            status=status,

            evidence_ids=evidence_ids or [],

            explanation="Synthetic verification result.",

            corrected_claim=correction

        )

    return DocumentAuditClaim(

        claim_id=claim_id,

        document_id="DOC-001",

        chunk_id=f"CHUNK-{claim_id}",

        page_number=1,

        original_quote=text,

        citation_marker=citation_marker,

        citation_status=(

            "marker_detected"

            if citation_marker

            else "no_marker_detected"

        ),

        verification=verification

    )


# STEP 1: Create different verification scenarios
claims = [

    create_claim(

        "A001",

        "Deep learning improves image classification.",

        status="supported",

        evidence_ids=["E001"]

    ),

    create_claim(

        "A002",

        "The model achieved 100% accuracy.",

        status="contradicted",

        correction="The model achieved 98.21% accuracy.",

        evidence_ids=["E002"]

    ),

    create_claim(

        "A003",

        "The model was evaluated on 50 datasets.",

        status="insufficient_evidence"

    ),

    create_claim(

        "A004",

        "The method improves segmentation accuracy [1].",

        status="supported",

        citation_marker="[1]",

        evidence_ids=["E003"]

    ),

    create_claim(

        "A005",

        "The proposed method works in every environment."

    ),

    create_claim(

        "A006",

        "All experiments demonstrate superior performance.",

        status="conflicting_evidence",

        evidence_ids=["E004", "E005"]

    )

]


audit = DocumentAuditResult(

    document_id="DOC-001",

    filename="test.pdf",

    total_pages=1,

    total_claims=len(claims),

    claims=claims,

    status="partial"

)


# STEP 2: Generate correction recommendations
suggestions = generate_correction_suggestions(
    audit
)


for item in suggestions:

    print("\nClaim ID:", item.claim_id)

    print("Original text:", item.original_text)

    print("Verification:", item.verification_status)

    print("Suggested action:", item.suggested_action)

    print("Reason:", item.reason)

    print("Replacement:", item.suggested_replacement)

    print("Human approval:", item.requires_human_approval)


# STEP 3: Validate recommendation logic
assert len(suggestions) == 6

assert suggestions[0].suggested_action == "add_citation"

assert suggestions[1].suggested_action == "replace"

assert suggestions[1].replacement_requires_verification

assert suggestions[2].suggested_action == "review"

assert suggestions[3].suggested_action == "keep"

assert suggestions[4].suggested_action == "review"

assert suggestions[5].suggested_action == "review"

assert all(

    item.requires_human_approval

    for item in suggestions

)

# Ensure the original document claims remain unchanged
assert audit.claims[1].original_quote == (
    "The model achieved 100% accuracy."
)


print("\nMissing citation recommendation: PASS")

print("Contradicted claim correction: PASS")

print("Replacement verification requirement: PASS")

print("Insufficient evidence protection: PASS")

print("Existing citation preservation: PASS")

print("Unverified claim handling: PASS")

print("Conflicting evidence handling: PASS")

print("Human approval requirement: PASS")

print("Original document preservation: PASS")

print("\nAudit correction suggestion tests passed!")