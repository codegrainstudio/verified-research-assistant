
import asyncio

from backend.services.mcp_client import (
    discover_tools,
    call_mcp_tool
)


async def main():

    # Discover registered MCP tools
    tools = await discover_tools()

    print("MCP server connection successful!")
    print("Total discovered tools:", len(tools))

    for tool in tools:
        print("-", tool["name"])

    # Execute a tool through the MCP protocol
    print("\nExecuting get_publishers tool...")

    publishers = await call_mcp_tool(
        "get_publishers"
    )

    print("\nAvailable publishers:")
    print(publishers)

    print("\nMCP tool execution successful!")


if __name__ == "__main__":
    asyncio.run(main())
