
import sys

from pathlib import Path
from fastmcp import Client
from fastmcp.client.transports import StdioTransport


# Automatically locate the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def create_mcp_client() -> Client:
    """
    Create an MCP client that communicates with
    our research server through a separate process.
    """

    # Configure the local MCP server connection
    transport = StdioTransport(

        # Use Python from the active virtual environment
        command=sys.executable,

        # Start our custom MCP server as a module
        args=[
            "-m",
            "backend.mcp_servers.research_server"
        ],

        # Set the project's root directory
        cwd=str(PROJECT_ROOT),

        # Close the subprocess when the session ends
        keep_alive=False
    )

    # Initialize the MCP client
    return Client(
        transport,
        timeout=180
    )


async def discover_tools() -> list[dict]:
    """
    Discover all tools available on the MCP server
    along with their descriptions and input schemas.
    """

    async with create_mcp_client() as client:

        tools = await client.list_tools()

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_schema
            }
            for tool in tools
        ]


async def call_mcp_tool(
    tool_name: str,
    arguments: dict | None = None
):
    """
    Execute a registered MCP tool using its name
    and return the structured result.
    """

    async with create_mcp_client() as client:

        # Send tool execution request
        result = await client.call_tool(
            tool_name,
            arguments or {}
        )

        # Return the processed tool response
        return result.data
