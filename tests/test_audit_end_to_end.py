from time import perf_counter

from backend.models.audit_schemas import (
    AuditCorrectionDecision
)

from backend.services.audit_pipeline_service import (
    prepare_document_audit
)

from backend.services.audit_review_service import (
    approve_document_corrections
)

from backend.services.audit_revision_service import (
    apply_document_corrections
)


def main():

    start_time = perf_counter()

    file_path = "sample.pdf"

    # Request authorization for external document processing
    permission = input(

        "Allow document processing and external research? (yes/no): "

    ).strip().lower()

    if permission != "yes":

        print("Document audit cancelled.")

        return

    print("\nStarting real document audit...")

    # STEP 1: Limit the test to reduce API costs
    prepared = prepare_document_audit(

        file_path=file_path,

        source_title=(

            "Land use classification using multi-year "
            "Sentinel-2 images with deep learning ensemble network"

        ),

        max_chunks=1,

        max_claims=2,

        evidence_limit=3,

        allow_external_search=True

    )

    assert prepared["status"] == "awaiting_human_review"

    audit = prepared["audit"]

    bundles = prepared["evidence_bundles"]

    suggestions = prepared["suggestions"]

    # STEP 2: Display audit statistics
    print("\nAUDIT RESULTS")
    print("=" * 60)

    print("Audit coverage status:", audit.status)

    print("Total document pages:", audit.total_pages)

    print("Pages processed:", audit.audited_pages)

    print("Extracted claims:", audit.total_claims)

    print(

        "Selected for verification:",

        prepared["claims_selected_for_verification"]

    )

    print("Supported:", audit.supported_claims)

    print("Contradicted:", audit.contradicted_claims)

    print("Partially supported:", audit.partially_supported_claims)

    print("Conflicting evidence:", audit.conflicting_evidence_claims)

    print(

        "Insufficient evidence:",

        audit.insufficient_evidence_claims

    )

    print("Unverified:", audit.unverified_claims)

    print(

        "Missing citation markers:",

        audit.missing_citation_markers

    )

    print("Errors:", audit.errors)

    # Create evidence lookup for human review
    bundle_map = {

        bundle.claim_id: bundle

        for bundle in bundles

    }

    decisions = []

    # STEP 3: Collect explicit human decisions
    for suggestion in suggestions:

        print("\n" + "=" * 60)

        print("Page:", suggestion.page_number)

        print("Claim:", suggestion.original_text)

        print(

            "Verification status:",

            suggestion.verification_status

        )

        print(

            "Recommended action:",

            suggestion.suggested_action

        )

        print("Reason:", suggestion.reason)

        bundle = bundle_map.get(
            suggestion.claim_id
        )

        if bundle:

            print("\nExternal evidence:")

            for evidence in bundle.evidence:

                print("\nSource:", evidence.source_title)

                print("URL:", evidence.source_url)

                print("Evidence:", evidence.passage)

        # Restrict this integration test to safe edit options
        allowed_actions = ["keep"]

        if suggestion.suggested_action == "add_citation":

            allowed_actions.append(
                "add_citation"
            )

        while True:

            action = input(

                f"\nSelect action ({'/'.join(allowed_actions)}): "

            ).strip().lower()

            if action in allowed_actions:

                break

            print("Invalid action.")

        reason = input(
            "Human reason: "
        ).strip()

        while not reason:

            reason = input(
                "Reason is required: "
            ).strip()

        decisions.append(

            AuditCorrectionDecision(

                claim_id=suggestion.claim_id,

                action=action,

                reason=reason,

                approved_evidence_ids=(

                    suggestion.evidence_ids

                    if action == "add_citation"

                    else []

                )

            )

        )

    # STEP 4: Validate human-approved corrections
    review = approve_document_corrections(

        audit,

        bundles,

        decisions

    )

    assert review.approved

    # STEP 5: Create corrected document draft
    corrected_document = apply_document_corrections(

        file_path,

        audit,

        review,

        bundles

    )

    # STEP 6: Calculate cumulative API usage
    total_tokens = (

        audit.total_tokens

        + review.total_tokens

    )

    total_cost = (

        audit.estimated_cost

        + review.estimated_cost

    )

    print("\nFINAL DOCUMENT AUDIT")
    print("=" * 60)

    print("Human approved:", review.approved)

    print("Total correction decisions:", len(review.decisions))

    print("Applied changes:", corrected_document.total_changes)

    print("Added references:", len(corrected_document.references))

    print("Total LLM tokens:", total_tokens)

    print(

        "Estimated cost:",

        f"${total_cost:.8f}"

    )

    print(

        "Execution time:",

        f"{perf_counter() - start_time:.2f} seconds"

    )

    # Display only a short corrected text preview
    print("\nCORRECTED DOCUMENT PREVIEW")
    print("-" * 60)

    print(
        corrected_document.corrected_text[:1000]
    )

    # STEP 7: Validate pipeline integrity
    assert audit.total_claims == (

        audit.supported_claims

        + audit.partially_supported_claims

        + audit.contradicted_claims

        + audit.insufficient_evidence_claims

        + audit.conflicting_evidence_claims

        + audit.unverified_claims

    )

    assert corrected_document.document_id == audit.document_id

    assert corrected_document.total_pages == audit.total_pages

    assert len(review.decisions) == audit.total_claims

    verified_count = (
        audit.total_claims - audit.unverified_claims
    )

    assert verified_count > 0, "No claims were verified."

    assert any(
        bundle.evidence for bundle in bundles
    ), "No usable external evidence was retrieved."

        # Allow known external academic database timeouts only.
    allowed_sources = {
        "arXiv",
        "OpenAlex",
        "Crossref",
        "PubMed",
        "Europe PMC",
        "CORE",
        "Semantic Scholar",
        "DataCite"
    }

    unexpected_errors = []

    for error in audit.errors:

        source, separator, error_type = error.partition(":")

        if (
            separator
            and source.strip() in allowed_sources
            and error_type.strip() in {
                "ReadTimeout",
                "ConnectTimeout"
            }
        ):
            print("External API warning:", error)

        else:
            unexpected_errors.append(error)

    # Unexpected application errors must still fail.
    assert not unexpected_errors, unexpected_errors

    # Require at least one meaningful evidence assessment.
    assert (
        audit.supported_claims
        + audit.partially_supported_claims
        + audit.contradicted_claims
        + audit.conflicting_evidence_claims
    ) > 0, "No substantive evidence assessment was completed."

    if audit.errors:
        print("Partial external API failure handling: PASS")
    else:
        print("External API availability: PASS")

    print("\nPDF claim extraction: PASS")
    print("External academic evidence retrieval: PASS")
    print("Claim verification: PASS")
    print("Correction recommendations: PASS")
    print("Human approval integration: PASS")
    print("Corrected document generation: PASS")
    print("Cumulative cost tracking: PASS")

    print("\nReal end-to-end document audit test passed!")


if __name__ == "__main__":

    main()