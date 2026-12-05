
import asyncio

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, AsyncMock

from backend.models.schemas import Evidence

from backend.services.web_research_service import (
    search_web_research
)


async def main():

    # Sample evidence for offline testing
    sample_evidence = Evidence(
        evidence_id="TEST-001",
        source_id="https://example.com/research",
        source_title="Example Research Evidence",
        passage="This is simulated research evidence.",
        source_url="https://example.com/research",
        page_number=None
    )

    sample_result = {
        "status": "success",
        "method": "remote_mcp",
        "total_retrieved": 1,
        "duplicates_removed": 0,
        "total_results": 1,
        "evidence": [sample_evidence],
        "errors": []
    }

    # Use a temporary database for testing
    with TemporaryDirectory() as temporary_folder:

        database_path = (
            Path(temporary_folder) / "test_cache.db"
        )

        with patch(
            "backend.services.cache_service.CACHE_DB_PATH",
            database_path
        ):

            # Simulate web search without making API calls
            with patch(
                "backend.services.web_research_service."
                "_search_web_research_uncached",
                new_callable=AsyncMock
            ) as search_mock:

                search_mock.return_value = sample_result

                print("FIRST SEARCH")
                print("-" * 40)

                first = await search_web_research(
                    "LangGraph research",
                    limit=3
                )

                print("Cache hit:", first["cache_hit"])

                print("\nSECOND SEARCH")
                print("-" * 40)

                second = await search_web_research(
                    "LangGraph research",
                    limit=3
                )

                print("Cache hit:", second["cache_hit"])

                print(
                    "\nSearch function calls:",
                    search_mock.await_count
                )

                # Verify that the second search used the cache
                assert first["cache_hit"] is False
                assert second["cache_hit"] is True
                assert search_mock.await_count == 1

                print("\nCaching test passed!")


if __name__ == "__main__":
    asyncio.run(main())
