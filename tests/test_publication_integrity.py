from backend.services.publication_integrity_service import (
    check_publication_integrity,
    classify_integrity
)

from backend.models.integrity_schemas import (
    PublicationNotice
)


# STEP 1: Test a normal research publication
normal = check_publication_integrity(
    "10.1038/nature14539"
)

print("\nNORMAL PUBLICATION")
print("=" * 50)

print("DOI:", normal.doi)
print("Status:", normal.status)
print("Sources:", normal.checked_sources)
print("Errors:", normal.errors)

assert normal.status == "no_issues_found"

print("Normal publication detection: PASS")


# STEP 2: Test a known retracted publication
retracted = check_publication_integrity(
    "10.1016/S0140-6736(97)11096-0"
)

print("\nRETRACTED PUBLICATION")
print("=" * 50)

print("DOI:", retracted.doi)
print("Status:", retracted.status)
print("Sources:", retracted.checked_sources)
print("Errors:", retracted.errors)

for notice in retracted.notices:

    print(
        notice.source,
        notice.notice_type,
        notice.notice_url
    )

assert retracted.status == "retracted"

assert retracted.safe_to_use_as_evidence is False

print("Real retraction detection: PASS")


# STEP 3: Test correction classification
correction = PublicationNotice(
    source="Test",
    notice_type="correction"
)

assert classify_integrity(
    [correction],
    ["Crossref"]
) == "corrected"

print("Correction detection: PASS")


# STEP 4: Test withdrawn paper classification
withdrawal = PublicationNotice(
    source="Test",
    notice_type="withdrawal"
)

assert classify_integrity(
    [withdrawal],
    ["Crossref"]
) == "withdrawn"

print("Withdrawal detection: PASS")


# STEP 5: Expression of concern
concern = PublicationNotice(
    source="Test",
    notice_type="expression-of-concern"
)

assert classify_integrity(
    [concern],
    ["Crossref"]
) == "expression_of_concern"

print("Expression of concern detection: PASS")


# STEP 6: Database failure protection
assert classify_integrity(
    [],
    ["Crossref"]
) == "unknown"

print("Incomplete integrity check protection: PASS")


# STEP 7: Missing DOI protection
missing = check_publication_integrity(None)

assert missing.status == "unknown"

assert missing.safe_to_use_as_evidence is False

print("Missing DOI protection: PASS")


# STEP 8: Reinstatement protection
reinstatement = PublicationNotice(
    source="Test",
    notice_type="reinstatement"
)

assert classify_integrity(
    [reinstatement],
    ["Crossref"]
) == "review_required"

print("Reinstatement handling: PASS")


print("\nPublication integrity tests passed!")