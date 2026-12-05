
import asyncio

from backend.services.mcp_client import call_mcp_tool


async def main():

    # TEST 1: Academic paper search through MCP
    print("TEST 1: Academic Paper Search")
    print("-" * 50)

    research = await call_mcp_tool(
        "search_papers",
        {
            "query": "retrieval augmented generation",
            "limit": 3,
            "sources": ["arXiv", "OpenAlex"],
            "year_from": 2023,
            "year_to": 2026
        }
    )

    print("Status:", research["status"])
    print("Papers returned:", research["total_returned"])

    for paper in research["papers"]:

        print(
            paper["title"],
            "|",
            paper["year"],
            "|",
            paper["source"]
        )

    # TEST 2: DOI verification through MCP
    print("\nTEST 2: DOI Verification")
    print("-" * 50)

    citation = await call_mcp_tool(
        "verify_citation",
        {
            "doi": "10.18653/v1/2024.findings-acl.372"
        }
    )

    print("DOI found:", citation["found"])

    if citation["found"]:

        paper = citation["paper"]

        print("Title:", paper["title"])
        print("Publisher:", paper["publisher"])
        print("Year:", paper["year"])
        print("DOI:", paper["doi"])

    # TEST 3: General web search through MCP
    print("\nTEST 3: Web Evidence Search")
    print("-" * 50)

    web = await call_mcp_tool(
        "search_web_evidence",
        {
            "query": "LangGraph official documentation",
            "limit": 2
        }
    )

    print("Results:", web["total_results"])

    for evidence in web["evidence"]:

        print(
            evidence["source_title"],
            "|",
            evidence["source_url"]
        )

    print("\nAll MCP test requests completed.")


if __name__ == "__main__":
    asyncio.run(main())
