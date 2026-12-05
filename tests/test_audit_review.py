from unittest.mock import patch

from backend.models.schemas import (
    VerifiedClaim,
    Evidence,
    EvidenceQuote,
    VerificationDecision,
    VerificationOutput
)

from backend.models.audit_schemas import (
    DocumentAuditClaim,
    DocumentAuditResult,
    AuditEvidenceBundle,
    AuditCorrectionDecision
)

from backend.services.audit_review_service import (
    approve_document_corrections
)


def create_claim(
    claim_id,
    text,
    status,
    evidence_ids
):
    """Create a synthetic document audit claim."""

    return DocumentAuditClaim(

        claim_id=claim_id,

        document_id="DOC-001",

        chunk_id=f"CHUNK-{claim_id}",

        page_number=1,

        original_quote=text,

        citation_status="no_marker_detected",

        verification=VerifiedClaim(

            claim_id=claim_id,

            claim=text,

            status=status,

            evidence_ids=evidence_ids,

            explanation="Synthetic verification."

        )

    )


# STEP 1: Create synthetic audited claims
claims = [

    create_claim(

        "A001",

        "Deep learning improves image classification.",

        "supported",

        ["E001"]

    ),

    create_claim(

        "A002",

        "The model achieved 100% accuracy.",

        "contradicted",

        ["E002"]

    ),

    create_claim(

        "A003",

        "The model was evaluated on 50 datasets.",

        "insufficient_evidence",

        []

    )

]


audit = DocumentAuditResult(

    document_id="DOC-001",

    filename="test.pdf",

    total_pages=1,

    total_claims=3,

    claims=claims,

    status="verification_completed"

)


# STEP 2: Create supporting evidence
bundles = [

    AuditEvidenceBundle(

        claim_id="A001",

        search_query=claims[0].original_quote,

        status="success",

        evidence=[

            Evidence(

                evidence_id="E001",

                source_id="SOURCE-001",

                source_title="Image Classification Study",

                passage=(
                    "Deep learning improves image classification."
                )

            )

        ]

    ),

    AuditEvidenceBundle(

        claim_id="A002",

        search_query=claims[1].original_quote,

        status="success",

        evidence=[

            Evidence(

                evidence_id="E002",

                source_id="SOURCE-002",

                source_title="Model Accuracy Evaluation",

                passage=(
                    "The model achieved 98.21% accuracy."
                )

            )

        ]

    )

]


# STEP 3: Define human correction decisions
decisions = [

    AuditCorrectionDecision(

        claim_id="A001",

        action="add_citation",

        reason="Supporting academic evidence is available.",

        approved_evidence_ids=["E001"]

    ),

    AuditCorrectionDecision(

        claim_id="A002",

        action="replace",

        reason="Correct the reported accuracy.",

        replacement_text=(
            "The model achieved 98.21% accuracy."
        ),

        approved_evidence_ids=["E002"]

    ),

    AuditCorrectionDecision(

        claim_id="A003",

        action="remove",

        reason="Remove the unresolved claim after human review."

    )

]


# STEP 4: Simulate independent replacement verification
mock_output = VerificationOutput(

    decisions=[

        VerificationDecision(

            claim_id="C001",

            status="supported",

            supporting_quotes=[

                EvidenceQuote(

                    evidence_id="E001",

                    quote="The model achieved 98.21% accuracy."

                )

            ],

            explanation="Supported by the selected evidence.",

            corrected_claim=None

        )

    ]

)


# Simulate an LLM response without API charges
mock_response = {

    "parsed": mock_output,

    "model": "gpt-6-luna",

    "input_tokens": 200,

    "output_tokens": 100,

    "total_tokens": 300

}


with patch(

    "backend.agents.verifier_agent."
    "generate_structured_response",

    return_value=mock_response

) as mock_llm:

    result = approve_document_corrections(

        audit,

        bundles,

        decisions

    )

    assert mock_llm.call_count == 1


