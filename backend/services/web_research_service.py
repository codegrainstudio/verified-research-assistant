
import asyncio

from uuid import uuid5, NAMESPACE_URL
from urllib.parse import urlparse
from backend.services.web_evidence_service import (
    deduplicate_web_evidence
)

from backend.models.schemas import Evidence
from backend.services.cache_service import (
    generate_cache_key,
    get_cached_result,
    save_cached_result
)
from backend.services.remote_mcp_client import (
    call_tavily_tool
)

from backend.services.mcp_client import call_mcp_tool
from backend.tools.exa_tool import search_exa


def is_allowed_domain(
    url: str,
    domains: list[str] | None
) -> bool:
    """
    Validate the domain of a retrieved web source.
    """

    parsed_url = urlparse(url)

    if parsed_url.scheme not in {"http", "https"}:
        return False

    host = (parsed_url.hostname or "").lower()

    if not host:
        return False

    if not domains:
        return True

    return any(
        host == domain.lower()
        or host.endswith("." + domain.lower())
        for domain in domains
    )


def create_evidence_id(
    url: str,
    passage: str
) -> str:
    """
    Generate a consistent evidence identifier.
    """

    identifier = uuid5(
        NAMESPACE_URL,
        url + "\n" + passage
    )

    return f"WEB-{identifier.hex}"


def is_quota_error(error: Exception) -> bool:
    """
    Detect explicitly reported credit exhaustion.
    """

    message = str(error).lower()

    quota_indicators = [
        "insufficient credits",
        "credits exhausted",
        "out of credits",
        "quota exceeded",
        "usage limit exceeded",
        "payment required",
        "http 402",
        "http 432"
    ]

    return any(
        indicator in message
        for indicator in quota_indicators
    )



def build_result(
    evidence: list[Evidence],
    method: str | None,
    errors: list[str],
    status: str
) -> dict:
    """
    Remove duplicate web evidence and return
    a consistent web research response.
    """

    # Record original evidence count
    original_count = len(evidence)

    # Remove duplicate webpages
    unique_evidence = deduplicate_web_evidence(
        evidence
    )

    return {
        "status": status,
        "method": method,

        "total_retrieved": original_count,

        "duplicates_removed": (
            original_count - len(unique_evidence)
        ),

        "total_results": len(unique_evidence),

        "evidence": unique_evidence,
        "errors": errors
    }



async def _search_web_research_uncached(
    query: str,
    limit: int = 5,
    trusted_domains: list[str] | None = None
) -> dict:
    """
    Search web evidence using multiple providers.

    Priority:
    1. Tavily Remote MCP
    2. Tavily Local MCP
    3. Exa AI
    """

    # Validate search input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 10:
        raise ValueError("Limit must be between 1 and 10.")

    errors = []
    skip_tavily_fallback = False
    successful_request = False

    # ==========================================
    # METHOD 1: Tavily Remote MCP
    # ==========================================

    try:

        arguments = {
            "query": query,
            "max_results": limit,
            "search_depth": "basic",
            "include_images": False,
            "include_raw_content": False
        }

        if trusted_domains:
            arguments["include_domains"] = trusted_domains

        result = await call_tavily_tool(
            "tavily_search",
            arguments
        )

        if not isinstance(result, dict):
            raise ValueError("Unexpected remote response.")

        evidence_list = []

        for item in result.get("results", []):

            title = item.get("title")
            url = item.get("url")
            passage = item.get("content")

            if not title or not url or not passage:
                continue

            if not is_allowed_domain(
                url, trusted_domains
            ):
                continue

            evidence = Evidence(
                evidence_id=create_evidence_id(
                    url, passage
                ),
                source_id=url,
                source_title=title,
                passage=passage,
                source_url=url,
                page_number=None
            )

            evidence_list.append(evidence)

        successful_request = True

        # Stop here if Tavily returns usable evidence
        if evidence_list:

            return build_result(
                evidence_list[:limit],
                "remote_mcp",
                errors,
                "success"
            )

        errors.append(
            "Remote MCP: No usable evidence."
        )

    except Exception as error:

        errors.append(
            f"Remote MCP: {type(error).__name__}"
        )

        # Do not retry the same provider if credits
        # are explicitly reported as exhausted
        if is_quota_error(error):
            skip_tavily_fallback = True

    # ==========================================
    # METHOD 2: Tavily Local MCP
    # ==========================================

    if not skip_tavily_fallback:

        try:

            result = await call_mcp_tool(
                "search_web_evidence",
                {
                    "query": query,
                    "limit": limit
                }
            )

            evidence_list = []

            for item in result.get("evidence", []):

                evidence = Evidence.model_validate(item)

                url = evidence.source_url or ""

                if not is_allowed_domain(
                    url, trusted_domains
                ):
                    continue

                evidence.evidence_id = create_evidence_id(
                    url,
                    evidence.passage
                )

                evidence_list.append(evidence)

            successful_request = True

            # Stop here if local MCP succeeds
            if evidence_list:

                return build_result(
                    evidence_list[:limit],
                    "local_mcp_fallback",
                    errors,
                    "success"
                )

            errors.append(
                "Local MCP: No usable evidence."
            )

        except Exception as error:

            errors.append(
                f"Local MCP: {type(error).__name__}"
            )

    else:

        errors.append(
            "Local MCP skipped: Tavily quota exhausted."
        )

    # ==========================================
    # METHOD 3: Exa AI independent fallback
    # ==========================================

    try:

        # Run the synchronous Exa function without
        # blocking the asynchronous event loop
        evidence_list = await asyncio.to_thread(
            search_exa,
            query=query,
            limit=limit,
            trusted_domains=trusted_domains
        )

        successful_request = True

        if evidence_list:

            return build_result(
                evidence_list[:limit],
                "exa_fallback",
                errors,
                "success"
            )

        errors.append("Exa: No usable evidence.")

    except Exception as error:

        errors.append(
            f"Exa: {type(error).__name__}"
        )

    # All available methods returned no usable evidence
    return build_result(
        [],
        None,
        errors,
        "no_results" if successful_request else "failed"
    )


async def search_web_research(
    query: str,
    limit: int = 5,
    trusted_domains: list[str] | None = None
) -> dict:
    """
    Search web evidence with persistent caching.
    """

    # Validate the search configuration
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 10:
        raise ValueError("Limit must be between 1 and 10.")

    # Generate a unique cache identifier
    cache_key = generate_cache_key(
        query,
        limit,
        trusted_domains
    )

    # Check for previously saved results
    try:

        cached_result = await asyncio.to_thread(
            get_cached_result,
            cache_key
        )

        if cached_result is not None:
            return cached_result

    except Exception:

        # Cache failure should not stop research
        pass

    # Execute fresh web research when cache is unavailable
    result = await _search_web_research_uncached(
        query=query,
        limit=limit,
        trusted_domains=trusted_domains
    )

    result["cache_hit"] = False

    # Save successful results for future requests
    try:

        await asyncio.to_thread(
            save_cached_result,
            cache_key,
            result
        )

    except Exception:

        # Continue even if cache storage fails
        pass

    return result
