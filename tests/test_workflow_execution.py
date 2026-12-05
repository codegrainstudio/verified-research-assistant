import asyncio
import importlib

from uuid import uuid4
from unittest.mock import patch

from langgraph.types import Command

from backend.models.state import initialize_state

from backend.models.schemas import (
    ResearchPlan,
    ResearchTask,
    VerifiedClaim,
    Evidence
)

from backend.core.config import MAX_VERIFICATION_RETRIES


workflow_module = importlib.import_module(
    "backend.workflows.research_workflow"
)


def mock_planner(state):

    plan = ResearchPlan(
        research_question=state["research_question"],
        objective="Investigate IRUNet performance.",
        tasks=[
            ResearchTask(
                task_id="T001",
                question="What is the accuracy of IRUNet?",
                keywords=["IRUNet accuracy"],
                tool="paper_search"
            )
        ],
        requires_approval=True
    )

    return {
        "research_plan": plan.model_dump(),
        "status": "awaiting_approval",
        "current_agent": "planner",
        "approved": False
    }


async def mock_researcher(state):

    evidence = list(state.get("evidence", []))

    retry_count = state.get("retry_count", 0)

    evidence.append(
        Evidence(
            evidence_id=f"TEST-E{retry_count + 1:03d}",
            source_id="TEST-SOURCE",
            source_title="Synthetic Research Evidence",
            passage=(
                "IRUNet achieved an accuracy of 98.21%."
                if retry_count > 0
                else "IRUNet uses deep learning."
            )
        ).model_dump()
    )

    return {
        "status": "research_completed",
        "current_agent": "researcher",
        "evidence": evidence
    }


def mock_verifier(state):

    # Keep the claim unresolved during initial verification
    resolved = (
        state.get("retry_count", 0) > 0
        and "retry limit" not in state["research_question"]
    )

    claim = VerifiedClaim(
        claim_id="C001",
        claim="IRUNet achieved an accuracy of 98.21%.",
        status=(
            "supported"
            if resolved
            else "insufficient_evidence"
        ),
        evidence_ids=["TEST-E002"] if resolved else [],
        explanation=(
            "Supported by additional evidence."
            if resolved
            else "Additional evidence required."
        )
    )

    return {
        "status": (
            "verification_completed"
            if resolved
            else "verification_needs_research"
        ),
        "current_agent": "verifier",
        "candidate_claims": [claim.claim],
        "verified_claims": [claim.model_dump()],
        "unsupported_claims": (
            [] if resolved else [claim.model_dump()]
        )
    }


def mock_writer(state):

    return {
        "status": "report_completed",
        "current_agent": "writer"
    }


def create_config():

    return {
        "configurable": {
            "thread_id": str(uuid4())
        },
        "recursion_limit": 50
    }


async def main():

    # Mock external operations to avoid API costs
    with patch.multiple(
        workflow_module,
        planner_agent_node=mock_planner,
        researcher_agent_node=mock_researcher,
        verifier_agent_node=mock_verifier,
        writer_agent_node=mock_writer
    ), patch(
        "backend.workflows.retry_research.researcher_agent_node",
        new=mock_researcher
    ):

        workflow = workflow_module.build_research_workflow()

        # TEST 1: Invalid input
        config = create_config()

        result = await workflow.ainvoke(
            initialize_state(""),
            config=config
        )

        assert result["status"] == "invalid_input"

        print("Invalid input handling: PASS")

        # TEST 2: Pause for human approval
        config = create_config()

        result = await workflow.ainvoke(
            initialize_state("Evaluate IRUNet performance."),
            config=config
        )

        assert result["status"] == "awaiting_approval"
        assert not result["approved"]
        assert "__interrupt__" in result
        assert not result["evidence"]

        print("Human approval interrupt: PASS")
        print("Research blocked before approval: PASS")

        # TEST 3: Approve and resume workflow
        result = await workflow.ainvoke(
            Command(
                resume={"decision": "approve"}
            ),
            config=config
        )
        print("\nAPPROVAL DEBUG")
        print("Status:", result.get("status"))
        print("Approved:", result.get("approved"))
        print("Errors:", result.get("errors"))
        print("Execution logs:", result.get("execution_logs"))
        
        assert result["approved"] is True
        assert result["status"] == "report_completed", result
        assert result["retry_count"] == 1
        assert len(result["evidence"]) == 2
        assert not result["unsupported_claims"]

        print("Workflow resume: PASS")
        print("Adaptive retry execution: PASS")
        print("Evidence accumulation: PASS")
        print("Successful verification routing: PASS")
        print("Writer Agent routing: PASS")

        # TEST 4: Reject research plan
        config = create_config()

        await workflow.ainvoke(
            initialize_state("Evaluate IRUNet performance."),
            config=config
        )

        result = await workflow.ainvoke(
            Command(
                resume={"decision": "reject"}
            ),
            config=config
        )

        assert result["status"] == "plan_rejected"
        assert result["approved"] is False
        assert not result["evidence"]

        print("Human rejection handling: PASS")

        # TEST 5: Maximum retry termination
        config = create_config()

        await workflow.ainvoke(
            initialize_state(
                "Evaluate IRUNet performance with retry limit."
            ),
            config=config
        )

        result = await workflow.ainvoke(
            Command(
                resume={"decision": "approve"}
            ),
            config=config
        )

        assert result["retry_count"] == MAX_VERIFICATION_RETRIES
        assert result["status"] == "report_completed"
        assert result["unsupported_claims"]
        assert len(result["evidence"]) == 3

        print("Maximum retry enforcement: PASS")
        print("Infinite loop protection: PASS")
        print("Unresolved claim preservation: PASS")

        # Confirm that workflow execution has ended
        snapshot = await workflow.aget_state(config)

        assert not snapshot.next

        print("Workflow termination: PASS")

        print("\nWorkflow execution tests passed!")


if __name__ == "__main__":
    asyncio.run(main())