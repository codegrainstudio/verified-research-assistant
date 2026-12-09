from backend.services.citation_metadata_service import (
    fetch_crossref_metadata
)


# Real published research paper DOI
doi = "10.1038/nature14539"


# STEP 1: Retrieve actual registered metadata
result = fetch_crossref_metadata(doi)

print("Source:", result.source)

print("Lookup status:", result.status)

print("Errors:", result.errors)

assert result.status == "found", result.errors

assert result.metadata is not None

metadata = result.metadata


# STEP 2: Display registered paper information
print("\nREGISTERED PUBLICATION METADATA")
print("=" * 60)

print("Title:", metadata.title)

print("DOI:", metadata.doi)

print("Year:", metadata.year)

print("Journal:", metadata.journal)

print("Publisher:", metadata.publisher)

print("Volume:", metadata.volume)

print("Issue:", metadata.issue)

print("Pages:", metadata.pages)

print("Article number:", metadata.article_number)

print("Publication type:", metadata.publication_type)

print("Publication date:", metadata.publication_date)

print("URL:", metadata.url)


# STEP 3: Display structured author names
print("\nREGISTERED AUTHORS")
print("-" * 60)

for index, author in enumerate(
    metadata.authors,
    start=1
):

    print(f"\nAuthor {index}")

    print("Given name:", author.given_name)

    print("Family name:", author.family_name)

    print("Organization:", author.literal_name)

    print("ORCID:", author.orcid)


# STEP 4: Validate known publication information
assert metadata.doi == doi

assert metadata.title.casefold() == "deep learning"

assert metadata.year == 2015

assert metadata.journal == "Nature"

assert len(metadata.authors) == 3

assert metadata.authors[0].family_name == "LeCun"

assert metadata.authors[1].family_name == "Bengio"

assert metadata.authors[2].family_name == "Hinton"

assert metadata.volume == "521"

assert metadata.pages is not None


print("\nExact DOI lookup: PASS")

print("Registered title retrieval: PASS")

print("Publication year retrieval: PASS")

print("Structured author names: PASS")

print("Journal metadata retrieval: PASS")

print("Volume and page retrieval: PASS")


# STEP 5: Test missing DOI protection
missing = fetch_crossref_metadata(None)

assert missing.status == "missing_doi"

print("Missing DOI protection: PASS")


# STEP 6: Test invalid DOI protection
invalid = fetch_crossref_metadata("invalid-doi")

assert invalid.status == "invalid_doi"

print("Invalid DOI protection: PASS")


print("\nCitation metadata tests passed!")