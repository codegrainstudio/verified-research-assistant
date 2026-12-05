from backend.models.state import initialize_state

from backend.models.schemas import Evidence, VerifiedClaim

from backend.agents.verifier_agent import (
    select_verification_evidence,
    MAX_EVIDENCE
)


state = initialize_state(
    "Evaluate IRUNet performance."
)

# Simulate 25 previously retrieved evidence passages
state["evidence"] = [

    Evidence(
        evidence_id=f"OLD-{index:03d}",
        source_id=f"SOURCE-{index:03d}",
        source_title="Original Evidence",
        passage=f"Research passage number {index}."
    )

    for index in range(25)

]

# Previously cited evidence
state["verified_claims"] = [

    VerifiedClaim(
        claim_id="C001",
        claim="IRUNet uses deep learning.",
        status="supported",
        evidence_ids=["OLD-024"],
        explanation="Supported by existing evidence."
    )

]

# Newly retrieved evidence after a retry
new_evidence = Evidence(
    evidence_id="NEW-001",
    source_id="NEW-SOURCE",
    source_title="Additional Research Evidence",
    passage="IRUNet achieved an accuracy of 98.21%."
)

# Use dictionary format to test mixed state compatibility
state["evidence"].append(
    new_evidence.model_dump()
)

state["retry_count"] = 1
state["retry_evidence_ids"] = ["NEW-001"]

selected = select_verification_evidence(state)

selected_ids = [
    item.evidence_id
    for item in selected
]

assert len(selected) == MAX_EVIDENCE

print("Maximum evidence limit: PASS")

assert selected_ids[0] == "NEW-001"

print("New evidence prioritization: PASS")

assert "OLD-024" in selected_ids

print("Previously cited evidence preservation: PASS")

assert len(selected_ids) == len(set(selected_ids))

print("Evidence uniqueness: PASS")

assert all(
    isinstance(item, Evidence)
    for item in selected
)

print("Pydantic and dictionary compatibility: PASS")

assert len(state["evidence"]) == 26

print("Original evidence preservation: PASS")

print("\nEvidence prioritization tests passed!")