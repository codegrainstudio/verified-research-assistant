from uuid import UUID

from fastapi import (
    APIRouter,
    HTTPException
)

from pydantic import BaseModel, Field

from backend.models.audit_schemas import (
    AuditCorrectionDecision
)

from backend.services.audit_pipeline_service import (
    prepare_document_audit
)

from backend.services.audit_review_service import (
    approve_document_corrections
)

from backend.services.audit_revision_service import (
    apply_document_corrections
)

from backend.api.document_routes import (
    get_uploaded_pdf
)

from backend.api.review_sessions import (
    create_review_session,
    begin_review,
    finish_review
)


router = APIRouter(
    prefix="/api/v1/audit",
    tags=["Document Auditing"]
)


class AuditPrepareRequest(BaseModel):

    upload_id: UUID

    source_title: str | None = None

    source_doi: str | None = None

    max_chunks: int | None = Field(
        default=None,
        ge=1,
        le=100
    )

    max_claims: int = Field(
        default=10,
        ge=1,
        le=30
    )

    evidence_limit: int = Field(
        default=5,
        ge=1,
        le=15
    )

    allow_external_search: bool = False


class AuditCompleteRequest(BaseModel):

    decisions: list[AuditCorrectionDecision] = Field(
        min_length=1
    )


# ENDPOINT 6: Prepare document audit
@router.post("/prepare")
def prepare_audit(
    request: AuditPrepareRequest
):

    if not request.allow_external_search:

        raise HTTPException(
            status_code=403,
            detail="External document processing permission required."
        )

    path = get_uploaded_pdf(
        request.upload_id
    )

    try:

        prepared = prepare_document_audit(

            file_path=str(path),

            source_title=request.source_title,

            source_doi=request.source_doi,

            max_chunks=request.max_chunks,

            max_claims=request.max_claims,

            evidence_limit=request.evidence_limit,

            allow_external_search=True

        )

        session_id = None

        if prepared["status"] == "awaiting_human_review":

            session_id = create_review_session(

                "audit",

                {
                    "upload_id": request.upload_id,
                    "prepared": prepared
                }

            )

        return {

            "session_id": session_id,

            **prepared

        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Document audit failed."
        )


# ENDPOINT 7: Approve and apply document corrections
@router.post("/{session_id}/complete")
def complete_audit(

    session_id: UUID,

    request: AuditCompleteRequest

):

    session_id = str(session_id)

    try:

        session = begin_review(
            session_id,
            "audit"
        )

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Audit session not found or expired."
        )

    except (RuntimeError, ValueError):

        raise HTTPException(
            status_code=409,
            detail="Audit session is unavailable for review."
        )

    completed = False

    try:

        prepared = session["prepared"]

        path = get_uploaded_pdf(
            session["upload_id"]
        )

        audit = prepared["audit"]

        bundles = prepared["evidence_bundles"]

        # Validate explicit human correction decisions
        review = approve_document_corrections(

            audit=audit,

            evidence_bundles=bundles,

            decisions=request.decisions

        )

        if not review.approved:

            raise HTTPException(
                status_code=400,
                detail="Document correction review was not approved."
            )

        # Apply approved changes to a separate draft
        corrected = apply_document_corrections(

            file_path=str(path),

            audit=audit,

            review=review,

            evidence_bundles=bundles

        )

        completed = True

        return {

            "status": "completed",

            "review": review,

            "corrected_document": corrected,

            "original_document_preserved": True

        }

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Document correction failed."
        )

    finally:

        finish_review(
            session_id,
            completed
        )


# ENDPOINT 8: Cancel a pending audit
@router.post("/{session_id}/cancel")
def cancel_audit(session_id: UUID):

    session_id = str(session_id)

    try:

        begin_review(
            session_id,
            "audit"
        )

        finish_review(
            session_id,
            completed=True
        )

        return {
            "status": "cancelled",
            "original_document_preserved": True
        }

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Audit session not found."
        )

    except (ValueError, RuntimeError):

        raise HTTPException(
            status_code=409,
            detail="Audit session cannot be cancelled."
        )