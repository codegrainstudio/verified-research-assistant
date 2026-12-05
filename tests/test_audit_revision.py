from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory

import pymupdf as fitz

from backend.models.schemas import (
    Evidence,
    VerifiedClaim
)

from backend.models.audit_schemas import (
    DocumentAuditClaim,
    DocumentAuditResult,
    AuditCorrectionDecision,
    AuditReviewResult,
    AuditEvidenceBundle
)

from backend.services.audit_revision_service import (
    apply_document_corrections
)


# Create an isolated synthetic PDF for correction testing
with TemporaryDirectory() as directory:

    file_path = Path(directory) / "test.pdf"

    with fitz.open() as pdf:

        page = pdf.new_page()

        page.insert_text(
            (50, 50),
            "Deep learning improves classification."
        )

        page.insert_text(
            (50, 80),
            "The model achieved 100% accuracy."
        )

        page.insert_text(
            (50, 110),
            "The model was evaluated on 50 datasets."
        )

        page.insert_text(
            (50, 140),
            "This sentence must remain unchanged."
        )

        pdf.save(str(file_path))

    original_bytes = file_path.read_bytes()

    document_id = sha256(
        original_bytes
    ).hexdigest()

    # Create audited claims
    original_claims = [

        "Deep learning improves classification.",

        "The model achieved 100% accuracy.",

        "The model was evaluated on 50 datasets."

    ]

    claims = [

        DocumentAuditClaim(

            claim_id=f"A{index:03d}",

            document_id=document_id,

            chunk_id=f"CHUNK-{index}",

            page_number=1,

            original_quote=text,

            citation_status="no_marker_detected"

        )

        for index, text in enumerate(
            original_claims,
            start=1
        )

    ]

    # Record the original supported claim
    claims[0].verification = VerifiedClaim(

        claim_id="A001",

        claim=original_claims[0],

        status="supported",

        evidence_ids=["E001"],

        explanation="Supported by test evidence."

    )

    audit = DocumentAuditResult(

        document_id=document_id,

        filename=file_path.name,

        total_pages=1,

        total_claims=3,

        claims=claims,

        status="verification_completed"

    )

    # Prepare approved external evidence
    bundles = [

        AuditEvidenceBundle(

            claim_id="A001",

            search_query=original_claims[0],

            status="success",

            evidence=[

                Evidence(

                    evidence_id="E001",

                    source_id="S001",

                    source_title="Classification Study",

                    passage=original_claims[0]

                )

            ]

        ),

        AuditEvidenceBundle(

            claim_id="A002",

            search_query=original_claims[1],

            status="success",

            evidence=[

                Evidence(

                    evidence_id="E002",

                    source_id="S002",

                    source_title="Accuracy Evaluation",

                    passage=(
                        "The model achieved 98.21% accuracy."
                    )

                )

            ]

        )

    ]

    # Simulate completed human review
    review = AuditReviewResult(

        document_id=document_id,

        approved=True,

        decisions=[

            AuditCorrectionDecision(

                claim_id="A001",

                action="add_citation",

                reason="Add supporting reference.",

                approved_evidence_ids=["E001"]

            ),

            AuditCorrectionDecision(

                claim_id="A002",

                action="replace",

                reason="Correct inaccurate result.",

                replacement_text=(
                    "The model achieved 98.21% accuracy."
                ),

                approved_evidence_ids=["E002"]

            ),

            AuditCorrectionDecision(

                claim_id="A003",

                action="remove",

                reason="Human selected claim removal."

            )

        ],

        verified_replacements=[

            VerifiedClaim(

                claim_id="A002",

                claim=(
                    "The model achieved 98.21% accuracy."
                ),

                status="supported",

                evidence_ids=["E002"],

                explanation="Verified replacement."

            )

        ]

    )

    # Apply approved corrections to a separate text draft
    result = apply_document_corrections(

        str(file_path),

        audit,

        review,

        bundles

    )

    print("Total pages:", result.total_pages)

    print("Total changes:", result.total_changes)

    print("Added references:", len(result.references))

    print("\nCORRECTED DOCUMENT")
    print("=" * 60)

    print(result.corrected_text)

    # Validate all approved changes
    assert result.total_changes == 3

    assert len(result.references) == 2

    assert "100% accuracy" not in result.corrected_text

    assert "98.21% accuracy" in result.corrected_text

    assert "50 datasets" not in result.corrected_text

    assert "[AUDIT-REF-1]" in result.corrected_text

    assert "[AUDIT-REF-2]" in result.corrected_text

    assert (
        "This sentence must remain unchanged."
        in result.corrected_text
    )

    # Verify source PDF was never modified
    assert file_path.read_bytes() == original_bytes

    print("\nApproved citation insertion: PASS")

    print("Verified claim replacement: PASS")

    print("Human-approved claim removal: PASS")

    print("Unchanged content preservation: PASS")

    print("Reference preservation: PASS")

    print("Original PDF preservation: PASS")

    # Reject correction without human approval
    try:

        apply_document_corrections(

            str(file_path),

            audit,

            review.model_copy(
                update={"approved": False}
            ),

            bundles

        )

    except ValueError:

        print("Human approval protection: PASS")

    else:

        raise AssertionError(
            "Unapproved changes were applied."
        )


print("\nDocument revision tests passed!")