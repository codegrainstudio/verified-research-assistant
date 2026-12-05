
from backend.models.state import initialize_state

from backend.models.schemas import (
    ResearchPlan,
    ResearchTask
)

from backend.workflows.human_approval import (
    review_research_plan
)


# Create simulated research state
state = initialize_state(
    "Investigate retrieval augmented generation."
)

state["input_valid"] = True
state["status"] = "awaiting_approval"

state["research_plan"] = ResearchPlan(
    research_question=state["research_question"],
    objective="Investigate RAG applications.",
    tasks=[
        ResearchTask(
            task_id="T001",
            question="What are the applications of RAG?",
            keywords=["RAG", "applications"],
            tool="paper_search"
        )
    ],
    requires_approval=True
)


# TEST 1: Approve research plan
approved = review_research_plan(
    state,
    decision="approve"
)

assert approved["approved"] is True
assert approved["status"] == "plan_approved"

print("Plan approval: PASS")


# TEST 2: Reject research plan
rejected = review_research_plan(
    state,
    decision="reject"
)

assert rejected["approved"] is False
assert rejected["status"] == "plan_rejected"

print("Plan rejection: PASS")


# TEST 3: Edit and approve research plan
edited_plan = state["research_plan"].model_copy(
    update={
        "objective": "Investigate RAG in healthcare."
    }
)

edited = review_research_plan(
    state,
    decision="approve",
    edited_plan=edited_plan
)

assert edited["approved"] is True

assert (
    edited["research_plan"].objective
    == "Investigate RAG in healthcare."
)

print("Plan editing and approval: PASS")


# TEST 4: Reject invalid decision
try:

    review_research_plan(
        state,
        decision="unknown"
    )

except ValueError:

    print("Invalid decision handling: PASS")

else:

    raise AssertionError("Invalid decision accepted.")


print("\nHuman approval tests passed!")
