from time import perf_counter

from backend.models.slr_schemas import (
    SLRProtocol,
    SLRReviewDecision
)

from backend.services.slr_pipeline_service import (
    prepare_slr_review,
    complete_slr_review
)


def main():

    start_time = perf_counter()

    # STEP 1: Define the real research protocol
    protocol = SLRProtocol(

        research_question=(

            "What methods are used to improve factual "
            "accuracy in retrieval augmented generation?"

        ),

        search_query=(

            "Retrieval augmented generation factual accuracy"

        ),

        year_from=2023,

        year_to=2026,

        require_abstract=True,

        inclusion_criteria=[

            "Research related to retrieval augmented generation.",

            "Studies investigating accuracy, factuality or grounding."

        ],

        exclusion_criteria=[

            "Research unrelated to RAG.",

            "Studies outside the selected publication period."

        ]

    )

    print("Starting real SLR workflow...")

    print("Research question:", protocol.research_question)

    # STEP 2: Retrieve a small collection to control API costs
    prepared = prepare_slr_review(

        protocol,

        limit=5,

        sources=["arXiv", "OpenAlex"]

    )

    print("\nStatus:", prepared["status"])

    print("Retrieved papers:", prepared["total_papers"])

    print("Errors:", prepared["errors"])

    assert prepared["status"] == "awaiting_human_review"

    # STEP 3: Display preliminary screening results
    screening = prepared["screening"]

    print("\nPRELIMINARY SCREENING")
    print("=" * 60)

    print("Identified:", screening.total_identified)

    print("Eligible:", screening.eligible)

    print("Excluded:", screening.excluded)

    print("Manual review:", screening.manual_review)

    human_decisions = []

    # STEP 4: Collect actual human review decisions
    for record in prepared["review_records"]:

        paper = record["paper"]

        print("\n" + "=" * 60)

        print("Record ID:", record["record_id"])

        print("Title:", paper["title"])

        print("Year:", paper["year"])

        print("Abstract:", paper.get("abstract") or "Unavailable")

        print("AI recommendation:", record["status"])

        for reason in record["reasons"]:

            print("-", reason)

        # Require a valid inclusion or exclusion decision
        while True:

            decision = input(

                "\nDecision (include/exclude): "

            ).strip().lower()

            if decision in {"include", "exclude"}:

                break

            print("Invalid decision. Try again.")

        # Require a documented human reason
        while True:

            reason = input(
                "Reason: "
            ).strip()

            if reason:

                break

            print("A reason is required.")

        human_decisions.append(

            SLRReviewDecision(

                record_id=record["record_id"],

                decision=decision,

                reason=reason

            )

        )

    print("\nHuman screening review completed.")

    # STEP 5: Run extraction, comparison and synthesis
    print("Generating complete literature review...")

    result = complete_slr_review(

        prepared,

        human_decisions

    )

    report = result["report"]

    flow = report.flow

    matrix = result["matrix"]

    execution_time = (
        perf_counter() - start_time
    )

    # STEP 6: Display final workflow statistics
    print("\nFINAL SLR RESULTS")
    print("=" * 60)

    print("Status:", result["status"])

    print("Records identified:", flow.records_identified)

    print("Duplicates removed:", flow.duplicates_removed)

    print("Records screened:", flow.records_screened)

    print("Studies included:", flow.studies_included)

    print("Records excluded:", flow.records_excluded)

    print("Studies with evidence:", flow.studies_with_evidence)

    print(
        "Studies without evidence:",
        flow.studies_without_evidence
    )

    print("Total LLM tokens:", result["total_tokens"])

    print(

        "Estimated total cost:",

        f"${result['estimated_cost']:.8f}"

    )

    print(

        "Execution time including human review:",

        f"{execution_time:.2f} seconds"

    )

    print("Errors:", result["errors"])

    print("\nCOMPLETE LITERATURE REVIEW")
    print("=" * 60)

    print(report.markdown_report)

    # STEP 7: Verify pipeline integration
    assert report.review.approved is True

    assert flow.records_screened == (

        flow.studies_included
        + flow.records_excluded

    )

    assert matrix.total_studies == flow.studies_included

    assert result["total_tokens"] > 0

    assert report.markdown_report

    if report.synthesis:

        for claim in report.synthesis.claims:

            assert claim.status == "supported"

    print("\nAcademic database integration: PASS")

    print("Metadata screening: PASS")

    print("Semantic screening execution: PASS")

    print("Human approval: PASS")

    print("Study selection consistency: PASS")

    print("Comparison matrix integration: PASS")

    print("PRISMA-style flow integration: PASS")

    print("Cumulative cost tracking: PASS")

    if (

        result["status"] == "completed"

        and not result["errors"]

        and report.synthesis

        and report.synthesis.claims

    ):

        print("Verified literature synthesis: PASS")

        print("Complete SLR report generation: PASS")

        print("\nReal end-to-end SLR test passed!")

    else:

        print(

            "\nPipeline executed, but complete SLR "
            "validation requires review of the results."

        )


if __name__ == "__main__":

    main()