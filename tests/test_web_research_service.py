
import asyncio

from backend.services.web_research_service import (
    search_web_research
)


async def main():

    result = await search_web_research(
        query="LangGraph multi-agent architecture",
        limit=3,
        trusted_domains=["docs.langchain.com"]
    )

    print("Status:", result["status"])
    print("Method:", result["method"])
    print("Total results:", result["total_results"])
    print("Errors:", result["errors"])

    for evidence in result["evidence"]:

        print("\nEvidence ID:", evidence.evidence_id)
        print("Title:", evidence.source_title)
        print("URL:", evidence.source_url)


if __name__ == "__main__":
    asyncio.run(main())