print("Human approved:", result.approved)

print("Approved decisions:", len(result.decisions))

print(
    "Verified replacements:",
    len(result.verified_replacements)
)

print("Total tokens:", result.total_tokens)


# STEP 5: Validate approved corrections
assert result.approved

assert len(result.decisions) == 3

assert len(result.verified_replacements) == 1

assert result.verified_replacements[0].status == "supported"

assert result.verified_replacements[0].claim_id == "A002"

assert result.total_tokens == 300

assert audit.claims[1].original_quote == (
    "The model achieved 100% accuracy."
)


print("\nHuman approval: PASS")
print("Citation approval: PASS")
print("Independent replacement verification: PASS")
print("Human-authorized removal: PASS")
print("Original document preservation: PASS")


# STEP 6: Confirm invalid review decisions are rejected
def expect_rejection(test_decisions):

    try:

        approve_document_corrections(

            audit,

            bundles,

            test_decisions

        )

    except ValueError:

        return

    raise AssertionError(
        "Invalid review was approved."
    )


# Reject incomplete human review
expect_rejection(
    decisions[:2]
)

print("Incomplete review protection: PASS")


# Reject fabricated evidence identifiers
expect_rejection([

    decisions[0].model_copy(

        update={
            "approved_evidence_ids": ["FAKE-EVIDENCE"]
        }

    ),

    *decisions[1:]

])

print("Invalid citation protection: PASS")


# Reject unsupported replacement statements
unsupported_output = VerificationOutput(

    decisions=[

        VerificationDecision(

            claim_id="C001",

            status="insufficient_evidence",

            supporting_quotes=[],

            explanation="Replacement is unsupported.",

            corrected_claim=None

        )

    ]

)


with patch(

    "backend.agents.verifier_agent."
    "generate_structured_response",

    return_value={

        **mock_response,

        "parsed": unsupported_output

    }

):

    expect_rejection(decisions)


print("Unsupported replacement protection: PASS")

print("\nDocument correction approval tests passed!")

from unittest.mock import patch

from backend.models.schemas import (
    VerifiedClaim,
    Evidence,
    EvidenceQuote,
    VerificationDecision,
    VerificationOutput
)

from backend.models.audit_schemas import (
    DocumentAuditClaim,
    DocumentAuditResult,
    AuditEvidenceBundle,
    AuditCorrectionDecision
)

from backend.services.audit_review_service import (
    approve_document_corrections
)


def create_claim(
    claim_id,
    text,
    status,
    evidence_ids
):
    """Create a synthetic document audit claim."""

    return DocumentAuditClaim(

        claim_id=claim_id,

        document_id="DOC-001",

        chunk_id=f"CHUNK-{claim_id}",

        page_number=1,

        original_quote=text,

        citation_status="no_marker_detected",

        verification=VerifiedClaim(

            claim_id=claim_id,

            claim=text,

            status=status,

            evidence_ids=evidence_ids,

            explanation="Synthetic verification."

        )

    )


# STEP 1: Create synthetic audited claims
claims = [

    create_claim(

        "A001",

        "Deep learning improves image classification.",

        "supported",

        ["E001"]

    ),

    create_claim(

        "A002",

        "The model achieved 100% accuracy.",

        "contradicted",

        ["E002"]

    ),

    create_claim(

        "A003",

        "The model was evaluated on 50 datasets.",

        "insufficient_evidence",

        []

    )

]


audit = DocumentAuditResult(

    document_id="DOC-001",

    filename="test.pdf",

    total_pages=1,

    total_claims=3,

    claims=claims,

    status="verification_completed"

)


