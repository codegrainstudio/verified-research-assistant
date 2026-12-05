from backend.models.schemas import ResearchPaper

from backend.models.slr_schemas import (
    SLRProtocol,
    ScreeningDecision,
    ScreeningResult
)

from backend.services.paper_service import (
    remove_duplicates
)


def screen_paper(
    paper: ResearchPaper,
    protocol: SLRProtocol
) -> ScreeningDecision:
    """
    Screen a paper using deterministic metadata criteria.
    """

    exclusion_reasons = []
    review_reasons = []

    # Check publication year
    if (
        protocol.year_from is not None
        or protocol.year_to is not None
    ):

        if paper.year is None:

            review_reasons.append(
                "Publication year is unavailable."
            )

        else:

            if (
                protocol.year_from is not None
                and paper.year < protocol.year_from
            ):

                exclusion_reasons.append(
                    "Published before the selected year range."
                )

            if (
                protocol.year_to is not None
                and paper.year > protocol.year_to
            ):

                exclusion_reasons.append(
                    "Published after the selected year range."
                )

    # Check open access requirements
    if protocol.open_access_only:

        if paper.is_open_access is False:

            exclusion_reasons.append(
                "Paper is not open access."
            )

        elif paper.is_open_access is None:

            review_reasons.append(
                "Open access status is unknown."
            )

    # Missing abstracts require additional review
    if (
        protocol.require_abstract
        and not (paper.abstract or "").strip()
    ):

        review_reasons.append(
            "Abstract is unavailable."
        )

    # Determine screening outcome
    if exclusion_reasons:

        status = "excluded"
        reasons = exclusion_reasons + review_reasons

    elif review_reasons:

        status = "manual_review"
        reasons = review_reasons

    else:

        status = "eligible"

        reasons = [
            "Passed preliminary metadata screening."
        ]

    return ScreeningDecision(
        paper=paper,
        status=status,
        reasons=reasons
    )


def screen_research_papers(
    papers: list[ResearchPaper],
    protocol: SLRProtocol
) -> ScreeningResult:
    """
    Deduplicate and screen a collection of research papers.
    """

    normalized_papers = [
        ResearchPaper.model_validate(paper)
        for paper in papers
    ]

    unique_papers = remove_duplicates(
        normalized_papers
    )

    decisions = [

        screen_paper(paper, protocol)

        for paper in unique_papers

    ]

    return ScreeningResult(

        total_identified=len(normalized_papers),

        duplicates_removed=(
            len(normalized_papers) - len(unique_papers)
        ),

        total_screened=len(unique_papers),

        eligible=sum(
            item.status == "eligible"
            for item in decisions
        ),

        excluded=sum(
            item.status == "excluded"
            for item in decisions
        ),

        manual_review=sum(
            item.status == "manual_review"
            for item in decisions
        ),

        decisions=decisions
    )