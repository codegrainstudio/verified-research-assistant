from pathlib import Path
from hashlib import sha256

import pymupdf as fitz

from backend.models.audit_schemas import (
    DocumentAuditResult,
    AuditReviewResult,
    AuditEvidenceBundle,
    CorrectedPage,
    AppliedAuditChange,
    CorrectedAuditDocument
)


def normalize_text(text: str) -> str:
    """Normalize whitespace for reliable text matching."""

    return " ".join(text.split())


def apply_document_corrections(
    file_path: str,
    audit: DocumentAuditResult,
    review: AuditReviewResult,
    evidence_bundles: list[AuditEvidenceBundle]
) -> CorrectedAuditDocument:
    """
    Create a corrected text draft using human-approved
    edits while preserving the original PDF file.
    """

    # STEP 1: Validate approval and document identity
    if not review.approved:

        raise ValueError(
            "Human approval is required."
        )

    if review.document_id != audit.document_id:

        raise ValueError(
            "Document identifier mismatch."
        )

    path = Path(file_path)

    original_bytes = path.read_bytes()

    document_id = sha256(
        original_bytes
    ).hexdigest()

    if document_id != audit.document_id:

        raise ValueError(
            "The source PDF does not match the audited document."
        )

    # STEP 2: Extract original page text
    with fitz.open(
        stream=original_bytes,
        filetype="pdf"
    ) as pdf:

        pages = {

            index + 1: normalize_text(
                page.get_text()
            )

            for index, page in enumerate(pdf)

        }

    if len(pages) != audit.total_pages:

        raise ValueError(
            "Document page count mismatch."
        )

    claim_map = {

        claim.claim_id: claim

        for claim in audit.claims

    }

    decision_map = {

        decision.claim_id: decision

        for decision in review.decisions

    }

    # Reject missing or duplicate correction decisions
    if (

        set(claim_map) != set(decision_map)

        or len(decision_map) != len(review.decisions)

        or len(claim_map) != len(audit.claims)

    ):

        raise ValueError(
            "Invalid correction decision collection."
        )

    bundle_map = {

        bundle.claim_id: bundle

        for bundle in evidence_bundles

    }

    verified_replacements = {

        claim.claim_id: claim

        for claim in review.verified_replacements

    }

    reference_map = {}

    references = []

    planned_edits = {}

    changes = []

    # STEP 3: Prepare approved changes without altering text yet
    for claim_id, decision in decision_map.items():

        if decision.action == "keep":

            continue

        claim = claim_map[claim_id]

        if claim.page_number not in pages:

            raise ValueError(
                "Invalid claim page number."
            )

        page_text = pages[claim.page_number]

        original_text = normalize_text(
            claim.original_quote
        )

        # Prevent ambiguous or unintended text replacement
        start = page_text.find(original_text)

        if not original_text or start == -1:

            raise ValueError(
                f"Original claim not found: {claim_id}"
            )

        if page_text.find(
            original_text,
            start + 1
        ) != -1:

            raise ValueError(
                f"Ambiguous claim location: {claim_id}"
            )

        end = start + len(original_text)

        if decision.action == "remove":

            corrected_text = ""

        elif decision.action == "replace":

            verification = verified_replacements.get(
                claim_id
            )

            # Only independently verified replacements are allowed
            if (

                verification is None

                or verification.status != "supported"

                or not verification.evidence_ids

                or normalize_text(verification.claim)
                != normalize_text(decision.replacement_text or "")

            ):

                raise ValueError(
                    "Replacement has not been verified."
                )

            corrected_text = normalize_text(
                decision.replacement_text
            )

        elif decision.action == "add_citation":

            verification = claim.verification

            if (

                verification is None

                or verification.status != "supported"

                or not decision.approved_evidence_ids

            ):

                raise ValueError(
                    "Citation requires a supported claim."
                )

            corrected_text = original_text

        else:

            raise ValueError(
                "Unsupported correction action."
            )

        # STEP 4: Attach approved evidence references
        if decision.action in {
            "add_citation",
            "replace"
        }:

            bundle = bundle_map.get(claim_id)

            if bundle is None or bundle.status == "failed":

                raise ValueError(
                    "Approved evidence bundle is missing."
                )

            available_evidence = {

                item.evidence_id: item

                for item in bundle.evidence

            }

            approved_ids = set(
                decision.approved_evidence_ids
            )

            if decision.action == "replace":

                selected_ids = (
                    verification.evidence_ids
                )

            else:

                selected_ids = (
                    decision.approved_evidence_ids
                )

            if (
                not selected_ids
                or not set(selected_ids).issubset(approved_ids)
                or not set(selected_ids).issubset(
                    set(verification.evidence_ids)
                )
            ):

                raise ValueError(
                    "Unapproved citation detected."
                )

            citation_labels = []

            for evidence_id in dict.fromkeys(
                selected_ids
            ):

                if evidence_id not in available_evidence:

                    raise ValueError(
                        "Evidence reference is unavailable."
                    )

                if evidence_id not in reference_map:

                    reference_map[evidence_id] = (
                        len(references) + 1
                    )

                    references.append(
                        available_evidence[evidence_id]
                    )

                citation_labels.append(

                    f"[AUDIT-REF-{reference_map[evidence_id]}]"

                )

            corrected_text += (
                " " + " ".join(citation_labels)
            )

        # Store edit positions against the original page
        planned_edits.setdefault(

            claim.page_number, []

        ).append({

            "start": start,

            "end": end,

            "text": corrected_text

        })

        changes.append(

            AppliedAuditChange(

                claim_id=claim_id,

                page_number=claim.page_number,

                action=decision.action,

                original_text=original_text,

                corrected_text=corrected_text,

                reason=decision.reason

            )

        )

    # STEP 5: Reject overlapping edits and apply safe changes
    for page_number, edits in planned_edits.items():

        ordered_edits = sorted(

            edits,

            key=lambda item: item["start"]

        )

        previous_end = -1

        for edit in ordered_edits:

            if edit["start"] < previous_end:

                raise ValueError(
                    "Overlapping document corrections detected."
                )

            previous_end = edit["end"]

        page_text = pages[page_number]

        # Apply from the end to preserve original text offsets
        for edit in reversed(ordered_edits):

            page_text = (

                page_text[:edit["start"]]

                + edit["text"]

                + page_text[edit["end"]:]

            )

        pages[page_number] = normalize_text(
            page_text
        )

    # STEP 6: Assemble the corrected document draft
    corrected_pages = [

        CorrectedPage(

            page_number=page_number,

            text=text

        )

        for page_number, text in pages.items()

    ]

    sections = [

        f"PAGE {page.page_number}\n\n{page.text}"

        for page in corrected_pages

    ]

    # Keep audit citations separate from existing references
    if references:

        sections.append("ADDED AUDIT REFERENCES")

        for index, evidence in enumerate(
            references,
            start=1
        ):

            reference = (

                f"[AUDIT-REF-{index}] "
                f"{evidence.source_title}"

            )

            if evidence.source_url:

                reference += (
                    f" — {evidence.source_url}"
                )

            sections.append(reference)

    return CorrectedAuditDocument(

        document_id=document_id,

        filename=path.name,

        total_pages=len(corrected_pages),

        total_changes=len(changes),

        pages=corrected_pages,

        changes=changes,

        references=references,

        corrected_text="\n\n".join(sections)

    )