# STEP 2: Create supporting evidence
bundles = [

    AuditEvidenceBundle(

        claim_id="A001",

        search_query=claims[0].original_quote,

        status="success",

        evidence=[

            Evidence(

                evidence_id="E001",

                source_id="SOURCE-001",

                source_title="Image Classification Study",

                passage=(
                    "Deep learning improves image classification."
                )

            )

        ]

    ),

    AuditEvidenceBundle(

        claim_id="A002",

        search_query=claims[1].original_quote,

        status="success",

        evidence=[

            Evidence(

                evidence_id="E002",

                source_id="SOURCE-002",

                source_title="Model Accuracy Evaluation",

                passage=(
                    "The model achieved 98.21% accuracy."
                )

            )

        ]

    )

]


# STEP 3: Define human correction decisions
decisions = [

    AuditCorrectionDecision(

        claim_id="A001",

        action="add_citation",

        reason="Supporting academic evidence is available.",

        approved_evidence_ids=["E001"]

    ),

    AuditCorrectionDecision(

        claim_id="A002",

        action="replace",

        reason="Correct the reported accuracy.",

        replacement_text=(
            "The model achieved 98.21% accuracy."
        ),

        approved_evidence_ids=["E002"]

    ),

    AuditCorrectionDecision(

        claim_id="A003",

        action="remove",

        reason="Remove the unresolved claim after human review."

    )

]


# STEP 4: Simulate independent replacement verification
mock_output = VerificationOutput(

    decisions=[

        VerificationDecision(

            claim_id="C001",

            status="supported",

            supporting_quotes=[

                EvidenceQuote(

                    evidence_id="E001",

                    quote="The model achieved 98.21% accuracy."

                )

            ],

            explanation="Supported by the selected evidence.",

            corrected_claim=None

        )

    ]

)


# Simulate an LLM response without API charges
mock_response = {

    "parsed": mock_output,

    "model": "gpt-6-luna",

    "input_tokens": 200,

    "output_tokens": 100,

    "total_tokens": 300

}


with patch(

    "backend.agents.verifier_agent."
    "generate_structured_response",

    return_value=mock_response

) as mock_llm:

    result = approve_document_corrections(

        audit,

        bundles,

        decisions

    )

    assert mock_llm.call_count == 1


print("Human approved:", result.approved)

print("Approved decisions:", len(result.decisions))

print(
    "Verified replacements:",
    len(result.verified_replacements)
)

print("Total tokens:", result.total_tokens)


# STEP 5: Validate approved corrections
assert result.approved

assert len(result.decisions) == 3

assert len(result.verified_replacements) == 1

assert result.verified_replacements[0].status == "supported"

assert result.verified_replacements[0].claim_id == "A002"

assert result.total_tokens == 300

assert audit.claims[1].original_quote == (
    "The model achieved 100% accuracy."
)


print("\nHuman approval: PASS")
print("Citation approval: PASS")
print("Independent replacement verification: PASS")
print("Human-authorized removal: PASS")
print("Original document preservation: PASS")


# STEP 6: Confirm invalid review decisions are rejected
def expect_rejection(test_decisions):

    try:

        approve_document_corrections(

            audit,

            bundles,

            test_decisions

        )

    except ValueError:

        return

    raise AssertionError(
        "Invalid review was approved."
    )


# Reject incomplete human review
expect_rejection(
    decisions[:2]
)

print("Incomplete review protection: PASS")


# Reject fabricated evidence identifiers
expect_rejection([

    decisions[0].model_copy(

        update={
            "approved_evidence_ids": ["FAKE-EVIDENCE"]
        }

    ),

    *decisions[1:]

])

print("Invalid citation protection: PASS")


# Reject unsupported replacement statements
unsupported_output = VerificationOutput(

    decisions=[

        VerificationDecision(

            claim_id="C001",

            status="insufficient_evidence",

            supporting_quotes=[],

            explanation="Replacement is unsupported.",

            corrected_claim=None

        )

    ]

)


with patch(

    "backend.agents.verifier_agent."
    "generate_structured_response",

    return_value={

        **mock_response,

        "parsed": unsupported_output

    }

):

    expect_rejection(decisions)


print("Unsupported replacement protection: PASS")

print("\nDocument correction approval tests passed!")