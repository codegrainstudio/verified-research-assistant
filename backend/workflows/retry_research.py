from backend.core.config import MAX_VERIFICATION_RETRIES

from backend.models.state import AgentState

from backend.models.schemas import (
    ResearchPlan,
    ResearchTask,
    Evidence
)

from backend.agents.researcher_agent import researcher_agent_node


async def retry_research_node(state: AgentState) -> dict:
    """
    Execute targeted research for unresolved claims.
    Preserve the original human-approved research plan.
    """

    logs = list(state.get("execution_logs", []))
    errors = list(state.get("errors", []))

    retry_count = state.get("retry_count", 0)

    # Enforce human approval and retry limits
    if (
        not state.get("approved")
        or state.get("status") != "retry_prepared"
        or not 1 <= retry_count <= MAX_VERIFICATION_RETRIES
    ):

        return {
            "current_agent": "researcher",
            "status": "retry_failed",
            "errors": errors + ["Retry is not authorized."],
            "execution_logs": logs
        }

    try:

        # Normalize original research plan
        original_plan = ResearchPlan.model_validate(
            state["research_plan"]
        )

        # Restrict retries to tools in the approved plan
        approved_tools = list(dict.fromkeys(
            task.tool for task in original_plan.tasks
        ))

        if not approved_tools:
            raise ValueError("No approved research tools.")

        # Select an alternative approved tool when available
        selected_tool = approved_tools[
            (retry_count - 1) % len(approved_tools)
        ]

        # Limit additional queries to control API costs
        queries = list(dict.fromkeys(
            state.get("retry_queries", [])
        ))[:3]

        if not queries:

            return {
                "current_agent": "researcher",
                "status": "retry_completed",
                "retry_queries": [],
                "retry_evidence_ids": [],
                "execution_logs": logs + [
                    "Retry Research: No additional queries."
                ]
            }

        # Create targeted research tasks
        retry_tasks = [

            ResearchTask(
                task_id=f"R{retry_count}-T{index:03d}",
                question=query,
                keywords=[query],
                tool=selected_tool
            )

            for index, query in enumerate(
                queries, start=1
            )

        ]

        # Create a temporary research plan
        retry_plan = original_plan.model_copy(
            update={"tasks": retry_tasks}
        )

        logs.append(
            f"Retry Research: Attempt {retry_count} "
            f"using {selected_tool}."
        )

        logs.append(
            f"Retry Research: Executing "
            f"{len(retry_tasks)} targeted tasks."
        )

        # Reuse the existing Researcher Agent
        temporary_state = {
            **state,
            "research_plan": retry_plan.model_dump(),
            "status": "plan_approved",
            "execution_logs": logs
        }

        # Normalize existing evidence identifiers
        previous_evidence_ids = {
            Evidence.model_validate(item).evidence_id
            for item in state.get("evidence", [])
        }

        # Execute additional research
        result = await researcher_agent_node(
            temporary_state
        )

        # Retrieve updated evidence collection
        current_evidence = result.get(
            "evidence",
            state.get("evidence", [])
        )

        # Identify newly retrieved evidence
        new_evidence_ids = []

        for item in current_evidence:

            passage = Evidence.model_validate(item)

            if (
                passage.evidence_id not in previous_evidence_ids
                and passage.evidence_id not in new_evidence_ids
            ):

                new_evidence_ids.append(
                    passage.evidence_id
                )

        new_evidence_count = len(new_evidence_ids)

        updated_logs = list(
            result.get("execution_logs", logs)
        )

        updated_logs.append(
            f"Retry Research: Retrieved "
            f"{new_evidence_count} new evidence passages."
        )

        return {
            **result,

            # Keep original approved plan unchanged
            "research_plan": state["research_plan"],

            # Preserve original claims for re-verification
            "candidate_claims": state.get(
                "candidate_claims", []
            ),

            "retry_count": retry_count,

            # Clear completed retry queries
            "retry_queries": [],

            # Prioritize new evidence during verification
            "retry_evidence_ids": new_evidence_ids,

            # Determine retry execution status
            "status": (
                "retry_completed"
                if result.get("status") in {
                    "research_completed",
                    "research_partial",
                    "research_no_evidence",
                    "no_evidence"
                }
                else "retry_failed"
            ),

            "execution_logs": updated_logs
        }

    except Exception as error:

        return {
            "current_agent": "researcher",
            "status": "retry_failed",
            "retry_evidence_ids": [],
            "errors": errors + [
                f"Retry Research: {type(error).__name__}"
            ],
            "execution_logs": logs
        }