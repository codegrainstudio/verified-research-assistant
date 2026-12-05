
import asyncio

from backend.rag.pdf_loader import extract_pdf_text

from backend.services.mcp_client import (
    discover_tools,
    call_mcp_tool
)


async def main():

    # Identify the already indexed research document
    document = extract_pdf_text("sample.pdf")

    document_id = document["document_id"]

    # Discover all registered MCP tools
    tools = await discover_tools()

    print("Total MCP tools:", len(tools))

    for tool in tools:
        print("-", tool["name"])

    # Verify the RAG tool is registered
    assert any(
        tool["name"] == "search_document"
        for tool in tools
    )

    print("\nExecuting RAG through MCP...")

    # Retrieve document evidence through the MCP protocol
    result = await call_mcp_tool(
        "search_document",
        {
            "query": (
                "How does IRUNet combine "
                "InceptionResNetV2 and UNet?"
            ),
            "document_id": document_id,
            "limit": 3
        }
    )

    print("\nStatus:", result["status"])
    print("Retrieved evidence:", result["total_results"])
    print("Embedding tokens:", result["embedding_tokens"])

    # Display retrieved source passages
    for index, (evidence, details) in enumerate(
        zip(
            result["evidence"],
            result["retrieval_details"]
        ),
        start=1
    ):

        print(f"\nRESULT {index}")

        print("Source:", evidence["source_title"])
        print("Page:", evidence["page_number"])
        print("Similarity:", details["similarity"])

        print(
            "Evidence:",
            evidence["passage"][:200]
        )

    # Verify successful MCP retrieval
    assert result["status"] == "success"

    assert result["total_results"] > 0

    assert all(
        item["source_id"] == document_id
        for item in result["evidence"]
    )

    print("\nRAG MCP integration test passed!")


if __name__ == "__main__":
    asyncio.run(main())
