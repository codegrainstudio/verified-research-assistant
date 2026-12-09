from pathlib import Path
from uuid import uuid4, UUID

import pymupdf

from fastapi import (
    APIRouter,
    HTTPException,
    UploadFile,
    File
)

from pydantic import BaseModel, Field

from backend.rag.document_indexer import index_pdf

from backend.rag.retrieval_service import (
    retrieve_document_evidence
)


router = APIRouter(
    prefix="/api/v1/documents",
    tags=["Documents"]
)


# Store uploaded documents inside the project
PROJECT_ROOT = Path(__file__).resolve().parents[2]

UPLOAD_DIRECTORY = PROJECT_ROOT / "data" / "uploads"

MAX_FILE_SIZE = 20 * 1024 * 1024

MAX_PAGES = 200


class PDFIndexRequest(BaseModel):

    allow_external_processing: bool = False


class PDFSearchRequest(BaseModel):

    document_id: str = Field(
        min_length=1,
        max_length=128
    )

    query: str = Field(
        min_length=1,
        max_length=2000
    )

    limit: int = Field(
        default=5,
        ge=1,
        le=20
    )

    allow_external_processing: bool = False


def get_uploaded_pdf(upload_id: UUID) -> Path:

    """Resolve only server-managed uploaded files."""

    path = (
        UPLOAD_DIRECTORY
        / str(upload_id)
        / "document.pdf"
    )

    if not path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Uploaded document not found."
        )

    return path


# ENDPOINT 1: Upload PDF
@router.post("/upload")
def upload_pdf(
    file: UploadFile = File(...)
):

    try:

        filename = file.filename or ""

        if not filename.lower().endswith(".pdf"):

            raise HTTPException(
                status_code=400,
                detail="Only PDF files are supported."
            )

        # Limit memory and storage consumption
        content = file.file.read(
            MAX_FILE_SIZE + 1
        )

        if len(content) > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=413,
                detail="PDF exceeds the 20 MB limit."
            )

        if not content.startswith(b"%PDF"):

            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

        # Validate the actual PDF structure
        try:

            with pymupdf.open(
                stream=content,
                filetype="pdf"
            ) as document:

                if document.needs_pass:

                    raise HTTPException(
                        status_code=400,
                        detail="Encrypted PDF files are unsupported."
                    )

                total_pages = len(document)

                if not 1 <= total_pages <= MAX_PAGES:

                    raise HTTPException(
                        status_code=400,
                        detail="PDF must contain 1 to 200 pages."
                    )

        except HTTPException:

            raise

        except Exception:

            raise HTTPException(
                status_code=400,
                detail="Unable to read PDF document."
            )

        # Generate a secure server-side upload identifier
        upload_id = uuid4()

        directory = (
            UPLOAD_DIRECTORY / str(upload_id)
        )

        directory.mkdir(
            parents=True,
            exist_ok=False
        )

        path = directory / "document.pdf"

        path.write_bytes(content)

        return {

            "upload_id": str(upload_id),

            "filename": filename,

            "total_pages": total_pages,

            "size_bytes": len(content),

            "status": "uploaded"

        }

    finally:

        file.file.close()


# ENDPOINT 2: Index uploaded PDF
@router.post("/{upload_id}/index")
def index_uploaded_pdf(

    upload_id: UUID,

    request: PDFIndexRequest

):

    # Require permission before external embedding calls
    if not request.allow_external_processing:

        raise HTTPException(
            status_code=403,
            detail="External processing permission required."
        )

    path = get_uploaded_pdf(upload_id)

    try:

        return index_pdf(str(path))

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="PDF indexing failed."
        )


# ENDPOINT 3: Retrieve PDF evidence
@router.post("/search")
def search_document(
    request: PDFSearchRequest
):

    if not request.allow_external_processing:

        raise HTTPException(
            status_code=403,
            detail="External processing permission required."
        )

    try:

        return retrieve_document_evidence(

            query=request.query,

            document_id=request.document_id,

            limit=request.limit

        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="PDF evidence retrieval failed."
        )