from uuid import UUID

from fastapi import APIRouter, HTTPException

from pydantic import BaseModel, Field

from backend.models.slr_schemas import (
    SLRProtocol,
    SLRReviewDecision
)

from backend.services.slr_pipeline_service import (
    prepare_slr_review,
    complete_slr_review
)

from backend.api.review_sessions import (
    create_review_session,
    begin_review,
    finish_review
)


router = APIRouter(
    prefix="/api/v1/slr",
    tags=["Systematic Literature Review"]
)


class SLRPrepareRequest(BaseModel):

    protocol: SLRProtocol

    limit: int = Field(
        default=15,
        ge=1,
        le=50
    )

    sources: list[str] | None = None


class SLRCompleteRequest(BaseModel):

    human_decisions: list[SLRReviewDecision] = Field(
        min_length=1,
        max_length=50
    )


# ENDPOINT 4: Prepare SLR for human screening
@router.post("/prepare")
def prepare_review(
    request: SLRPrepareRequest
):

    try:

        prepared = prepare_slr_review(

            protocol=request.protocol,

            limit=request.limit,

            sources=request.sources

        )

        session_id = None

        if prepared["status"] == "awaiting_human_review":

            session_id = create_review_session(
                "slr",
                prepared
            )

        return {

            "session_id": session_id,

            **prepared

        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="SLR preparation failed."
        )


# ENDPOINT 5: Complete approved SLR
@router.post("/{session_id}/complete")
def complete_review(

    session_id: UUID,

    request: SLRCompleteRequest

):

    session_id = str(session_id)

    try:

        prepared = begin_review(
            session_id,
            "slr"
        )

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="SLR review session not found or expired."
        )

    except (RuntimeError, ValueError):

        raise HTTPException(
            status_code=409,
            detail="SLR session is unavailable for review."
        )

    completed = False

    try:

        result = complete_slr_review(

            prepared_review=prepared,

            human_decisions=request.human_decisions

        )

        completed = True

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="SLR completion failed."
        )

    finally:

        finish_review(
            session_id,
            completed
        )