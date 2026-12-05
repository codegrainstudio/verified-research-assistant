from backend.workflows.research_workflow import (
    research_workflow
)


graph = research_workflow.get_graph()

expected_nodes = {
    "guardrails",
    "planner",
    "human_approval",
    "researcher",
    "verifier",
    "retry_manager",
    "retry_research",
    "writer"
}

actual_nodes = set(graph.nodes.keys())

assert expected_nodes.issubset(actual_nodes)

print("LangGraph compilation: PASS")

print("\nRegistered workflow nodes:")
print("-" * 50)

for node in graph.nodes:
    print("-", node)

print("\nTotal application nodes:", len(expected_nodes))
print("Total graph nodes:", len(actual_nodes))

print("\nWORKFLOW GRAPH")
print("-" * 50)

print(graph.draw_mermaid())

# Verify essential workflow connections
edges = {
    (edge.source, edge.target)
    for edge in graph.edges
}

assert ("__start__", "guardrails") in edges
assert ("planner", "human_approval") in edges
assert ("human_approval", "researcher") in edges
assert ("researcher", "verifier") in edges
assert ("verifier", "retry_manager") in edges
assert ("retry_manager", "retry_research") in edges
assert ("retry_research", "verifier") in edges
assert ("verifier", "writer") in edges
assert ("writer", "__end__") in edges

print("\nNode registration: PASS")
print("Workflow connections: PASS")
print("Adaptive retry loop: PASS")
print("Human approval integration: PASS")

print("\nLangGraph workflow structure test passed!")