
import asyncio
import json

from backend.services.remote_mcp_client import (
    create_tavily_mcp_client
)


async def main():

    print("Connecting to Tavily Remote MCP...")

    async with create_tavily_mcp_client() as client:

        # Discover available remote tools
        tools = await client.list_tools()

        # Find the web search tool
        search_tool = next(
            (
                tool for tool in tools
                if tool.name == "tavily_search"
            ),
            None
        )

        if search_tool is None:
            raise RuntimeError("Search tool not available.")

        # Read the supported input parameters
        schema = search_tool.input_schema
        properties = schema.get("properties", {})

        print("\nTool:", search_tool.name)
        print("Supported parameters:", list(properties))

        # Prepare search arguments
        arguments = {
            "query": "LangGraph multi-agent official documentation"
        }

        # Apply cost-efficient settings if supported
        if "search_depth" in properties:
            arguments["search_depth"] = "basic"

        if "max_results" in properties:
            arguments["max_results"] = 3

        if "include_answer" in properties:
            arguments["include_answer"] = False

        if "include_raw_content" in properties:
            arguments["include_raw_content"] = False

        # Restrict search to trusted documentation domains
        if "include_domains" in properties:
            arguments["include_domains"] = [
                "docs.langchain.com",
                "langchain-ai.github.io"
            ]

        print("\nExecuting remote MCP search...")

        # Invoke the actual remote MCP tool
        result = await client.call_tool(
            search_tool.name,
            arguments
        )

        # Extract the tool response
        if result.data is not None:
            output = result.data
        else:
            output = [
                item.model_dump(mode="json")
                for item in result.content
            ]

        print("\nRemote MCP search response:")

        # Display a limited portion of the response
        print(
            json.dumps(
                output,
                indent=2,
                ensure_ascii=False,
                default=str
            )[:4000]
        )

        print("\nRemote MCP search completed!")


if __name__ == "__main__":
    asyncio.run(main())
