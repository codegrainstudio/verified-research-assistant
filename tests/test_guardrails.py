
from backend.core.guardrails import (
    validate_research_input,
    input_guardrail_node
)

from backend.models.state import initialize_state


# Define test cases with expected validation results
test_cases = [
    (
        "Artificial intelligence in medical imaging",
        True
    ),
    (
        "What is retrieval augmented generation?",
        True
    ),
    ("", False),
    ("     ", False),
    ("123456", False),
    ("Find research papers", False),
    ("Explain", False),
    ("a" * 2001, False)
]


passed = 0

for index, (query, expected) in enumerate(
    test_cases,
    start=1
):

    result = validate_research_input(query)

    success = result["valid"] == expected

    if success:
        passed += 1

    print(f"\nTEST {index}")
    print("Input:", query[:80])
    print("Status:", result["status"])
    print("Result:", "PASS" if success else "FAIL")


print("\n" + "-" * 40)

print(
    f"Validation tests passed: "
    f"{passed}/{len(test_cases)}"
)

assert passed == len(test_cases)


# Test integration with the shared agent state
state = initialize_state(
    "Applications of Agentic AI in Healthcare"
)

updated_state = input_guardrail_node(state)

assert updated_state["input_valid"] is True

assert (
    updated_state["status"]
    == "input_validated"
)

print("Shared state integration: PASS")

print("\nInput guardrail test passed!")
