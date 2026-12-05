from unittest.mock import patch

from backend.models.schemas import ResearchPaper

from backend.models.audit_schemas import (
    DocumentAuditClaim
)

from backend.services.audit_evidence_service import (
    retrieve_claim_evidence
)


# Synthetic document claim
claim = DocumentAuditClaim(

    claim_id="AUDIT-001",

    document_id="DOC-001",

    chunk_id="CHUNK-001",

    page_number=1,

    original_quote=(
        "Deep learning improves satellite image classification."
    ),

    citation_marker=None,

    citation_status="no_marker_detected"

)


# Synthetic academic search results
papers = [

    # Original document must be excluded
    ResearchPaper(

        paper_id="P001",

        title="Original Satellite Classification Study",

        doi="10.0000/test-original",

        abstract="Deep learning improves image classification.",

        source="Test"

    ),

    # Independent candidate evidence
    ResearchPaper(

        paper_id="P002",

        title="Deep Learning for Remote Sensing",

        doi="10.0000/test-independent",

        abstract=(

            "Deep learning methods demonstrated improved "

            "satellite image classification performance."

        ),

        source="Test"

    ),

    # Missing abstract must not become evidence
    ResearchPaper(

        paper_id="P003",

        title="Satellite Imagery Review",

        abstract="",

        source="Test"

    )

]


# Simulate academic database search without API requests
with patch(

    "backend.services.audit_evidence_service."
    "search_research_papers",

    return_value={

        "status": "success",

        "papers": papers,

        "errors": []

    }

) as mock_search:

    result = retrieve_claim_evidence(

        claim=claim,

        limit=5,

        source_title="Original Satellite Classification Study",

        source_doi="10.0000/test-original",

        allow_external_search=True

    )

    assert mock_search.call_count == 1


print("Status:", result.status)

print("Search query:", result.search_query)

print("Retrieved papers:", len(result.papers))

print("Evidence passages:", len(result.evidence))

print(
    "Self-references removed:",
    result.self_references_removed
)

print("Errors:", result.errors)


for evidence in result.evidence:

    print("\nSource:", evidence.source_title)

    print("Evidence:", evidence.passage)


# Verify evidence retrieval integrity
assert result.status == "success"

assert len(result.papers) == 1

assert len(result.evidence) == 1

assert result.self_references_removed == 1

assert result.papers[0].paper_id == "P002"

assert result.claim_id == claim.claim_id

assert not result.errors


print("\nClaim evidence retrieval: PASS")
print("Self-reference exclusion: PASS")
print("Missing abstract handling: PASS")
print("Evidence traceability: PASS")


# Confirm external search requires explicit authorization
try:

    retrieve_claim_evidence(
        claim=claim
    )

except ValueError:

    print("External search authorization: PASS")

else:

    raise AssertionError(
        "Unauthorized external search was accepted."
    )


print("\nAudit evidence retrieval tests passed!")