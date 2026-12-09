from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.models.schemas import ResearchPaper

from backend.services.library_service import (
    save_reference,
    list_references,
    get_reference,
    delete_reference
)


router = APIRouter(
    prefix="/api/v1/library",
    tags=["Research Library"]
)


class SaveReferenceRequest(BaseModel):

    paper: ResearchPaper

    notes: str | None = Field(
        default=None,
        max_length=10000
    )

    tags: list[str] | None = None


# Save or update a research reference
@router.post("/references")
def save_paper(request: SaveReferenceRequest):

    return save_reference(
        paper=request.paper,
        notes=request.notes,
        tags=request.tags
    )


# List and search saved references
@router.get("/references")
def get_saved_papers(

    query: str | None = Query(
        default=None,
        max_length=500
    ),

    tag: str | None = Query(
        default=None,
        max_length=100
    )

):

    references = list_references(
        query=query,
        tag=tag
    )

    return {
        "total": len(references),
        "references": references
    }


# Retrieve an individual saved reference
@router.get("/references/{reference_id}")
def get_saved_paper(reference_id: str):

    reference = get_reference(reference_id)

    if reference is None:

        raise HTTPException(
            status_code=404,
            detail="Reference not found."
        )

    return reference


# Remove a selected reference
@router.delete("/references/{reference_id}")
def remove_saved_paper(reference_id: str):

    deleted = delete_reference(reference_id)

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="Reference not found."
        )

    return {
        "deleted": True,
        "reference_id": reference_id
    }