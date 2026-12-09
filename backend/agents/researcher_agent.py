
from hashlib import sha256

from backend.models import state
from backend.models import state
from backend.models.state import AgentState

from backend.models.schemas import (
    ResearchPaper,
    ResearchPlan,
    Evidence
)

from backend.services.mcp_client import call_mcp_tool

from backend.services.web_research_service import (
    search_web_research
)

from backend.services.paper_service import normalize_doi


# Control API usage per research task
PAPERS_PER_TASK = 5
WEB_RESULTS_PER_TASK = 3
PDF_RESULTS_PER_TASK = 4

EMBEDDING_PRICE_PER_MILLION = 0.02


def get_paper_source_id(paper: ResearchPaper) -> str:
    """
    Generate a consistent research paper source identifier.
    """

    doi = normalize_doi(paper.doi)

    if doi:
        return f"DOI:{doi}"

    return f"{paper.source}:{paper.paper_id}"


def paper_to_evidence(
    paper: ResearchPaper
) -> Evidence | None:
    """
    Convert an actual retrieved abstract into evidence.
    """

    if not paper.abstract.strip():
        return None

    source_id = get_paper_source_id(paper)

    identifier = sha256(
        (source_id + "\n" + paper.abstract).encode("utf-8")
    ).hexdigest()

    return Evidence(
    evidence_id=f"PAPER-{identifier}",
    source_id=source_id,
    source_title=paper.title,
    passage=paper.abstract,
    source_url=paper.url,
    page_number=None,

    # Preserve DOI and actual evidence type
    source_doi=paper.doi,
    source_kind="academic_abstract"
)


async def researcher_agent_node(
    state: AgentState
) -> dict:
    """
    Execute approved research tasks using academic,
    web and document retrieval tools.
    """

    logs = state["execution_logs"].copy()
    errors = state["errors"].copy()

    # Enforce mandatory human approval
    if (
        not state["input_valid"]
        or not state["approved"]
        or state["status"] != "plan_approved"
    ):

        return {
            "status": "research_blocked",
            "current_agent": "researcher",
            "execution_logs": logs + [
                "Researcher Agent: Approval required."
            ]
        }

    plan = state["research_plan"]

    if plan is None:

        return {
            "status": "research_blocked",
            "current_agent": "researcher",
            "execution_logs": logs + [
                "Researcher Agent: Research plan missing."
            ]
        }
    plan = ResearchPlan.model_validate(plan)
    logs.append(
        "Researcher Agent: Started approved research."
    )

    # Normalize previously retrieved research papers
    papers = {}

    for item in state["papers"]:
        paper = ResearchPaper.model_validate(item)
        papers[get_paper_source_id(paper)] = paper

    # Normalize previously retrieved evidence
    evidence = {}

    for item in state["evidence"]:
        passage = Evidence.model_validate(item)
        evidence[passage.evidence_id] = passage

    embedding_tokens = 0
    successful_tasks = 0
    failed_tasks = 0

    # Execute tasks selected by the Planner Agent
    for task in plan.tasks:

        logs.append(
            f"Researcher Agent: Executing "
            f"{task.task_id} using {task.tool}."
        )

        try:

            task_evidence = []

            # TOOL 1: Academic paper discovery
            if task.tool == "paper_search":

                query = task.keywords[0]

                result = await call_mcp_tool(
                    "search_papers",
                    {
                        "query": query,
                        "limit": PAPERS_PER_TASK
                    }
                )

                if result["status"] == "failed":
                    raise RuntimeError(
                        "Academic search failed."
                    )

                for item in result["papers"]:

                    paper = ResearchPaper.model_validate(
                        item
                    )

                    source_id = get_paper_source_id(
                        paper
                    )

                    papers[source_id] = paper

                    paper_evidence = paper_to_evidence(
                        paper
                    )

                    if paper_evidence is not None:
                        task_evidence.append(
                            paper_evidence
                        )

                errors.extend(
                    result.get("errors", [])
                )

            # TOOL 2: Web evidence retrieval
            elif task.tool == "web_search":

                result = await search_web_research(
                    query=task.question,
                    limit=WEB_RESULTS_PER_TASK
                )

                if result["status"] == "failed":
                    raise RuntimeError(
                        "Web search failed."
                    )

                task_evidence.extend(
                    result["evidence"]
                )

                logs.append(
                    f"Web provider: {result['method']}"
                )

                errors.extend(
                    result.get("errors", [])
                )

            # TOOL 3: Uploaded PDF evidence retrieval
            elif task.tool == "pdf_search":

                document_id = state.get(
                    "document_id"
                )

                if not document_id:
                    raise ValueError(
                        "Indexed document required."
                    )

                result = await call_mcp_tool(
                    "search_document",
                    {
                        "query": task.question,
                        "document_id": document_id,
                        "limit": PDF_RESULTS_PER_TASK
                    }
                )

                embedding_tokens += result.get(
                    "embedding_tokens", 0
                )

                task_evidence.extend([
                    Evidence.model_validate(item)
                    for item in result["evidence"]
                ])

            else:

                raise ValueError(
                    "Unsupported research tool."
                )

            # Deduplicate evidence using stable identifiers
            for item in task_evidence:
                item = Evidence.model_validate(item)
                evidence[item.evidence_id] = item

            if task_evidence:

                successful_tasks += 1

                logs.append(
                    f"{task.task_id}: Retrieved "
                    f"{len(task_evidence)} evidence passages."
                )

            else:

                failed_tasks += 1

                logs.append(
                    f"{task.task_id}: No usable evidence."
                )

        except Exception as error:

            failed_tasks += 1

            errors.append(
                f"{task.task_id}: {type(error).__name__}"
            )

            logs.append(
                f"{task.task_id}: Research task failed."
            )

    # Calculate estimated query embedding cost
    embedding_cost = (
        embedding_tokens / 1_000_000
    ) * EMBEDDING_PRICE_PER_MILLION

    # Determine overall research status
    if successful_tasks == 0:

        status = "research_no_evidence"

    elif failed_tasks > 0 or errors:

        status = "research_partial"

    else:

        status = "research_completed"

    logs.append(
        f"Researcher Agent: Completed. "
        f"{successful_tasks} successful tasks, "
        f"{failed_tasks} unsuccessful tasks."
    )

    # Return partial updates to shared state
    return {
        "papers": list(papers.values()),

        "evidence": list(evidence.values()),

        "status": status,

        "current_agent": "researcher",

        "execution_logs": logs,

        "errors": errors,

        "embedding_tokens": (
            state.get("embedding_tokens", 0)
            + embedding_tokens
        ),

        "estimated_cost": (
            state["estimated_cost"]
            + embedding_cost
        )
    }
