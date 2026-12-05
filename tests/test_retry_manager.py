from backend.models.state import initialize_state
from backend.models.schemas import VerifiedClaim
from backend.core.config import MAX_VERIFICATION_RETRIES

from backend.workflows.retry_manager import (
    should_retry,
    prepare_retry_node,
    route_after_verification
)


state = initialize_state("Evaluate IRUNet performance.")

state["approved"] = True
state["status"] = "verification_needs_research"

claim = VerifiedClaim(
    claim_id="C001",
    claim="IRUNet was evaluated on 50 datasets.",
    status="insufficient_evidence",
    evidence_ids=[],
    explanation="Dataset count is unavailable."
)

state["verified_claims"] = [claim.model_dump()]
state["unsupported_claims"] = [claim.model_dump()]


# Test 1: Retry eligibility
assert should_retry(state) is True
assert route_after_verification(state) == "retry"

print("Retry eligibility: PASS")


# Test 2: First retry
state.update(prepare_retry_node(state))

assert state["retry_count"] == 1
assert len(state["retry_queries"]) == 1

first_query = state["retry_queries"][0]

print("\nRetry attempt:", state["retry_count"])
print("Query:", first_query)


# Test 3: Second retry
state["status"] = "verification_needs_research"

state.update(prepare_retry_node(state))

assert state["retry_count"] == 2

second_query = state["retry_queries"][0]

assert first_query != second_query

print("\nRetry attempt:", state["retry_count"])
print("Query:", second_query)

print("Adaptive query generation: PASS")


# Test 4: Maximum retry limit
state["status"] = "verification_needs_research"

assert state["retry_count"] == MAX_VERIFICATION_RETRIES
assert should_retry(state) is False
assert route_after_verification(state) == "writer"

print("\nMaximum retry limit: PASS")


# Test 5: Successful verification
state["status"] = "verification_completed"
state["retry_count"] = 0
state["unsupported_claims"] = []

assert should_retry(state) is False
assert route_after_verification(state) == "writer"

print("Successful verification routing: PASS")


# Test 6: Unapproved research
state["approved"] = False
state["status"] = "verification_needs_research"

assert should_retry(state) is False

print("Human approval protection: PASS")


# Test 7: Verification failure
state["status"] = "verification_failed"

assert route_after_verification(state) == "end"

print("Verification failure routing: PASS")

print("\nAdaptive Retry Manager tests passed!")