
import asyncio

from backend.models.state import initialize_state

from backend.models.schemas import (
    ResearchPlan,
    ResearchTask
)

from backend.workflows.human_approval import (
    review_research_plan
)

from backend.agents.researcher_agent import (
    researcher_agent_node
)


async def main():

    state = initialize_state(
        "Investigate retrieval augmented generation."
    )

    state["input_valid"] = True
    state["status"] = "awaiting_approval"

    # Create a sample research plan
    state["research_plan"] = ResearchPlan(
        research_question=state["research_question"],
        objective="Find relevant academic research.",
        tasks=[
            ResearchTask(
                task_id="T001",
                question="What is retrieval augmented generation?",
                keywords=[
                    "retrieval augmented generation"
                ],
                tool="paper_search"
            )
        ],
        requires_approval=True
    )

    # TEST 1: Prevent research before approval
    blocked = await researcher_agent_node(state)

    assert blocked["status"] == "research_blocked"

    print("Approval guardrail: PASS")

    # TEST 2: Approve the research plan
    state.update(
        review_research_plan(
            state,
            decision="approve"
        )
    )

    # Execute actual research through MCP
    state.update(
        await researcher_agent_node(state)
    )

    print("\nStatus:", state["status"])
    print("Current agent:", state["current_agent"])
    print("Papers retrieved:", len(state["papers"]))
    print("Evidence retrieved:", len(state["evidence"]))
    print("Errors:", state["errors"])

    for item in state["evidence"]:

        print("\nSource:", item.source_title)
        print("URL:", item.source_url)
        print("Evidence:", item.passage[:150])

    print("\nExecution logs:")

    for log in state["execution_logs"]:
        print("-", log)

    assert len(state["papers"]) > 0
    assert len(state["evidence"]) > 0

    assert state["status"] in {
        "research_completed",
        "research_partial"
    }

    print("\nResearcher Agent test passed!")


if __name__ == "__main__":
    asyncio.run(main())
