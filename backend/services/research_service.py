
import time

from concurrent.futures import ThreadPoolExecutor

from fastapi import params
import os
from backend.tools.arxiv_tool import search_arxiv
from backend.tools.openalex_tool import search_openalex
from backend.tools.crossref_tool import search_crossref
from backend.tools.pubmed_tool import search_pubmed
from backend.tools.europe_pmc_tool import search_europe_pmc
from backend.tools.semantic_scholar_tool import (
    search_semantic_scholar
)

from backend.tools.core_tool import search_core

from backend.tools.datacite_tool import search_datacite
from backend.services.paper_service import (
    remove_duplicates,
    calculate_relevance
)

from backend.core.publishers import get_publisher_id
from backend.core.config import DEFAULT_PAPER_LIMIT


# Maximum number of concurrent research workers
MAX_WORKERS = 4


# Registry of available research tools
RESEARCH_SOURCES = {
    "arXiv": search_arxiv,
    "OpenAlex": search_openalex,
    "Crossref": search_crossref,
    "PubMed": search_pubmed,
    "Europe PMC": search_europe_pmc,
    "Semantic Scholar": search_semantic_scholar,
    "CORE": search_core,
    "DataCite": search_datacite
}


def execute_source(
    source_name: str,
    query: str,
    limit: int,
    publisher_id: str | None,
    year_from: int | None,
    year_to: int | None,
    open_access_only: bool,
    sort_by: str = "relevance"
) -> dict:
    """
    Execute an individual academic source and
    record its results, errors and execution time.
    """

    start_time = time.perf_counter()

    try:

        # Parameters supported by all five research tools
        params = {
            "query": query,
            "limit": limit,
            "year_from": year_from,
            "year_to": year_to
        }

        # Apply source-specific parameters
        if source_name == "OpenAlex":

            params["publisher_id"] = publisher_id
            params["open_access_only"] = open_access_only
            params["sort_by"] = sort_by

        elif source_name == "Crossref":
            params["sort_by"] = sort_by

        elif source_name == "arXiv":
            params["sort_by"] = "relevance"

        elif source_name in {
            "Europe PMC",
            "Semantic Scholar",
            "CORE"
        }:

            params["open_access_only"] = open_access_only

        # Select the research tool dynamically
        search_function = RESEARCH_SOURCES[source_name]

        # Execute the selected research tool
        papers = search_function(**params)

        return {
            "status": "success",
            "papers": papers,
            "papers_found": len(papers),
            "execution_time": round(
                time.perf_counter() - start_time, 2
            ),
            "error": None
        }

    except Exception as error:

        # Handle individual source failures
        return {
            "status": "failed",
            "papers": [],
            "papers_found": 0,
            "execution_time": round(
                time.perf_counter() - start_time, 2
            ),

            # Avoid exposing sensitive request details
            "error": type(error).__name__
        }


