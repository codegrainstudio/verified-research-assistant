from backend.models.schemas import ResearchPaper

from backend.models.audit_schemas import (
    DocumentAuditClaim,
    AuditEvidenceBundle
)

from backend.services.research_service import (
    search_research_papers
)

from backend.services.paper_service import (
    normalize_doi,
    normalize_title
)

from backend.agents.researcher_agent import (
    paper_to_evidence
)


def retrieve_claim_evidence(
    claim: DocumentAuditClaim,
    limit: int = 5,
    source_title: str | None = None,
    source_doi: str | None = None,
    allow_external_search: bool = False
) -> AuditEvidenceBundle:
    """
    Retrieve academic evidence for an individual claim
    without using the original document as independent evidence.
    """

    # Require permission before sending document text
    # to external academic search providers
    if not allow_external_search:

        raise ValueError(
            "External document claim search is not authorized."
        )

    # Validate retrieval limits
    if not 1 <= limit <= 15:

        raise ValueError(
            "Evidence limit must be between 1 and 15."
        )

    query = claim.original_quote.strip()

    # Remove the detected citation marker from the query
    marker = claim.citation_marker

    if marker and query.endswith(marker):

        query = query[:-len(marker)].rstrip()

    # Limit query length
    query = query[:500].strip()

    if not query:

        raise ValueError(
            "Claim search query cannot be empty."
        )

    result = AuditEvidenceBundle(

        claim_id=claim.claim_id,

        search_query=query,

        status="no_evidence"

    )

    original_doi = normalize_doi(source_doi)

    original_title = (

        normalize_title(source_title)

        if source_title

        else None

    )

    if not original_doi and not original_title:

        result.warnings.append(

            "Original publication identity is unavailable; "
            "independent source status cannot be guaranteed."

        )

    try:

        # Retrieve candidate academic papers
        search_result = search_research_papers(

            query=query,

            limit=min(limit * 2, 50),

            parallel=True

        )

        result.errors.extend(
            search_result.get("errors", [])
        )

        evidence_ids = set()

        for item in search_result.get("papers", []):

            paper = ResearchPaper.model_validate(item)

            paper_doi = normalize_doi(paper.doi)

            paper_title = normalize_title(paper.title)

            # Exclude the original publication by known DOI or title
            same_doi = bool(

                original_doi

                and paper_doi == original_doi

            )

            same_title = bool(

                original_title

                and paper_title == original_title

            )

            if same_doi or same_title:

                result.self_references_removed += 1

                continue

            # Convert retrieved abstracts into traceable evidence
            evidence = paper_to_evidence(paper)

            if evidence is None:

                continue

            # Prevent duplicate evidence passages
            if evidence.evidence_id in evidence_ids:

                continue

            evidence_ids.add(
                evidence.evidence_id
            )

            result.papers.append(paper)

            result.evidence.append(evidence)

            if len(result.evidence) >= limit:

                break

        # Determine the retrieval outcome
        if search_result.get("status") == "failed":

            result.status = "failed"

        elif not result.evidence:

            result.status = "no_evidence"

        elif result.errors:

            result.status = "partial"

        else:

            result.status = "success"

    except Exception as error:

        result.status = "failed"

        result.errors.append(

            f"Audit Evidence Retrieval: "
            f"{type(error).__name__}"

        )

    return result