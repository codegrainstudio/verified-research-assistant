
import asyncio

from unittest.mock import patch, AsyncMock

from backend.services.web_research_service import (
    search_web_research
)


async def main():

    print("Testing independent provider fallback...")

    # Simulate Tavily credit exhaustion
    with patch(
        "backend.services.web_research_service.call_tavily_tool",
        new_callable=AsyncMock
    ) as remote_mock:

        remote_mock.side_effect = RuntimeError(
            "Tavily credits exhausted"
        )

        # Ensure that the local Tavily method is skipped
        with patch(
            "backend.services.web_research_service.call_mcp_tool",
            new_callable=AsyncMock
        ) as local_mock:

            result = await search_web_research(
                query="LangGraph multi-agent architecture",
                limit=3,
                trusted_domains=["docs.langchain.com"]
            )

            print("\nStatus:", result["status"])
            print("Method:", result["method"])
            print("Total results:", result["total_results"])
            print("Errors:", result["errors"])

            print(
                "Local Tavily calls:",
                local_mock.await_count
            )

            for evidence in result["evidence"]:

                print("\nTitle:", evidence.source_title)
                print("URL:", evidence.source_url)

            # Verify quota-aware routing
            assert local_mock.await_count == 0

            assert result["method"] == "exa_fallback"
            assert result["total_results"] > 0

            print("\nFallback test passed!")


if __name__ == "__main__":
    asyncio.run(main())
