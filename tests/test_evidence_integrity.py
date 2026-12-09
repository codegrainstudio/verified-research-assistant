from datetime import datetime, timezone
from unittest.mock import patch

from backend.models.schemas import Evidence

from backend.models.integrity_schemas import (
    PublicationIntegrityResult
)

from backend.services.evidence_integrity_service import (
    screen_evidence,
    clear_integrity_cache
)


clear_integrity_cache()


# Use synthetic results to test the screening logic
# without unnecessary network or LLM requests
def mock_integrity(doi):

    status = (

        "retracted"

        if doi == "10.0000/retracted"

        else "no_issues_found"

    )

    return PublicationIntegrityResult(

        doi=doi,

        status=status,

        checked_sources=[
            "Crossref",
            "OpenAlex"
        ],

        checked_at=datetime.now(
            timezone.utc
        ).isoformat(),

        safe_to_use_as_evidence=(
            status == "no_issues_found"
        )

    )


def make_evidence(identifier, doi=None):

    return Evidence(

        evidence_id=identifier,

        source_id=identifier,

        source_title="Test research paper",

        passage="This is an original evidence passage.",

        source_doi=doi,

        source_kind="academic_abstract"

    )


# Prepare different publication scenarios
valid = make_evidence(
    "PAPER-001",
    "10.0000/valid"
)

retracted = make_evidence(
    "PAPER-002",
    "10.0000/retracted"
)

missing = make_evidence(
    "PAPER-003"
)

local_document = Evidence(

    evidence_id="PDF-001",

    source_id="DOC-001",

    source_title="Uploaded research document",

    passage="Original document passage.",

    page_number=4,

    source_kind="uploaded_pdf"

)


with patch(

    "backend.services.evidence_integrity_service."
    "check_publication_integrity",

    side_effect=mock_integrity

) as mocked_check:

    result = screen_evidence([

        valid,

        retracted,

        missing,

        local_document

    ])

    accepted = {

        item.evidence_id: item

        for item in result["accepted"]

    }

    excluded = {

        item.evidence_id: item

        for item in result["excluded"]

    }

    assert "PAPER-001" in accepted

    print("Eligible publication screening: PASS")

    assert "PAPER-002" in excluded

    assert (
        excluded["PAPER-002"].integrity_status
        == "retracted"
    )

    print("Retracted evidence exclusion: PASS")

    assert "PAPER-003" in excluded

    print("Missing DOI protection: PASS")

    assert accepted["PDF-001"].page_number == 4

    print("Original PDF page preservation: PASS")

    assert (

        accepted["PAPER-001"].passage

        == valid.passage

    )

    print("Original evidence passage preservation: PASS")

    assert (

        accepted["PAPER-001"].source_doi

        == valid.source_doi

    )

    print("DOI traceability: PASS")

    # Verify that cached publication checks are reused
    screen_evidence([valid, retracted])

    assert mocked_check.call_count == 2

    print("Integrity caching: PASS")

    print("\nAccepted:", result["total_accepted"])

    print("Excluded:", result["total_excluded"])

    print("Unique DOI checks:", result["total_checked"])


print("\nEvidence integrity tests passed!")