def search_research_papers(
    query: str,
    limit: int = DEFAULT_PAPER_LIMIT,
    sources: list[str] | None = None,
    publisher: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    open_access_only: bool = False,
    sort_by: str = "relevance",
    parallel: bool = True
) -> dict:
    """
    Search multiple academic sources concurrently,
    handle failures, merge metadata and rank papers.
    """

    start_time = time.perf_counter()

    # Validate search input
    if not query.strip():
        raise ValueError("Research query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    if sort_by not in {"relevance", "recent", "citations"}:
        raise ValueError("Invalid sorting option.")

    # Select configured research sources by default.
    if sources is None:
        selected_sources = [
            source
            for source in RESEARCH_SOURCES
            if not (
                source == "Semantic Scholar"
                and not os.getenv(
                    "SEMANTIC_SCHOLAR_API_KEY", ""
                ).strip()
            )
            and not (
                source == "CORE"
                and not os.getenv(
                    "CORE_API_KEY", ""
                ).strip()
            )
        ]
    else:
        selected_sources = list(dict.fromkeys(sources))

    if not selected_sources:
        raise ValueError("Select at least one research source.")

    # Validate selected sources
    for source in selected_sources:

        if source not in RESEARCH_SOURCES:
            raise ValueError(f"Unsupported source: {source}")

    # Resolve publisher name into OpenAlex publisher ID
    publisher_id = None

    if publisher:

        publisher_id = get_publisher_id(publisher)

        if not publisher_id:
            raise ValueError(f"Unknown publisher: {publisher}")

        if "OpenAlex" not in selected_sources:
            raise ValueError(
                "Publisher filtering requires OpenAlex."
            )

        selected_sources = ["OpenAlex"]

    all_papers = []
    source_results = {}
    errors = []

    # Retrieve additional candidates for ranking
    candidate_limit = min(limit * 2, 50)

    # Store individual source results
    execution_results = {}

    # Execute research tools concurrently
    if parallel:

        workers = min(MAX_WORKERS, len(selected_sources))

        with ThreadPoolExecutor(max_workers=workers) as executor:

            # Submit individual search tasks
           futures = {
        source: executor.submit(
        execute_source,
        source,
        query,
        candidate_limit,
        publisher_id,
        year_from,
        year_to,
        open_access_only,
        sort_by
    )
    for source in selected_sources
}

            # Collect results in a consistent source order
        for source, future in futures.items():

                execution_results[source] = future.result()

    else:

    # Sequential execution for comparison and testing
        for source in selected_sources:

            execution_results[source] = execute_source(
            source,
            query,
            candidate_limit,
            publisher_id,
            year_from,
            year_to,
            open_access_only,
            sort_by
        )

    # Combine individual source results
    for source, result in execution_results.items():

        all_papers.extend(result["papers"])

        source_results[source] = {
            "status": result["status"],
            "papers_found": result["papers_found"],
            "execution_time": result["execution_time"]
        }

        if result["error"]:
            errors.append(
                f"{source}: {result['error']}"
            )

    # Merge duplicate research records
    unique_papers = remove_duplicates(all_papers)

    # Keep confirmed open-access results only
    if open_access_only:

        unique_papers = [
            paper for paper in unique_papers
            if paper.is_open_access is True
        ]

    # Calculate individual relevance scores
    for paper in unique_papers:

        paper.relevance_score = calculate_relevance(
            paper,
            query
        )

    # Sort by publication date
    if sort_by == "recent":

        unique_papers.sort(
            key=lambda paper: (
                paper.year or 0,
                paper.publication_date or "",
                paper.relevance_score or 0
            ),
            reverse=True
        )

    # Sort by citation count
    elif sort_by == "citations":

        unique_papers.sort(
            key=lambda paper: (
                paper.citation_count
                if paper.citation_count is not None
                else -1,
                paper.relevance_score or 0
            ),
            reverse=True
        )

    # Sort by relevance
    else:

        unique_papers.sort(
            key=lambda paper: paper.relevance_score or 0,
            reverse=True
        )

    # Apply the requested paper limit
    final_papers = unique_papers[:limit]

    # Count successful sources
    successful_sources = sum(
        result["status"] == "success"
        for result in source_results.values()
    )

    # Determine overall search status
    if successful_sources == 0:
        status = "failed"

    elif successful_sources < len(selected_sources):
        status = "partial_success"

    elif not final_papers:
        status = "no_results"

    else:
        status = "success"

    # Measure complete execution time
    total_execution_time = round(
        time.perf_counter() - start_time, 2
    )

    # Return structured research results
    return {
        "query": query,
        "status": status,

        "execution_mode": (
            "parallel" if parallel else "sequential"
        ),

        "execution_time": total_execution_time,

        "total_retrieved": len(all_papers),
        "total_unique": len(unique_papers),
        "total_returned": len(final_papers),

        "filters": {
            "publisher": publisher,
            "year_from": year_from,
            "year_to": year_to,
            "open_access_only": open_access_only,
            "sort_by": sort_by
        },

        "sources": source_results,
        "papers": final_papers,
        "errors": errors
    }
