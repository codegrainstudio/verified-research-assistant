from dotenv import load_dotenv

from backend.models.citation_schemas import (
    CitationMetadataResult
)

from backend.services.citation_verification_service import (
    verify_citation_metadata,
    compare_citation_metadata
)

load_dotenv()


# STEP 1: Verify a real published research paper
doi = "10.1038/nature14539"

result = verify_citation_metadata(doi)


print("\nCITATION VERIFICATION RESULTS")
print("=" * 60)

print("DOI:", result.doi)

print("Verification status:", result.status)

print("Crossref:", result.crossref.status)

print("OpenAlex:", result.openalex.status)

print("Matched fields:", result.matched_fields)

print("Conflicting fields:", result.conflicting_fields)

print("Variation fields:", result.variation_fields)

print("Missing fields:", result.missing_fields)

print("Verified at:", result.verified_at)

print("Errors:", result.errors)


# STEP 2: Display detailed field comparisons
print("\nFIELD-BY-FIELD VERIFICATION")
print("=" * 60)

for comparison in result.comparisons:

    print("\nField:", comparison.field)

    print("Crossref:", comparison.crossref_value)

    print("OpenAlex:", comparison.openalex_value)

    print("Status:", comparison.status)

    print("Explanation:", comparison.explanation)


# Validate successful real metadata verification
assert result.crossref.status == "found"

assert result.openalex.status == "found"

assert result.status == "verified"

assert result.conflicting_fields == 0

assert result.matched_fields >= 8


print("\nReal DOI verification: PASS")

print("Cross-database comparison: PASS")

print("Author name verification: PASS")

print("Database variation handling: PASS")


# STEP 3: Simulate contradictory publication metadata
modified_openalex = result.openalex.model_copy(
    deep=True
)

modified_openalex.metadata.year = 2020

conflict = compare_citation_metadata(

    result.crossref,

    modified_openalex

)

assert conflict.status == "conflict"

assert conflict.conflicting_fields >= 1

print("Conflicting year detection: PASS")


# STEP 4: Simulate incorrect author order
modified_authors = result.openalex.model_copy(
    deep=True
)

modified_authors.metadata.authors.reverse()

author_conflict = compare_citation_metadata(

    result.crossref,

    modified_authors

)

assert author_conflict.status == "conflict"

print("Incorrect author order detection: PASS")


# STEP 5: Simulate unavailable academic database
unavailable = CitationMetadataResult(

    source="OpenAlex",

    status="error",

    errors=["Simulated database unavailable."]

)

partial = compare_citation_metadata(

    result.crossref,

    unavailable

)

assert partial.status == "partial"

print("Single database fallback: PASS")


# STEP 6: Verify missing core metadata protection
missing_title = result.openalex.model_copy(
    deep=True
)

missing_title.metadata.title = None

incomplete = compare_citation_metadata(

    result.crossref,

    missing_title

)

assert incomplete.status == "partial"

print("Incomplete metadata protection: PASS")


# STEP 7: Handle invalid DOI
invalid = verify_citation_metadata(
    "invalid-doi"
)

assert invalid.status == "unverified"

print("Invalid DOI verification protection: PASS")


print("\nCitation verification tests passed!")