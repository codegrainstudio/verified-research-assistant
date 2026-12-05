from backend.models.state import initialize_state

from backend.models.schemas import Evidence, VerifiedClaim

from backend.agents.writer_agent import writer_agent_node


state = initialize_state(
    "What is the architecture and accuracy of IRUNet?"
)

state["approved"] = True
state["status"] = "verification_needs_research"

# Synthetic test evidence
state["evidence"] = [

    Evidence(
        evidence_id="TEST-E001",
        source_id="TEST-SOURCE-001",
        source_title="IRUNet Test Evidence",
        passage=(
            "IRUNet combines InceptionResNetV2 and UNet. "
            "The model achieved an accuracy of 98.21%."
        ),
        page_number=23
    ).model_dump()

]

# Simulate Verifier Agent results
state["verified_claims"] = [

    VerifiedClaim(
        claim_id="C001",
        claim="IRUNet combines InceptionResNetV2 and UNet.",
        status="supported",
        evidence_ids=["TEST-E001"],
        explanation="Directly supported by evidence."
    ).model_dump(),

    VerifiedClaim(
        claim_id="C002",
        claim="IRUNet achieved an accuracy of 98.21%.",
        status="supported",
        evidence_ids=["TEST-E001"],
        explanation="The accuracy is explicitly stated."
    ).model_dump(),

    VerifiedClaim(
        claim_id="C003",
        claim="IRUNet was evaluated on 50 datasets.",
        status="insufficient_evidence",
        evidence_ids=[],
        explanation="Dataset count is not available."
    ).model_dump()

]

state.update(writer_agent_node(state))

assert state["status"] == "report_completed", state["errors"]

report = state["final_report"]

print("Status:", state["status"])
print("Current agent:", state["current_agent"])

print("\nREPORT TITLE")
print("-" * 50)
print(report["title"])

print("\nVERIFIED FINDINGS")
print("-" * 50)
print(report["summary"])

print("\nEVIDENCE REFERENCES")
print("-" * 50)

for index, evidence in enumerate(
    report["evidence_references"], start=1
):

    print(
        f"[{index}] {evidence['source_title']} "
        f"| Page: {evidence['page_number']}"
    )

print("\nLIMITATIONS")
print("-" * 50)

for limitation in report["limitations"]:
    print("-", limitation)

print("\nSupported claims:", len(report["claims"]))
print("Evidence references:", len(report["evidence_references"]))
print("Total tokens:", state["total_tokens"])
print("Estimated cost:", state["estimated_cost"])
print("Errors:", state["errors"])

assert len(report["claims"]) == 2
assert len(report["evidence_references"]) == 1
assert len(report["limitations"]) == 1

assert "50 datasets" not in report["summary"]
assert "[1]" in report["summary"]

print("\nWriter Agent test passed!")