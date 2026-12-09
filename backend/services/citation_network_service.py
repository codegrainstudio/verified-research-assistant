import os
import re
import requests

from urllib.parse import quote

from dotenv import load_dotenv

from backend.services.paper_service import normalize_doi


load_dotenv()

OPENALEX_API = "https://api.openalex.org"

SELECT_FIELDS = (
    "id,doi,display_name,publication_year,"
    "cited_by_count,is_retracted"
)


def openalex_request(path, params=None):

    """Execute an OpenAlex request."""

    params = dict(params or {})

    api_key = os.getenv("OPENALEX_API_KEY")

    if api_key:

        params["api_key"] = api_key

    response = requests.get(

        f"{OPENALEX_API}/{path}",

        params=params,

        timeout=20

    )

    response.raise_for_status()

    return response.json()


def create_graph_node(
    work: dict,
    role: str
) -> dict:

    """Convert publication metadata into a graph node."""

    return {

        "id": work["id"],

        "title": work.get("display_name") or work["id"],

        "doi": normalize_doi(work.get("doi")) or None,

        "year": work.get("publication_year"),

        "citation_count": work.get("cited_by_count"),

        "is_retracted": work.get("is_retracted"),

        "role": role,

        "source": "OpenAlex"

    }


def build_citation_network(
    doi: str,
    limit: int = 10
) -> dict:

    """Generate a bounded citation neighborhood."""

    doi = normalize_doi(doi)

    if not re.fullmatch(
        r"10\.\d{4,9}/\S+",
        doi
    ):

        raise ValueError("Invalid DOI.")

    if not 1 <= limit <= 20:

        raise ValueError("Limit must be between 1 and 20.")

    # STEP 1: Retrieve the central research paper
    root = openalex_request(

        "works/https://doi.org/"
        + quote(doi, safe="/")

    )

    if normalize_doi(root.get("doi")) != doi:

        raise ValueError("Returned DOI does not match.")

    root_id = root["id"]

    short_id = root_id.rsplit("/", 1)[-1]

    nodes = {

        root_id: create_graph_node(
            root,
            "central"
        )

    }

    edges = []

    errors = []

    # STEP 2: Retrieve referenced publications
    reference_ids = list(dict.fromkeys(

        root.get("referenced_works") or []

    ))[:limit]

    reference_map = {}

    if reference_ids:

        try:

            short_ids = [

                item.rsplit("/", 1)[-1]

                for item in reference_ids

            ]

            reference_result = openalex_request(

                "works",

                {

                    "filter": (
                        "openalex:"
                        + "|".join(short_ids)
                    ),

                    "per_page": limit,

                    "select": SELECT_FIELDS

                }

            )

            reference_map = {

                work["id"]: work

                for work in reference_result.get(
                    "results", []
                )

            }

        except Exception as error:

            errors.append(

                "Reference metadata: "
                + type(error).__name__

            )

    # Preserve actual reference relationships
    for reference_id in reference_ids:

        if reference_id == root_id:
            continue

        work = reference_map.get(

            reference_id,

            {"id": reference_id}

        )

        nodes[reference_id] = create_graph_node(
            work,
            "reference"
        )

        edges.append({

            "source": root_id,

            "target": reference_id,

            "relationship": "cites"

        })

    # STEP 3: Retrieve papers citing the central work
    try:

        citing_result = openalex_request(

            "works",

            {

                "filter": f"cites:{short_id}",

                "per_page": limit,

                "sort": "cited_by_count:desc",

                "select": SELECT_FIELDS

            }

        )

        for work in citing_result.get(
            "results", []
        ):

            work_id = work["id"]

            if work_id == root_id:
                continue

            if work_id not in nodes:

                nodes[work_id] = create_graph_node(
                    work,
                    "citing"
                )

            edges.append({

                "source": work_id,

                "target": root_id,

                "relationship": "cites"

            })

    except Exception as error:

        errors.append(

            "Citing papers: "
            + type(error).__name__

        )

    # STEP 4: Return graph-ready data
    return {

        "status": (
            "partial" if errors else "success"
        ),

        "central_paper_id": root_id,

        "doi": doi,

        "nodes": list(nodes.values()),

        "edges": edges,

        "total_nodes": len(nodes),

        "total_edges": len(edges),

        "errors": errors

    }