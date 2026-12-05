
import asyncio

from backend.services.remote_mcp_client import (
    discover_tavily_tools
)


async def main():

    print("Connecting to Tavily Remote MCP...")

    tools = await discover_tavily_tools()

    print("\nRemote MCP connection successful!")
    print("Total discovered tools:", len(tools))

    for tool in tools:
        print("-", tool["name"])


if __name__ == "__main__":
    asyncio.run(main())
