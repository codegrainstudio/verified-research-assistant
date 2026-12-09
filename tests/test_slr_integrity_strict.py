"""Offline regression checks for strict SLR evidence screening."""
from types import SimpleNamespace
from unittest.mock import patch

from backend.models.schemas import ResearchPaper
from backend.services.study_extraction_service import extract_study_data
from backend.services.slr_synthesis_service import generate_literature_synthesis


def main():
    paper = ResearchPaper(
        paper_id="TEST-001",
        title="Test publication",
        source="Crossref",
        doi="10.0000/test",
        abstract="This study evaluates artificial intelligence."
    )

    record = SimpleNamespace(
        record_id="S0001",
        final_decision="include",
        paper=paper
    )
    review = SimpleNamespace(
        approved=True,
        records=[record],
        included=1,
        protocol=SimpleNamespace(
            research_question="Artificial intelligence"
        )
    )

    for status in ("retracted", "corrected", "unknown"):
        with patch(
            "backend.services.study_extraction_service.check_integrity_cached"
        ) as integrity, patch(
            "backend.services.study_extraction_service.generate_structured_response"
        ) as llm:
            integrity.return_value = SimpleNamespace(
                status=status, errors=[], safe_to_use_as_evidence=False
            )
            result = extract_study_data(review)
            assert result["studies"][0].status == "no_evidence"
            assert result["total_tokens"] == 0
            llm.assert_not_called()
            print(f"{status.capitalize()} publication protection: PASS", flush=True)

    record.paper = paper.model_copy(update={"doi": None})
    with patch(
        "backend.services.study_extraction_service.check_integrity_cached"
    ) as integrity, patch(
        "backend.services.study_extraction_service.generate_structured_response"
    ) as llm:
        result = extract_study_data(review)
        assert result["studies"][0].status == "no_evidence"
        integrity.assert_not_called()
        llm.assert_not_called()
        print("Missing DOI protection: PASS", flush=True)

    record.paper = paper
    matrix = SimpleNamespace(
        research_question="Artificial intelligence",
        rows=[SimpleNamespace(
            record_id="S0001",
            evidence_level="unavailable",
            extraction_status="no_evidence"
        )]
    )

    with patch(
        "backend.services.slr_synthesis_service.screen_evidence",
        return_value={"accepted": [], "excluded": [], "warnings": []}
    ), patch(
        "backend.services.slr_synthesis_service.verifier_agent_node"
    ) as verifier, patch(
        "backend.services.slr_synthesis_service.writer_agent_node"
    ) as writer:
        result = generate_literature_synthesis(review, matrix)
        assert result["status"] == "insufficient_evidence"
        assert result["total_tokens"] == 0
        verifier.assert_not_called()
        writer.assert_not_called()
        print("Synthesis evidence gate: PASS", flush=True)
        print("Unnecessary LLM cost protection: PASS", flush=True)

    print("\nStrict SLR integrity tests passed!", flush=True)


if __name__ == "__main__":
    main()
