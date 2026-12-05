
import asyncio

from fastmcp import Client
from backend.mcp_servers.research_server import mcp


async def main():
    """
    Test MCP server connectivity and tool discovery.
    """

    # Establish a connection with the MCP server
    async with Client(mcp) as client:

        # Discover all registered MCP tools
        tools = await client.list_tools()

        print("MCP connection successful!")
        print("Total MCP tools:", len(tools))

        # Display registered tool names
        for tool in tools:
            print("-", tool.name)


# Execute the asynchronous test
if __name__ == "__main__":
    asyncio.run(main())
