
from backend.models.state import AgentState
from backend.models.schemas import ResearchPlan


def review_research_plan(
    state: AgentState,
    decision: str,
    edited_plan: ResearchPlan | None = None
) -> dict:
    """
    Approve, edit or reject a generated research plan.
    """

    # Ensure the workflow is waiting for human approval
    if state["status"] != "awaiting_approval":
        raise ValueError("No research plan awaiting approval.")

    # Validate the human decision
    decision = decision.strip().lower()

    if decision not in {"approve", "reject"}:
        raise ValueError("Invalid approval decision.")

    logs = state["execution_logs"].copy()

    # Handle research plan rejection
    if decision == "reject":

        logs.append("Human Review: Research plan rejected.")

        return {
            "approved": False,
            "status": "plan_rejected",
            "current_agent": "human_review",
            "execution_logs": logs
        }

    # Use the edited plan if provided
    plan = (
        edited_plan
        if edited_plan is not None
        else state["research_plan"]
    )

    if plan is None:
        raise ValueError("Research plan is missing.")
    
    # Normalize dictionary or Pydantic object
    plan = ResearchPlan.model_validate(plan)

    # Validate the research objective
    if not plan.objective.strip():
        raise ValueError("Research objective cannot be empty.")

    # Preserve the original research question
    if plan.research_question != state["research_question"]:
        raise ValueError("Research question cannot be changed.")

    # Enforce research task limits
    if not 1 <= len(plan.tasks) <= 4:
        raise ValueError("Invalid number of research tasks.")

    validated_tasks = []
    seen_tasks = set()

    for task in plan.tasks:

        if not task.question.strip():
            raise ValueError("Research task cannot be empty.")

        keywords = list(dict.fromkeys(
            keyword.strip()
            for keyword in task.keywords
            if keyword.strip()
        ))

        if not 1 <= len(keywords) <= 5:
            raise ValueError("Invalid number of keywords.")

        # Prevent PDF search without an available document
        if (
            task.tool == "pdf_search"
            and not state.get("document_id")
        ):
            raise ValueError("No indexed PDF available.")

        # Prevent duplicate research tasks
        task_key = (
            task.question.strip().casefold(),
            task.tool
        )

        if task_key in seen_tasks:
            raise ValueError("Duplicate research task.")

        seen_tasks.add(task_key)

        # Assign controlled identifiers
        validated_tasks.append(
            task.model_copy(
                update={
                    "task_id": (
                        f"T{len(validated_tasks) + 1:03d}"
                    ),
                    "keywords": keywords
                }
            )
        )

    # Preserve the validated research plan
    approved_plan = plan.model_copy(
        update={
            "tasks": validated_tasks,
            "requires_approval": True
        },
        deep=True
    )

    if edited_plan is not None:
        logs.append("Human Review: Research plan edited.")

    logs.append("Human Review: Research plan approved.")

    return {
        "research_plan": approved_plan,
        "approved": True,
        "status": "plan_approved",
        "current_agent": "human_review",
        "execution_logs": logs
    }
