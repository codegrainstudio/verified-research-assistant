
from backend.models.schemas import ResearchTask

from backend.services.llm_service import (
    generate_structured_response
)

from backend.services.cost_service import (
    calculate_cost
)


# Define the research planning instructions
system_prompt = """
You are a research planning assistant.

Generate one focused academic research task.

Use task ID T001.

Provide relevant research keywords.

Select paper_search as the research tool.
"""


# Generate structured output
result = generate_structured_response(
    prompt=(
        "Investigate retrieval augmented generation "
        "in healthcare applications."
    ),
    system_prompt=system_prompt,
    schema=ResearchTask
)


# Retrieve the validated research task
task = result["parsed"]

print("Model:", result["model"])

print(
    "Output type:",
    type(task).__name__
)

print("\nStructured research task:")

print(
    task.model_dump_json(indent=2)
)


# Calculate the estimated API usage cost
cost = calculate_cost(
    model=result["model"],
    input_tokens=result["input_tokens"],
    output_tokens=result["output_tokens"]
)

print("\nTotal tokens:", result["total_tokens"])

print(
    "Estimated cost: $",
    format(cost, ".8f")
)


# Verify structured output
assert isinstance(task, ResearchTask)

assert task.task_id == "T001"

assert task.tool == "paper_search"

assert len(task.keywords) > 0

print("\nStructured LLM test passed!")
