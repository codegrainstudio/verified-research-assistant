from backend.models.schemas import ResearchReport

from backend.models.slr_schemas import (
    SLRReviewResult,
    StudyComparisonMatrix,
    SLRReport
)

from backend.services.slr_flow_service import (
    build_slr_flow
)

from backend.services.slr_synthesis_service import (
    generate_literature_synthesis
)


def format_cell(value) -> str:
    """Format missing information and escape Markdown table separators."""

    if value is None or value == "":
        return "Not reported"

    return (
        str(value)
        .replace("|", "\\|")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def generate_slr_report(
    review: SLRReviewResult,
    matrix: StudyComparisonMatrix
) -> SLRReport:
    """
    Combine the research protocol, screening results,
    comparison matrix and verified synthesis into one report.
    """

    # STEP 1: Validate human approval
    if not review.approved:

        raise ValueError(
            "Human approval is required for SLR generation."
        )

    # STEP 2: Generate screening statistics
    flow = build_slr_flow(
        review,
        matrix
    )

    # STEP 3: Generate verified literature synthesis
    synthesis_result = generate_literature_synthesis(
        review,
        matrix
    )

    synthesis = synthesis_result.get("report")

    if synthesis is not None:

        synthesis = ResearchReport.model_validate(
            synthesis
        )

    protocol = review.protocol

    title = "Systematic Literature Review: " + (
        protocol.research_question.rstrip("?")
    )

    # STEP 4: Construct the report introduction
    sections = [

        f"# {title}",

        "## 1. Research Question",

        protocol.research_question,

        "## 2. Review Methodology",

        f"**Search query:** {protocol.search_query}",

        (
            "**Publication period:** "
            f"{protocol.year_from or 'Unrestricted'} "
            f"to {protocol.year_to or 'Unrestricted'}"
        ),

        (
            "**Open access only:** "
            f"{'Yes' if protocol.open_access_only else 'No'}"
        ),

        (
            "**Abstract required for preliminary screening:** "
            f"{'Yes' if protocol.require_abstract else 'No'}"
        ),

        (
            "The review uses metadata screening, "
            "semantic screening where performed, "
            "human review, publication integrity screening before extraction, "
            "and evidence-based synthesis."
        ),

        "## 3. Inclusion Criteria"

    ]

    # Include original research protocol criteria
    sections.extend(

        f"- {criterion}"

        for criterion in protocol.inclusion_criteria

    )

    if not protocol.inclusion_criteria:

        sections.append("- No additional criteria specified.")

    sections.append("## 4. Exclusion Criteria")

    sections.extend(

        f"- {criterion}"

        for criterion in protocol.exclusion_criteria

    )

    if not protocol.exclusion_criteria:

        sections.append("- No additional criteria specified.")

    # STEP 5: Add actual screening statistics
    sections.extend([

        "## 5. Study Selection",

        f"- Records identified: {flow.records_identified}",

        f"- Duplicates removed: {flow.duplicates_removed}",

        f"- Records screened: {flow.records_screened}",

        f"- Records excluded: {flow.records_excluded}",

        f"- Studies included: {flow.studies_included}",

        f"- Studies with evidence: {flow.studies_with_evidence}",

        (
            "- Studies without evidence: "
            f"{flow.studies_without_evidence}"
        ),

        "### Exclusion Reasons"

    ])

    for reason, count in flow.exclusion_reasons.items():

        sections.append(
            f"- {reason}: {count}"
        )

    if not flow.exclusion_reasons:

        sections.append("- No excluded records.")

    # STEP 6: Include PRISMA-style flow diagram
    sections.extend([

        "### Study Selection Flow",

        "```mermaid\n"
        + flow.mermaid_diagram
        + "\n```",

        "## 6. Study Comparison Matrix",

        (
            "| ID | Study | Year | Methodology | "
            "Dataset | Findings | Limitations |"
        ),

        "|---|---|---|---|---|---|---|"

    ])

    # Build comparison table from validated study information
    for row in matrix.rows:

        values = [

            row.record_id,

            row.title,

            row.year,

            row.methodology,

            row.dataset,

            row.findings,

            row.limitations

        ]

        sections.append(

            "| "

            + " | ".join(
                format_cell(value)
                for value in values
            )

            + " |"

        )

    # STEP 7: Calculate extracted information coverage
    sections.append("## 7. Evidence Coverage")

    for field, count in matrix.field_coverage.items():

        percentage = (

            count / matrix.total_studies * 100

            if matrix.total_studies

            else 0

        )

        sections.append(

            f"- {field.capitalize()}: "
            f"{count}/{matrix.total_studies} "
            f"({percentage:.2f}%)"

        )

    # STEP 8: Include only verified synthesis findings
    sections.append("## 8. Literature Synthesis")

    if synthesis is not None and synthesis.claims:

        sections.append(
            synthesis.summary
        )

    else:

        sections.append(

            "Insufficient verified evidence was available "
            "to generate reliable synthesis findings."

        )

    # STEP 9: Add methodological limitations
    sections.append("## 9. Review Limitations")

    limitations = [

        "The review is based on available research abstracts.",

        "Full-text eligibility assessment was not performed.",

        "No formal risk-of-bias assessment was performed.",

        "No statistical meta-analysis was performed.",

        "Study selection visualization is PRISMA-style, "
        "not a claim of formal PRISMA compliance."

    ]

    if synthesis is not None:

        limitations.extend(
            synthesis.limitations
        )

    # Keep extracted evidence warnings visible in the final report.
    # Human-included papers can still have unavailable evidence.
    for row in matrix.rows:
        for warning in row.warnings:
            limitations.append(f"{row.record_id}: {warning}")

    for limitation in dict.fromkeys(limitations):

        sections.append(
            f"- {limitation}"
        )

    # STEP 10: Preserve synthesis citation numbering
    sections.append("## 10. Synthesis References")

    if synthesis is not None:

        for index, evidence in enumerate(
            synthesis.evidence_references,
            start=1
        ):

            reference = (
                f"[{index}] {evidence.source_title}"
            )

            if evidence.source_url:

                reference += f" — {evidence.source_url}"

            sections.append(reference)

    if synthesis is None or not synthesis.evidence_references:

        sections.append("No verified synthesis references.")

    # STEP 11: Preserve the complete included study collection
    sections.append("## 11. Included Studies")

    for record in review.records:

        if record.final_decision != "include":

            continue

        paper = record.paper

        authors = (
            ", ".join(paper.authors)
            or "Authors unavailable"
        )

        entry = (

            f"- {record.record_id}: "
            f"{authors} "
            f"({paper.year or 'Year unavailable'}). "
            f"{paper.title}."

        )

        if paper.doi:

            entry += f" DOI: {paper.doi}."

        if paper.url:

            entry += f" {paper.url}"

        sections.append(entry)

    # STEP 12: Preserve the human review audit trail
    sections.append("## 12. Human Review Audit Trail")

    for record in review.records:

        sections.append(

            f"- {record.record_id}: "
            f"{record.preliminary_status} → "
            f"{record.final_decision}. "
            f"Reason: {record.human_reason}"

        )

    # Determine final report status
    if synthesis_result["status"] == "synthesis_failed":

        status = "partial"

    elif synthesis is None or not synthesis.claims:

        status = "insufficient_evidence"

    else:

        status = "completed"

    # Return structured report for future exports and frontend
    return SLRReport(

        title=title,

        status=status,

        review=review,

        comparison_matrix=matrix,

        flow=flow,

        synthesis=synthesis,

        # Keep Markdown table rows together for correct rendering
markdown_report="\n\n".join(sections).replace(
    "|\n\n|", "|\n|"
),

        total_tokens=synthesis_result.get(
            "total_tokens", 0
        ),

        estimated_cost=synthesis_result.get(
            "estimated_cost", 0.0
        ),

        errors=synthesis_result.get(
            "errors", []
        )

    )