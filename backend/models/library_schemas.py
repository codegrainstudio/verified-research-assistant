from pydantic import BaseModel, Field

from backend.models.schemas import ResearchPaper


class SavedReference(BaseModel):
    """Research paper saved in the local research library."""

    reference_id: str

    paper: ResearchPaper

    notes: str = ""

    tags: list[str] = Field(default_factory=list)

    saved_at: str

    updated_at: str