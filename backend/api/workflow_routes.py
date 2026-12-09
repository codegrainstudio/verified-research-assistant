import asyncio

from uuid import uuid4, UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from langgraph.types import Command

from backend.models.schemas import ResearchPlan

from backend.models.state import initialize_state

from backend.workflows.persistent_workflow import (
    open_persistent_workflow
)

from backend.workflows.human_approval import (
    review_research_plan
)


router = APIRouter(
    prefix="/api/v1/workflow",
    tags=["Agentic Workflow"]
)


# Prevent simultaneous workflow approval requests
# within the single-process local API server
resume_lock = asyncio.Lock()


class StartResearchRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    document_id: str | None = Field(
        default=None,
        max_length=128
    )


class ApproveResearchRequest(BaseModel):

    edited_plan: ResearchPlan | None = None


def create_workflow_config(thread_id: str):

    """Create the persistent checkpoint configuration."""

    return {

        "configurable": {

            "thread_id": thread_id

        }

    }


def build_workflow_response(
    thread_id: str,
    snapshot
) -> dict:

    """Convert checkpoint state into an API response."""

    state = dict(snapshot.values)

    awaiting_approval = (

        state.get("status") == "awaiting_approval"

        and "human_approval" in snapshot.next

    )

    return {

        "thread_id": thread_id,

        "status": state.get("status"),

        "current_agent": state.get("current_agent"),

        "awaiting_approval": awaiting_approval,

        "next_nodes": list(snapshot.next),

        "state": state

    }


# ENDPOINT 1: Start a new research workflow
@router.post("/start")
async def start_research(
    request: StartResearchRequest
):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Research question cannot be empty."
        )

    # Generate a unique persistent session identifier
    thread_id = str(uuid4())

    config = create_workflow_config(thread_id)

    state = initialize_state(

        question=question,

        document_id=request.document_id

    )

    try:

        async with open_persistent_workflow() as workflow:

            # Execute guardrails and Planner Agent
            # Existing interrupt pauses for human approval
            await workflow.ainvoke(
                state,
                config=config
            )

            snapshot = await workflow.aget_state(
                config
            )

            return build_workflow_response(

                thread_id,

                snapshot

            )

    except Exception:

        raise HTTPException(

            status_code=500,

            detail={
                "message": "Research workflow failed to start.",
                "thread_id": thread_id
            }

        )


async def resume_research(
    thread_id: str,
    decision: str,
    edited_plan: ResearchPlan | None = None
):

    """Resume an existing human approval interrupt."""

    config = create_workflow_config(thread_id)

    async with resume_lock:

        try:

            async with open_persistent_workflow() as workflow:

                # Load existing checkpoint
                snapshot = await workflow.aget_state(
                    config
                )

                if not snapshot.values:

                    raise HTTPException(
                        status_code=404,
                        detail="Research session not found."
                    )

                state = snapshot.values

                # Require an actual pending approval
                if (

                    state.get("status") != "awaiting_approval"

                    or "human_approval" not in snapshot.next

                ):

                    raise HTTPException(

                        status_code=409,

                        detail=(
                            "Research session is not awaiting approval."
                        )

                    )

                # Validate the decision and edited plan before resuming
                review_research_plan(

                    state=state,

                    decision=decision,

                    edited_plan=edited_plan

                )

                resume_value = {

                    "decision": decision

                }

                if edited_plan is not None:

                    resume_value["edited_plan"] = (
                        edited_plan.model_dump(mode="json")
                    )

                # Only resume through the existing LangGraph interrupt
                await workflow.ainvoke(

                    Command(resume=resume_value),

                    config=config

                )

                updated = await workflow.aget_state(
                    config
                )

                return build_workflow_response(

                    thread_id,

                    updated

                )

        except HTTPException:

            raise

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        except Exception:

            raise HTTPException(
                status_code=500,
                detail="Research workflow execution failed."
            )


# ENDPOINT 2: Approve or edit a research plan
@router.post("/{thread_id}/approve")
async def approve_research(

    thread_id: UUID,

    request: ApproveResearchRequest

):

    return await resume_research(

        thread_id=str(thread_id),

        decision="approve",

        edited_plan=request.edited_plan

    )


# ENDPOINT 3: Reject a research plan
@router.post("/{thread_id}/reject")
async def reject_research(thread_id: UUID):

    return await resume_research(

        thread_id=str(thread_id),

        decision="reject"

    )


# ENDPOINT 4: Retrieve a persistent research session
@router.get("/{thread_id}")
async def get_research_session(thread_id: UUID):

    thread_id = str(thread_id)

    config = create_workflow_config(thread_id)

    try:

        async with open_persistent_workflow() as workflow:

            snapshot = await workflow.aget_state(
                config
            )

            if not snapshot.values:

                raise HTTPException(
                    status_code=404,
                    detail="Research session not found."
                )

            return build_workflow_response(

                thread_id,

                snapshot

            )

    except HTTPException:

        raise

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve research session."
        )