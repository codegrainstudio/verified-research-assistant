from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

from backend.models.state import AgentState

from backend.core.guardrails import input_guardrail_node

from backend.agents.planner_agent import planner_agent_node
from backend.agents.researcher_agent import researcher_agent_node
from backend.agents.verifier_agent import verifier_agent_node
from backend.agents.writer_agent import writer_agent_node
from backend.models.schemas import ResearchPlan

from backend.workflows.checkpoint_service import (
    create_checkpoint_serializer
)
from backend.workflows.human_approval import review_research_plan

from backend.workflows.retry_manager import (
    prepare_retry_node,
    route_after_verification
)

from backend.workflows.retry_research import retry_research_node


def human_approval_node(state: AgentState) -> dict:
    """
    Pause the workflow until the user reviews the research plan.
    """

    decision = interrupt({
        "type": "research_plan_approval",
        "message": "Review and approve the research plan.",
        "research_plan": ResearchPlan.model_validate(
    state["research_plan"]
).model_dump(mode="json"),
        "allowed_decisions": ["approve", "reject"]
    })

    # Validate human response
    if not isinstance(decision, dict):

        return {
            "approved": False,
            "status": "approval_invalid",
            "errors": state.get("errors", []) + [
                "Invalid approval response."
            ]
        }

    try:

        return review_research_plan(
            state=state,
            decision=decision.get("decision"),
            edited_plan=decision.get("edited_plan")
        )

    except Exception as error:

        return {
            "approved": False,
            "status": "approval_invalid",
            "errors": state.get("errors", []) + [
                f"Human Approval: {type(error).__name__}"
            ]
        }


def route_after_guardrails(state: AgentState) -> str:

    if state.get("input_valid"):
        return "planner"

    return "end"


def route_after_planner(state: AgentState) -> str:

    if state.get("status") == "awaiting_approval":
        return "human_approval"

    return "end"


def route_after_approval(state: AgentState) -> str:

    if (
        state.get("approved")
        and state.get("status") == "plan_approved"
    ):
        return "researcher"

    return "end"


def route_after_research(state: AgentState) -> str:

    if not state.get("approved"):
        return "end"

    if state.get("status") in {
        "research_completed",
        "research_partial",
        "research_no_evidence",
        "no_evidence"
    }:
        return "verifier"

    return "end"


def route_after_retry_preparation(state: AgentState) -> str:

    if state.get("status") == "retry_prepared":
        return "retry_research"

    return "writer"


def route_after_retry_research(state: AgentState) -> str:

    if state.get("status") == "retry_completed":
        return "verifier"

    # Preserve previously verified findings on retry failure
    return "writer"


def build_research_workflow(checkpointer=None):
    """
    Build and compile the multi-agent research workflow.
    """

    workflow = StateGraph(AgentState)

    # Register workflow nodes
    workflow.add_node("guardrails", input_guardrail_node)
    workflow.add_node("planner", planner_agent_node)
    workflow.add_node("human_approval", human_approval_node)
    workflow.add_node("researcher", researcher_agent_node)
    workflow.add_node("verifier", verifier_agent_node)
    workflow.add_node("retry_manager", prepare_retry_node)
    workflow.add_node("retry_research", retry_research_node)
    workflow.add_node("writer", writer_agent_node)

    # Entry point
    workflow.add_edge(START, "guardrails")

    # Input validation routing
    workflow.add_conditional_edges(
        "guardrails",
        route_after_guardrails,
        {
            "planner": "planner",
            "end": END
        }
    )

    # Research planning routing
    workflow.add_conditional_edges(
        "planner",
        route_after_planner,
        {
            "human_approval": "human_approval",
            "end": END
        }
    )

    # Human-in-the-loop routing
    workflow.add_conditional_edges(
        "human_approval",
        route_after_approval,
        {
            "researcher": "researcher",
            "end": END
        }
    )

    # Research completion routing
    workflow.add_conditional_edges(
        "researcher",
        route_after_research,
        {
            "verifier": "verifier",
            "end": END
        }
    )

    # Verification and adaptive retry routing
    workflow.add_conditional_edges(
        "verifier",
        route_after_verification,
        {
            "retry": "retry_manager",
            "writer": "writer",
            "end": END
        }
    )

    workflow.add_conditional_edges(
        "retry_manager",
        route_after_retry_preparation,
        {
            "retry_research": "retry_research",
            "writer": "writer"
        }
    )

    # Re-verification after additional research
    workflow.add_conditional_edges(
        "retry_research",
        route_after_retry_research,
        {
            "verifier": "verifier",
            "writer": "writer"
        }
    )

    # Final report
    workflow.add_edge("writer", END)

    # In-memory checkpointing for human approval
    if checkpointer is None:

     checkpointer = InMemorySaver(
        serde=create_checkpoint_serializer()
    )

    return workflow.compile(
        checkpointer=checkpointer
    )


# Compiled research workflow
research_workflow = build_research_workflow()