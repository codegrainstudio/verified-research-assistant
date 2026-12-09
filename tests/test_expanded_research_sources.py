from backend.services.research_service import (
    RESEARCH_SOURCES,
    search_research_papers
)

from backend.services.paper_service import (
    normalize_doi
)

from dotenv import load_dotenv

load_dotenv()


# Validate source registration
assert len(RESEARCH_SOURCES) == 8

print("Eight academic sources registered: PASS")


# Execute unified research search
result = search_research_papers(
    query="artificial intelligence in healthcare",
    limit=10,
    year_from=2023,
    parallel=True
)


print("\nACADEMIC SEARCH RESULTS")
print("=" * 60)

print("Status:", result["status"])

print("Total retrieved:", result["total_retrieved"])

print("Total unique:", result["total_unique"])

print("Total returned:", result["total_returned"])

print("Execution time:", result["execution_time"])

print("\nSOURCE PERFORMANCE")
print("-" * 60)

for source, details in result["sources"].items():

    print(
        source,
        "|",
        details["status"],
        "| Papers:",
        details["papers_found"],
        "| Time:",
        details["execution_time"]
    )


print("\nRETRIEVED PAPERS")
print("=" * 60)

for index, paper in enumerate(
    result["papers"],
    start=1
):

    print(f"\n{index}. {paper.title}")

    print("Year:", paper.year)

    print("DOI:", paper.doi)

    print("Source:", paper.source)

    print("All sources:", paper.retrieval_sources)


# Verify retrieval and duplicate removal
assert result["total_returned"] > 0

assert result["total_returned"] <= 10

dois = [
    normalize_doi(paper.doi)
    for paper in result["papers"]
    if paper.doi
]

assert len(dois) == len(set(dois))

print("\nUnified research integration: PASS")

print("Duplicate DOI protection: PASS")

print("Paper limit protection: PASS")


# Report individual source failures honestly
if result["errors"]:

    print("\nSOURCE WARNINGS")

    for error in result["errors"]:

        print(error)


successful = sum(
    source["status"] == "success"
    for source in result["sources"].values()
)

print(f"\nOperational sources: {successful}/8")

if successful == 8:

    print("All academic sources operational: PASS")

else:

    print("Some individual sources require further testing.")