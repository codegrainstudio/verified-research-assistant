
from backend.models.state import initialize_state

from backend.core.guardrails import (
    input_guardrail_node
)

from backend.agents.planner_agent import (
    planner_agent_node
)


# Initialize shared agent state
state = initialize_state(
    "How does retrieval augmented generation "
    "improve healthcare applications?"
)

# Execute input validation
state.update(
    input_guardrail_node(state)
)

# Execute the Planner Agent
state.update(
    planner_agent_node(state)
)

print("Status:", state["status"])
print("Current agent:", state["current_agent"])


# Display the generated research plan
plan = state["research_plan"]

if plan is not None:

    print("\nResearch objective:")
    print(plan.objective)

    print("\nTotal tasks:", len(plan.tasks))

    for task in plan.tasks:

        print("\nTask ID:", task.task_id)
        print("Question:", task.question)
        print("Keywords:", task.keywords)
        print("Selected tool:", task.tool)

    print(
        "\nHuman approval required:",
        plan.requires_approval
    )


print("\nApproved:", state["approved"])
print("Total tokens:", state["total_tokens"])

print(
    "Estimated cost: $",
    format(state["estimated_cost"], ".8f")
)

print("Errors:", state["errors"])

# Verify the Planner Agent behavior
assert state["status"] == "awaiting_approval"

assert plan is not None

assert 1 <= len(plan.tasks) <= 4

assert plan.requires_approval is True

assert state["approved"] is False

print("\nPlanner Agent test passed!")
