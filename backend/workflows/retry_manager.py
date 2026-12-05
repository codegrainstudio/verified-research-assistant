from backend.core.config import MAX_VERIFICATION_RETRIES
from backend.models.state import AgentState
from backend.models.schemas import VerifiedClaim


def should_retry(state: AgentState) -> bool:
    """
    Decide whether additional research is required.
    """

    if not state.get("approved"):
        return False

    if state.get("status") != "verification_needs_research":
        return False

    if state.get("retry_count", 0) >= MAX_VERIFICATION_RETRIES:
        return False

    return bool(state.get("unsupported_claims"))


def prepare_retry_node(state: AgentState) -> dict:
    """
    Prepare targeted research queries for unsupported claims.
    """

    logs = list(state.get("execution_logs", []))

    if not should_retry(state):

        return {
            "status": "retry_skipped",
            "execution_logs": logs + [
                "Retry Manager: No additional retry permitted."
            ]
        }

    retry_count = state.get("retry_count", 0) + 1

    claims = [
        VerifiedClaim.model_validate(claim)
        for claim in state.get("verified_claims", [])
    ]

    retry_queries = []

    for claim in claims:

        if claim.status == "supported":
            continue

        # Search for evidence about the claim,
        # without assuming that the claim is true.
        query = f"{claim.claim.rstrip('.')} research evidence"

        if retry_count == 2:
            query = (
                f"{claim.claim.rstrip('.')} "
                "evaluation methodology empirical findings"
            )

        if query not in retry_queries:
            retry_queries.append(query)

    logs.append(
        f"Retry Manager: Attempt {retry_count}/"
        f"{MAX_VERIFICATION_RETRIES}"
    )

    logs.append(
        f"Retry Manager: Prepared "
        f"{len(retry_queries)} targeted queries."
    )

    return {
        "current_agent": "retry_manager",
        "retry_count": retry_count,
        "retry_queries": retry_queries,
        "status": "retry_prepared",
        "execution_logs": logs
    }


def route_after_verification(state: AgentState) -> str:
    """
    Route the workflow after claim verification.
    """

    if state.get("status") == "verification_failed":
        return "end"

    if should_retry(state):
        return "retry"

    return "writer"