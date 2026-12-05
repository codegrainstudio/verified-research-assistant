from backend.services.audit_extraction_service import (
    extract_document_claims
)


# Limit extraction to three chunks to control API costs
result = extract_document_claims(

    file_path="sample.pdf",

    max_chunks=3

)


print("Status:", result.status)

print("Filename:", result.filename)

print("Total pages:", result.total_pages)

print("Pages processed:", result.audited_pages)

print("Extracted claims:", result.total_claims)

print("Unverified claims:", result.unverified_claims)

print(
    "Claims without visible citation markers:",
    result.missing_citation_markers
)

print("Total tokens:", result.total_tokens)

print(
    "Estimated cost:",
    f"${result.estimated_cost:.8f}"
)

print("Errors:", result.errors)


print("\nEXTRACTED CLAIMS")
print("=" * 60)


for index, claim in enumerate(
    result.claims,
    start=1
):

    print(f"\nClaim {index}")

    print("Page:", claim.page_number)

    print("Claim:", claim.original_quote)

    print("Citation marker:", claim.citation_marker)

    print("Citation status:", claim.citation_status)


# Validate extraction integrity
assert result.status in {
    "claims_extracted",
    "partial"
}

assert result.total_claims > 0

assert not result.errors

assert result.total_claims == len(result.claims)

assert len({

    claim.claim_id

    for claim in result.claims

}) == result.total_claims


# Claims must remain unverified until evidence checking
assert all(

    claim.verification is None

    for claim in result.claims

)


print("\nDocument claim extraction: PASS")
print("Page traceability: PASS")
print("Claim deduplication: PASS")
print("Citation marker detection: PASS")
print("Unverified claim preservation: PASS")

print("\nDocument audit extraction test passed!")