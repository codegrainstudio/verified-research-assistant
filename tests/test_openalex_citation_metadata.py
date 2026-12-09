from dotenv import load_dotenv

from backend.services.citation_metadata_service import (
    fetch_openalex_metadata
)

# Load existing environment configuration
load_dotenv()

# Use the same paper tested with Crossref
doi = "10.1038/nature14539"


# STEP 1: Retrieve academic metadata
result = fetch_openalex_metadata(doi)

print("Source:", result.source)

print("Lookup status:", result.status)

print("Errors:", result.errors)

assert result.status == "found", result.errors

assert result.metadata is not None

metadata = result.metadata


# STEP 2: Display retrieved paper information
print("\nOPENALEX PUBLICATION METADATA")
print("=" * 60)

print("Title:", metadata.title)

print("DOI:", metadata.doi)

print("Year:", metadata.year)

print("Journal:", metadata.journal)

print("Publisher:", metadata.publisher)

print("Volume:", metadata.volume)

print("Issue:", metadata.issue)

print("Pages:", metadata.pages)

print("Publication type:", metadata.publication_type)

print("Publication date:", metadata.publication_date)

print("URL:", metadata.url)


# STEP 3: Display author information
print("\nREGISTERED AUTHORS")
print("-" * 60)

for index, author in enumerate(
    metadata.authors,
    start=1
):

    print(f"\nAuthor {index}")

    print("Display name:", author.display_name)

    print("Original name:", author.raw_name)

    print("ORCID:", author.orcid)


# STEP 4: Validate known publication metadata
assert metadata.doi == doi

assert metadata.title.casefold() == "deep learning"

assert metadata.year == 2015

assert metadata.journal == "Nature"

assert len(metadata.authors) == 3

assert metadata.volume == "521"

assert metadata.issue == "7553"

assert metadata.pages == "436-444"


print("\nExact DOI lookup: PASS")

print("Publication title retrieval: PASS")

print("Publication year retrieval: PASS")

print("Author metadata retrieval: PASS")

print("Journal metadata retrieval: PASS")

print("Volume, issue and pages retrieval: PASS")


# STEP 5: Validate missing DOI protection
missing = fetch_openalex_metadata(None)

assert missing.status == "missing_doi"

print("Missing DOI protection: PASS")


# STEP 6: Validate invalid DOI protection
invalid = fetch_openalex_metadata("invalid-doi")

assert invalid.status == "invalid_doi"

print("Invalid DOI protection: PASS")


print("\nOpenAlex citation metadata tests passed!")