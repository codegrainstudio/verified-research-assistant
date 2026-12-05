import asyncio

from uuid import uuid4
from time import perf_counter

from langgraph.types import Command

from backend.models.state import initialize_state

from backend.models.schemas import (
    ResearchPlan,
    ResearchTask,
    ResearchReport
)

from backend.workflows.research_workflow import (
    build_research_workflow
)

from backend.core.config import MAX_VERIFICATION_RETRIES


async def main():

    start_time = perf_counter()

    workflow = build_research_workflow()

    config = {
        "configurable": {
            "thread_id": str(uuid4())
        },
        "recursion_limit": 50
    }

    # Previously indexed sample.pdf
    document_id = (
        "16d7ee20eccbad6258cc3cef9fe593bf537"
        "a6b32b531d3154e5744d3d075e496"
    )

    question = (
        "What is the proposed IRUNet architecture "
        "and what classification accuracy did it achieve?"
    )

    state = initialize_state(
        question,
        document_id=document_id
    )

    print("Starting real multi-agent research workflow...")
    print("Research question:", question)

    # STEP 1: Guardrails and research planning
    result = await workflow.ainvoke(
        state,
        config=config
    )

    assert result["status"] == "awaiting_approval", result

    plan = ResearchPlan.model_validate(
        result["research_plan"]
    )

    print("\nGENERATED RESEARCH PLAN")
    print("-" * 60)

    print("Objective:", plan.objective)

    for task in plan.tasks:

        print("\nTask:", task.task_id)
        print("Question:", task.question)
        print("Tool:", task.tool)
        print("Keywords:", task.keywords)

    print("\nHuman approval interrupt: PASS")

    # STEP 2: Restrict this test to indexed PDF research
    # This avoids unnecessary paid web searches
    edited_plan = ResearchPlan(
        research_question=question,
        objective=(
            "Verify IRUNet architecture and accuracy "
            "using the indexed research paper."
        ),
        tasks=[

            ResearchTask(
                task_id="T001",
                question=question,
                keywords=[
                    "IRUNet",
                    "architecture",
                    "classification accuracy"
                ],
                tool="pdf_search"
            )

        ],
        requires_approval=True
    )

    print("\nEDITED TEST PLAN")
    print("-" * 60)
    print(edited_plan.model_dump_json(indent=2))

    decision = input(
        "\nApprove research plan? (approve/reject): "
    ).strip().lower()

    if decision not in {"approve", "reject"}:
        print("Invalid decision. Test stopped.")
        return

    # STEP 3: Resume after actual human approval
    print("\nExecuting research workflow...")

    result = await workflow.ainvoke(
        Command(
            resume={
                "decision": decision,
                "edited_plan": edited_plan.model_dump()
            }
        ),
        config=config
    )

    execution_time = perf_counter() - start_time

    # STEP 4: Display workflow results
    print("\nWORKFLOW RESULTS")
    print("=" * 60)

    print("Status:", result["status"])
    print("Approved:", result["approved"])
    print("Current agent:", result["current_agent"])
    print("Retrieved papers:", len(result["papers"]))
    print("Evidence passages:", len(result["evidence"]))
    print("Verified claims:", len(result["verified_claims"]))
    print("Unsupported claims:", len(result["unsupported_claims"]))
    print("Retry count:", result["retry_count"])
    print("LLM tokens:", result["total_tokens"])
    print("Embedding tokens:", result["embedding_tokens"])
    print(
        "Estimated cost:",
        f"${result['estimated_cost']:.8f}"
    )
    print(
        "Execution time:",
        f"{execution_time:.2f} seconds"
    )

    # STEP 5: Display execution logs
    print("\nAGENT EXECUTION LOGS")
    print("-" * 60)

    for log in result["execution_logs"]:
        print("-", log)

    print("\nErrors:", result["errors"])

    if decision == "reject":

        assert result["status"] == "plan_rejected"
        assert not result["evidence"]

        print("\nHuman rejection test passed!")
        return

    assert result["status"] == "report_completed"
    assert result["approved"]
    assert result["evidence"]
    assert result["final_report"]

    assert (
        result["retry_count"]
        <= MAX_VERIFICATION_RETRIES
    )

    # STEP 6: Display final verified report
    report = ResearchReport.model_validate(
        result["final_report"]
    )

    print("\nFINAL RESEARCH REPORT")
    print("=" * 60)

    print("\nTitle:", report.title)

    print("\nVERIFIED FINDINGS")
    print("-" * 60)

    print(report.summary)

    print("\nREFERENCES")
    print("-" * 60)

    for index, item in enumerate(
        report.evidence_references,
        start=1
    ):

        print(
            f"[{index}] {item.source_title} "
            f"| Page: {item.page_number}"
        )

    print("\nLIMITATIONS")
    print("-" * 60)

    for limitation in report.limitations:
        print("-", limitation)

    # STEP 7: Validate final report integrity
    assert report.claims
    assert report.evidence_references

    evidence_ids = {
        item.evidence_id
        for item in report.evidence_references
    }

    for claim in report.claims:

        assert claim.status == "supported"

        assert claim.evidence_ids

        assert set(
            claim.evidence_ids
        ).issubset(evidence_ids)

    snapshot = await workflow.aget_state(config)

    assert not snapshot.next

    print("\nHuman approval: PASS")
    print("PDF research retrieval: PASS")
    print("Claim verification: PASS")
    print("Retry limit protection: PASS")
    print("Citation integrity: PASS")
    print("Final report generation: PASS")
    print("Workflow termination: PASS")

    print("\nReal end-to-end workflow test passed!")


if __name__ == "__main__":
    asyncio.run(main())