from unittest.mock import patch

from backend.models.schemas import (
    Evidence,
    EvidenceQuote,
    VerificationDecision,
    VerificationOutput
)

from backend.models.audit_schemas import (
    DocumentAuditClaim,
    DocumentAuditResult,
    AuditEvidenceBundle
)

from backend.services.audit_verification_service import (
    verify_document_claims
)


# STEP 1: Create synthetic extracted document claims
claims = [

    DocumentAuditClaim(

        claim_id="AUDIT-001",

        document_id="DOC-001",

        chunk_id="CHUNK-001",

        page_number=1,

        original_quote=(
            "Deep learning improves satellite image classification."
        ),

        citation_status="no_marker_detected"

    ),

    DocumentAuditClaim(

        claim_id="AUDIT-002",

        document_id="DOC-001",

        chunk_id="CHUNK-002",

        page_number=2,

        original_quote=(
            "The model achieved 100% accuracy."
        ),

        citation_status="no_marker_detected"

    ),

    DocumentAuditClaim(

        claim_id="AUDIT-003",

        document_id="DOC-001",

        chunk_id="CHUNK-003",

        page_number=3,

        original_quote=(
            "The model was evaluated on 50 datasets."
        ),

        citation_status="no_marker_detected"

    )

]


audit = DocumentAuditResult(

    document_id="DOC-001",

    filename="test.pdf",

    total_pages=3,

    audited_pages=[1, 2, 3],

    total_claims=3,

    unverified_claims=3,

    missing_citation_markers=3,

    claims=claims,

    status="claims_extracted"

)


# STEP 2: Create external evidence for two claims
bundles = [

    AuditEvidenceBundle(

        claim_id="AUDIT-001",

        search_query=claims[0].original_quote,

        status="success",

        evidence=[

            Evidence(

                evidence_id="EVIDENCE-001",

                source_id="SOURCE-001",

                source_title="Satellite Classification Research",

                passage=(
                    "Deep learning improves satellite image classification."
                )

            )

        ]

    ),

    AuditEvidenceBundle(

        claim_id="AUDIT-002",

        search_query=claims[1].original_quote,

        status="success",

        evidence=[

            Evidence(

                evidence_id="EVIDENCE-002",

                source_id="SOURCE-002",

                source_title="Model Performance Evaluation",

                passage=(
                    "The model achieved 98.21% accuracy."
                )

            )

        ]

    ),

    # Third claim has no external evidence
    AuditEvidenceBundle(

        claim_id="AUDIT-003",

        search_query=claims[2].original_quote,

        status="no_evidence"

    )

]


# STEP 3: Simulate structured verification decisions
supported_output = VerificationOutput(

    decisions=[

        VerificationDecision(

            claim_id="C001",

            status="supported",

            supporting_quotes=[

                EvidenceQuote(

                    evidence_id="E001",

                    quote=(
                        "Deep learning improves satellite image classification."
                    )

                )

            ],

            explanation="Directly supported by evidence.",

            corrected_claim=None

        )

    ]

)


contradicted_output = VerificationOutput(

    decisions=[

        VerificationDecision(

            claim_id="C001",

            status="contradicted",

            supporting_quotes=[

                EvidenceQuote(

                    evidence_id="E001",

                    quote="The model achieved 98.21% accuracy."

                )

            ],

            explanation="The reported accuracy is 98.21%, not 100%.",

            corrected_claim=(
                "The model achieved 98.21% accuracy."
            )

        )

    ]

)


def mock_response(parsed):
    """Build simulated OpenAI response."""

    return {

        "parsed": parsed,

        "model": "gpt-6-luna",

        "input_tokens": 200,

        "output_tokens": 100,

        "total_tokens": 300

    }


# STEP 4: Execute actual verifier logic without paid requests
with patch(

    "backend.agents.verifier_agent."
    "generate_structured_response",

    side_effect=[

        mock_response(supported_output),

        mock_response(contradicted_output)

    ]

) as mock_llm:

    result = verify_document_claims(

        audit,

        bundles

    )

    # The third claim must not trigger an API request
    assert mock_llm.call_count == 2


print("Status:", result.status)

print("Total claims:", result.total_claims)

print("Supported:", result.supported_claims)

print("Contradicted:", result.contradicted_claims)

print(
    "Insufficient evidence:",
    result.insufficient_evidence_claims
)

print("Unverified:", result.unverified_claims)

print("Total tokens:", result.total_tokens)

print("Errors:", result.errors)


for claim in result.claims:

    print("\nClaim:", claim.original_quote)

    print("Page:", claim.page_number)

    print("Status:", claim.verification.status)

    print("Explanation:", claim.verification.explanation)

    print(
        "Suggested correction:",
        claim.verification.corrected_claim
    )


# STEP 5: Verify audit statistics and traceability
assert result.status == "verification_completed"

assert result.total_claims == 3

assert result.supported_claims == 1

assert result.contradicted_claims == 1

assert result.insufficient_evidence_claims == 1

assert result.unverified_claims == 0

assert result.total_tokens == 600

assert result.claims[0].verification.claim_id == "AUDIT-001"

assert result.claims[1].verification.corrected_claim is not None

# Confirm the original extraction was not modified
assert all(
    claim.verification is None
    for claim in audit.claims
)

assert not result.errors


print("\nSupported claim verification: PASS")
print("Contradiction detection: PASS")
print("Insufficient evidence handling: PASS")
print("Suggested correction generation: PASS")
print("Original document claim preservation: PASS")
print("Claim identifier preservation: PASS")
print("Token and cost tracking: PASS")

print("\nDocument audit verification tests passed!")