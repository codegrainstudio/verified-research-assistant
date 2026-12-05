import asyncio

from unittest.mock import patch

from backend.models.state import initialize_state

from backend.models.schemas import (
    ResearchPlan,
    ResearchTask,
    Evidence
)

from backend.workflows.retry_research import retry_research_node


async def main():

    state = initialize_state(
        "Evaluate IRUNet performance."
    )

    state["approved"] = True
    state["status"] = "retry_prepared"
    state["retry_count"] = 1

    original_plan = ResearchPlan(
        research_question=state["research_question"],
        objective="Investigate IRUNet performance.",
        tasks=[
            ResearchTask(
                task_id="T001",
                question="Evaluate IRUNet performance.",
                keywords=["IRUNet performance"],
                tool="paper_search"
            )
        ],
        requires_approval=True
    ).model_dump()

    state["research_plan"] = original_plan

    state["candidate_claims"] = [
        "IRUNet achieved an accuracy of 98.21%."
    ]

    state["retry_queries"] = [
        "IRUNet classification accuracy evaluation"
    ]

    existing_evidence = Evidence(
        evidence_id="TEST-E001",
        source_id="SOURCE-001",
        source_title="Original Evidence",
        passage="IRUNet uses deep learning."
    ).model_dump()

    new_evidence = Evidence(
        evidence_id="TEST-E002",
        source_id="SOURCE-002",
        source_title="Additional Evidence",
        passage="IRUNet achieved 98.21% accuracy."
    ).model_dump()

    state["evidence"] = [existing_evidence]

    # Mock researcher to avoid paid API requests
    async def mock_researcher(retry_state):

        assert retry_state["status"] == "plan_approved"

        tasks = retry_state["research_plan"]["tasks"]

        assert len(tasks) == 1
        assert tasks[0]["tool"] == "paper_search"

        assert tasks[0]["keywords"] == [
            "IRUNet classification accuracy evaluation"
        ]

        return {
            "status": "research_completed",
            "evidence": [
                existing_evidence,
                new_evidence
            ],
            "execution_logs": retry_state["execution_logs"]
        }

    with patch(
        "backend.workflows.retry_research.researcher_agent_node",
        side_effect=mock_researcher
    ):

        result = await retry_research_node(state)

    state.update(result)

    assert state["status"] == "retry_completed"
    print("Retry execution: PASS")

    assert len(state["evidence"]) == 2
    print("Evidence accumulation: PASS")

    assert state["research_plan"] == original_plan
    print("Original research plan preservation: PASS")

    assert len(state["candidate_claims"]) == 1
    print("Original claim preservation: PASS")

    assert state["retry_count"] == 1
    assert state["retry_queries"] == []
    print("Retry state management: PASS")

    # Reject unauthorized retries
    state["approved"] = False
    state["status"] = "retry_prepared"

    result = await retry_research_node(state)

    assert result["status"] == "retry_failed"
    print("Human approval protection: PASS")

    # Reject retries beyond configured limit
    state["approved"] = True
    state["retry_count"] = 3

    result = await retry_research_node(state)

    assert result["status"] == "retry_failed"
    print("Maximum retry protection: PASS")

    print("\nRetry Research integration tests passed!")


if __name__ == "__main__":
    asyncio.run(main())