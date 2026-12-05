import asyncio
import importlib

from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from unittest.mock import patch

from langgraph.types import Command

from backend.models.state import initialize_state

from backend.models.schemas import (
    ResearchPlan,
    ResearchTask
)

from backend.workflows.persistent_workflow import (
    open_persistent_workflow
)


workflow_module = importlib.import_module(
    "backend.workflows.research_workflow"
)


def mock_planner(state):

    plan = ResearchPlan(
        research_question=state["research_question"],
        objective="Investigate retrieval augmented generation.",
        tasks=[

            ResearchTask(
                task_id="T001",
                question="How does RAG improve factual accuracy?",
                keywords=["RAG", "factual accuracy"],
                tool="paper_search"
            )

        ],
        requires_approval=True
    )

    return {
        "research_plan": plan,
        "status": "awaiting_approval",
        "current_agent": "planner",
        "approved": False
    }


async def main():

    thread_id = str(uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        },
        "recursion_limit": 50
    }

    question = (
        "How does retrieval augmented generation "
        "improve factual accuracy?"
    )

    # Use an isolated temporary test database
    with TemporaryDirectory() as directory:

        database_path = (
            Path(directory) / "test_checkpoints.sqlite3"
        )

        with patch.object(
            workflow_module,
            "planner_agent_node",
            new=mock_planner
        ):

            # SESSION 1: Start workflow and pause for approval
            print("SESSION 1")
            print("-" * 50)

            async with open_persistent_workflow(
                database_path
            ) as workflow:

                result = await workflow.ainvoke(
                    initialize_state(question),
                    config=config
                )

                assert result["status"] == "awaiting_approval"
                assert "__interrupt__" in result

                print("Workflow started: PASS")
                print("Human approval interrupt: PASS")

            # Database connection is now closed
            assert database_path.exists()

            print("SQLite database created: PASS")
            print("Database connection closed: PASS")

            # SESSION 2: Reopen the saved workflow
            print("\nSESSION 2")
            print("-" * 50)

            async with open_persistent_workflow(
                database_path
            ) as workflow:

                snapshot = await workflow.aget_state(
                    config
                )

                assert (
                    snapshot.values["research_question"]
                    == question
                )

                assert (
                    snapshot.values["status"]
                    == "awaiting_approval"
                )

                assert "human_approval" in snapshot.next

                restored_plan = ResearchPlan.model_validate(
                    snapshot.values["research_plan"]
                )

                assert len(restored_plan.tasks) == 1

                print("Workflow state restored: PASS")
                print("Research plan restored: PASS")
                print("Pending approval restored: PASS")

                # Ensure another session cannot see this state
                other_config = {
                    "configurable": {
                        "thread_id": str(uuid4())
                    }
                }

                other_snapshot = await workflow.aget_state(
                    other_config
                )

                assert not other_snapshot.values

                print("Thread isolation: PASS")

                # Reject to test resumption without API charges
                result = await workflow.ainvoke(
                    Command(
                        resume={
                            "decision": "reject"
                        }
                    ),
                    config=config
                )

                assert result["status"] == "plan_rejected"

                assert result["approved"] is False

                assert not result["evidence"]

                print("Workflow resumption: PASS")
                print("Human rejection: PASS")

            # SESSION 3: Verify final state persistence
            print("\nSESSION 3")
            print("-" * 50)

            async with open_persistent_workflow(
                database_path
            ) as workflow:

                snapshot = await workflow.aget_state(
                    config
                )

                assert (
                    snapshot.values["status"]
                    == "plan_rejected"
                )

                assert not snapshot.next

                print("Final state persistence: PASS")
                print("Workflow termination: PASS")

        print("\nSQLite persistent workflow tests passed!")


if __name__ == "__main__":
    asyncio.run(main())