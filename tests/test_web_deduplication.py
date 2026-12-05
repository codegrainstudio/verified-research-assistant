
from backend.models.schemas import Evidence

from backend.services.web_evidence_service import (
    deduplicate_web_evidence
)


# Simulated web search results
urls = [
    "https://docs.langchain.com/overview",
    "http://docs.langchain.com/overview",
    "https://docs.langchain.com/overview?utm_source=google",
    "https://docs.langchain.com/overview?__hstc=123",
    "https://docs.langchain.com/graph-api"
]

evidence_list = []

for index, url in enumerate(urls, start=1):

    evidence_list.append(
        Evidence(
            evidence_id=f"TEST-{index}",
            source_id=url,
            source_title=f"Example webpage {index}",
            passage="Example research evidence.",
            source_url=url,
            page_number=None
        )
    )


# Remove duplicate webpages
unique = deduplicate_web_evidence(evidence_list)

print("Original results:", len(evidence_list))
print("Unique results:", len(unique))

print(
    "Duplicates removed:",
    len(evidence_list) - len(unique)
)

# Display unique source URLs
for item in unique:
    print(item.source_url)

assert len(unique) == 2

print("\nDeduplication test passed!")
