
from backend.models.state import initialize_state
from backend.models.schemas import Evidence

from backend.agents.verifier_agent import (
    verifier_agent_node
)


# Create controlled test evidence
state = initialize_state(
    "Evaluate IRUNet classification performance."
)

state["input_valid"] = True
state["approved"] = True
state["status"] = "research_completed"


# Simulated evidence with known factual content
state["evidence"] = [
    Evidence(
        evidence_id="TEST-E001",
        source_id="TEST-PAPER-001",
        source_title="Simulated Research Evidence",
        passage=(
            "IRUNet combines InceptionResNetV2 "
            "with a UNet architecture. "
            "The model achieved an accuracy of 98.21% "
            "on the evaluated dataset. "
            "Temporal sequences were not explicitly modeled."
        ),
        source_url=None,
        page_number=23
    )
]


# Test supported, contradicted and unsupported claims
state["candidate_claims"] = [
    "IRUNet combines InceptionResNetV2 with UNet.",
    "IRUNet achieved 100% accuracy.",
    "IRUNet was evaluated on 50 different datasets."
]


state.update(
    verifier_agent_node(state)
)

print("Status:", state["status"])
print("Current agent:", state["current_agent"])

print(
    "Total verified claims:",
    len(state["verified_claims"])
)


for claim in state["verified_claims"]:

    print("\nClaim ID:", claim.claim_id)
    print("Claim:", claim.claim)
    print("Verification status:", claim.status)
    print("Evidence IDs:", claim.evidence_ids)
    print("Explanation:", claim.explanation)
    print("Suggested correction:", claim.corrected_claim)

    for reference in claim.supporting_quotes:
        print("Evidence quote:", reference["quote"])


print(
    "\nUnsupported claims:",
    len(state["unsupported_claims"])
)

print("Total tokens:", state["total_tokens"])

print(
    "Estimated cost: $",
    format(state["estimated_cost"], ".8f")
)

print("Errors:", state["errors"])


# Verify expected outcomes
assert len(state["verified_claims"]) == 3

assert (
    state["verified_claims"][0].status
    == "supported"
)

assert (
    state["verified_claims"][1].status
    == "contradicted"
)

assert (
    state["verified_claims"][2].status
    == "insufficient_evidence"
)

assert len(state["unsupported_claims"]) == 2

assert (
    state["status"]
    == "verification_needs_research"
)

print("\nVerifier Agent test passed!")
