from uuid import UUID

from fastapi import APIRouter, HTTPException

from pydantic import BaseModel, Field

from backend.services.citation_network_service import (
    build_citation_network
)

from backend.services.performance_service import (
    get_performance_metrics
)

from backend.services.evidence_integrity_service import (
    get_integrity_cache_metrics
)

from backend.workflows.persistent_workflow import (
    open_persistent_workflow
)


router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["Analytics"]
)


class CitationNetworkRequest(BaseModel):

    doi: str = Field(
        min_length=1,
        max_length=500
    )

    limit: int = Field(
        default=10,
        ge=1,
        le=20
    )


# ENDPOINT 1: Interactive citation network data
@router.post("/citation-network")
def citation_network(
    request: CitationNetworkRequest
):

    try:

        return build_citation_network(

            doi=request.doi,

            limit=request.limit

        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail="Citation network retrieval failed."
        )


# ENDPOINT 2: Overall API performance
@router.get("/performance")
def performance_metrics():

    return {

        "api": get_performance_metrics(),

        "integrity_cache": (
            get_integrity_cache_metrics()
        )

    }


# ENDPOINT 3: Agent activities and LLM costs
@router.get("/workflow/{thread_id}")
async def workflow_analytics(
    thread_id: UUID
):

    config = {

        "configurable": {

            "thread_id": str(thread_id)

        }

    }

    async with open_persistent_workflow() as workflow:

        snapshot = await workflow.aget_state(
            config
        )

        if not snapshot.values:

            raise HTTPException(
                status_code=404,
                detail="Research session not found."
            )

        state = snapshot.values

        return {

            "thread_id": str(thread_id),

            "status": state.get("status"),

            "current_agent": state.get(
                "current_agent"
            ),

            "execution_logs": state.get(
                "execution_logs", []
            ),

            "errors": state.get(
                "errors", []
            ),

            "retry_count": state.get(
                "retry_count", 0
            ),

            "papers_retrieved": len(
                state.get("papers", [])
            ),

            "evidence_retrieved": len(
                state.get("evidence", [])
            ),

            "input_tokens": state.get(
                "input_tokens", 0
            ),

            "output_tokens": state.get(
                "output_tokens", 0
            ),

            "total_tokens": state.get(
                "total_tokens", 0
            ),

            "embedding_tokens": state.get(
                "embedding_tokens", 0
            ),

            "estimated_cost": state.get(
                "estimated_cost", 0
            )

        }