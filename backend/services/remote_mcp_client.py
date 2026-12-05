
import os
import json

from dotenv import load_dotenv

from fastmcp import Client
from fastmcp.client.transports import (
    StreamableHttpTransport
)


# Load environment variables
load_dotenv()

# Official Tavily remote MCP endpoint
TAVILY_MCP_URL = "https://mcp.tavily.com/mcp/"

# Retrieve the existing Tavily API key
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")


def create_tavily_mcp_client() -> Client:
    """
    Create a client for the official Tavily remote
    MCP server using Streamable HTTP transport.
    """

    # Validate API key availability
    if not TAVILY_API_KEY:
        raise ValueError("TAVILY_API_KEY is missing.")

    # Configure cost-efficient search defaults
    default_parameters = {
        "search_depth": "basic",
        "include_images": False,
        "include_raw_content": False
    }

    # Configure secure remote MCP connection
    transport = StreamableHttpTransport(
        url=TAVILY_MCP_URL,
        headers={
            "Authorization": (
                f"Bearer {TAVILY_API_KEY}"
            ),
            "DEFAULT_PARAMETERS": json.dumps(
                default_parameters
            )
        }
    )

    # Initialize remote MCP client
    return Client(
        transport,
        timeout=120
    )


async def discover_tavily_tools() -> list[dict]:
    """
    Discover tools available on the official
    Tavily remote MCP server.
    """

    async with create_tavily_mcp_client() as client:

        tools = await client.list_tools()

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.input_schema
            }
            for tool in tools
        ]


async def call_tavily_tool(
    tool_name: str,
    arguments: dict | None = None
):
    """
    Execute an available Tavily remote MCP tool.
    """

    async with create_tavily_mcp_client() as client:

        result = await client.call_tool(
            tool_name,
            arguments or {}
        )

        # Prefer structured data when available
        if result.data is not None:
            return result.data

        # Otherwise return MCP content blocks
        return [
            item.model_dump(mode="json")
            for item in result.content
        ]
