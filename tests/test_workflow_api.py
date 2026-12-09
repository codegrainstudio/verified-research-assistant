from types import SimpleNamespace
from uuid import uuid4
from contextlib import asynccontextmanager
from unittest.mock import patch

from fastapi.testclient import TestClient

from langgraph.types import Command

from backend.api.app import app


# Simulate persistent research sessions
sessions = {}


class MockWorkflow:

    async def ainvoke(
        self,
        input_data,
        config
    ):

        thread_id = config["configurable"]["thread_id"]

        # Simulate initial planning
        if isinstance(input_data, dict):

            state = dict(input_data)

            state.update({

                "input_valid": True,

                "approved": False,

                "status": "awaiting_approval",

                "current_agent": "planner"

            })

            sessions[thread_id] = SimpleNamespace(

                values=state,

                next=("human_approval",)

            )

        # Simulate human approval or rejection
        elif isinstance(input_data, Command):

            state = dict(
                sessions[thread_id].values
            )

            decision = input_data.resume["decision"]

            if decision == "approve":

                state.update({

                    "approved": True,

                    "status": "completed",

                    "current_agent": "writer"

                })

            else:

                state.update({

                    "approved": False,

                    "status": "plan_rejected",

                    "current_agent": "human_review"

                })

            sessions[thread_id] = SimpleNamespace(

                values=state,

                next=()

            )

        return sessions[thread_id].values


    async def aget_state(self, config):

        thread_id = config["configurable"]["thread_id"]

        return sessions.get(

            thread_id,

            SimpleNamespace(
                values={},
                next=()
            )

        )


@asynccontextmanager
async def mock_persistent_workflow():

    yield MockWorkflow()


with (

    patch(

        "backend.api.workflow_routes.open_persistent_workflow",

        mock_persistent_workflow

    ),

    patch(

        "backend.api.workflow_routes.review_research_plan"

    ) as mock_review,

    TestClient(app) as client

):

    # STEP 1: Start research
    response = client.post(

        "/api/v1/workflow/start",

        json={
            "question": "Explain multi-agent collaboration."
        }

    )

    assert response.status_code == 200

    data = response.json()

    thread_id = data["thread_id"]

    assert data["awaiting_approval"] is True

    assert data["state"]["approved"] is False

    print("Research session creation: PASS")

    print("Human approval waiting: PASS")


    # STEP 2: Retrieve existing session
    response = client.get(

        f"/api/v1/workflow/{thread_id}"

    )

    assert response.status_code == 200

    assert response.json()["thread_id"] == thread_id

    print("Session retrieval: PASS")


    # STEP 3: Approve research
    response = client.post(

        f"/api/v1/workflow/{thread_id}/approve",

        json={}

    )

    assert response.status_code == 200

    assert response.json()["state"]["approved"] is True

    assert response.json()["awaiting_approval"] is False

    mock_review.assert_called_once()

    print("Human approval endpoint: PASS")


    # STEP 4: Reject repeated approval
    response = client.post(

        f"/api/v1/workflow/{thread_id}/approve",

        json={}

    )

    assert response.status_code == 409

    print("Duplicate approval protection: PASS")


    # STEP 5: Create and reject another session
    response = client.post(

        "/api/v1/workflow/start",

        json={
            "question": "Explain retrieval augmented generation."
        }

    )

    rejected_id = response.json()["thread_id"]

    assert rejected_id != thread_id

    response = client.post(

        f"/api/v1/workflow/{rejected_id}/reject"

    )

    assert response.status_code == 200

    assert response.json()["status"] == "plan_rejected"

    assert response.json()["state"]["approved"] is False

    print("Human rejection endpoint: PASS")

    print("Session isolation: PASS")


    # STEP 6: Missing session protection
    response = client.get(

        f"/api/v1/workflow/{uuid4()}"

    )

    assert response.status_code == 404

    print("Missing session protection: PASS")


    # STEP 7: Invalid question protection
    response = client.post(

        "/api/v1/workflow/start",

        json={"question": ""}

    )

    assert response.status_code == 422

    print("Invalid input protection: PASS")


print("\nWorkflow API integration tests passed!")