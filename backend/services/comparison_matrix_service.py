from backend.models.slr_schemas import (
    SLRReviewResult,
    ExtractedStudy,
    StudyComparisonRow,
    StudyComparisonMatrix
)


COMPARISON_FIELDS = [

    "objective",
    "methodology",
    "dataset",
    "findings",
    "limitations"

]


def normalize_text(text: str) -> str:

    return " ".join(text.split())


def build_comparison_matrix(
    review: SLRReviewResult,
    studies: list[ExtractedStudy]
) -> StudyComparisonMatrix:
    """
    Construct a structured comparison matrix
    using human-approved research studies.
    """

    if not review.approved:

        raise ValueError(
            "Human approval is required."
        )

    approved_records = {

        record.record_id: record

        for record in review.records

        if record.final_decision == "include"

    }

    study_map = {}

    # Validate extracted research records
    for item in studies:

        study = ExtractedStudy.model_validate(item)

        if study.record_id not in approved_records:

            raise ValueError(
                f"Unapproved study: {study.record_id}"
            )

        if study.record_id in study_map:

            raise ValueError(
                f"Duplicate study: {study.record_id}"
            )

        study_map[study.record_id] = study

    # Ensure all approved records are represented
    if set(study_map) != set(approved_records):

        raise ValueError(
            "Some approved studies are missing."
        )

    rows = []

    field_coverage = {

        field: 0

        for field in COMPARISON_FIELDS

    }

    # Preserve human-approved screening order
    for record_id, record in approved_records.items():

        study = study_map[record_id]

        paper = record.paper

        validated_fields = {}

        warnings = list(study.warnings)

        abstract = normalize_text(
            paper.abstract or ""
        )

        # Revalidate extracted information against source
        for field in COMPARISON_FIELDS:

            value = getattr(study, field)

            if not value:

                validated_fields[field] = None

                continue

            quote = normalize_text(value)

            if (
                study.evidence_level == "abstract"
                and quote
                and quote in abstract
            ):

                validated_fields[field] = quote

                field_coverage[field] += 1

            else:

                validated_fields[field] = None

                warnings.append(
                    f"Unverified matrix field rejected: {field}"
                )

        # Determine actual extraction coverage
        available_fields = sum(

            value is not None

            for value in validated_fields.values()

        )

        if available_fields == 0:

            extraction_status = (
                "failed"
                if study.status == "failed"
                else "no_evidence"
            )

        elif available_fields < len(COMPARISON_FIELDS):

            extraction_status = "partially_extracted"

        else:

            extraction_status = "extracted"

        row = StudyComparisonRow(

            record_id=record_id,

            title=paper.title,

            authors=paper.authors,

            year=paper.year,

            doi=paper.doi,

            url=paper.url,

            evidence_level=(
                "abstract"
                if abstract
                else "unavailable"
            ),

            extraction_status=extraction_status,

            warnings=warnings,

            **validated_fields
        )

        rows.append(row)

    studies_with_evidence = sum(

        any(
            getattr(row, field) is not None
            for field in COMPARISON_FIELDS
        )

        for row in rows

    )

    return StudyComparisonMatrix(

        research_question=(
            review.protocol.research_question
        ),

        total_studies=len(rows),

        studies_with_evidence=studies_with_evidence,

        studies_without_evidence=(
            len(rows) - studies_with_evidence
        ),

        field_coverage=field_coverage,

        rows=rows
    )