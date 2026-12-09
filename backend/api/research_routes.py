import os

from fastapi import (
    APIRouter,
    HTTPException,
    Response
)

from backend.api.request_schemas import (
    ResearchSearchRequest,
    DOIRequest,
    CitationRequest,
    DocumentExportRequest,
    BibtexExportRequest
)

from backend.services.research_service import (
    RESEARCH_SOURCES,
    search_research_papers
)

from backend.core.publishers import (
    get_available_publishers
)

from backend.services.citation_verification_service import (
    verify_citation_metadata
)

from backend.services.verified_citation_service import (
    generate_verified_citation,
    generate_verified_bibtex
)

from backend.services.publication_integrity_service import (
    check_publication_integrity
)

from backend.services.export_service import (
    export_document,
    export_bibtex
)

from backend.services.paper_service import normalize_doi


router = APIRouter(prefix="/api/v1")


# ENDPOINT 1: Academic research paper search
@router.post(
    "/research/search",
    tags=["Research"]
)
def search_papers(request: ResearchSearchRequest):

    try:

        return search_research_papers(
            **request.model_dump()
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Research search failed."
        )


# ENDPOINT 2: Academic source availability
@router.get(
    "/research/sources",
    tags=["Research"]
)
def get_sources():

    sources = []

    for name in RESEARCH_SOURCES:

        status = "configured"

        if (
            name == "CORE"
            and not os.getenv("CORE_API_KEY")
        ):

            status = "credentials_required"

        elif (
            name == "Semantic Scholar"
            and not os.getenv(
                "SEMANTIC_SCHOLAR_API_KEY"
            )
        ):

            status = "rate_limited_access"

        sources.append({

            "name": name,

            "configuration_status": status

        })

    return {

        "total_sources": len(sources),

        "sources": sources

    }


# ENDPOINT 3: Available publishers
@router.get(
    "/research/publishers",
    tags=["Research"]
)
def get_publishers():

    return {

        "publishers": get_available_publishers()

    }


# ENDPOINT 4: Citation metadata verification
@router.post(
    "/citations/verify",
    tags=["Citations"]
)
def verify_citation(request: DOIRequest):

    try:

        return verify_citation_metadata(
            request.doi
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail="Citation verification failed."
        )


# ENDPOINT 5: Verified citation generation
@router.post(
    "/citations/generate",
    tags=["Citations"]
)
def generate_citation(request: CitationRequest):

    try:

        # Verify metadata on the backend
        verification = verify_citation_metadata(
            request.doi
        )

        if verification.status != "verified":

            raise HTTPException(
                status_code=422,
                detail={
                    "message": (
                        "Citation requires verified metadata."
                    ),
                    "verification_status": verification.status
                }
            )

        if request.style == "bibtex":

            citation = generate_verified_bibtex(
                verification
            )

        else:

            citation = generate_verified_citation(

                verification,

                style=request.style,

                output_format=request.output_format

            )

        return {

            "doi": verification.doi,

            "style": request.style,

            "citation": citation,

            "verification_status": verification.status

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
            detail="Citation generation failed."
        )


# ENDPOINT 6: Retraction and correction screening
@router.post(
    "/integrity/check",
    tags=["Publication Integrity"]
)
def check_integrity(request: DOIRequest):

    try:

        return check_publication_integrity(
            request.doi
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail="Publication integrity check failed."
        )


# ENDPOINT 7: PDF and DOCX downloads
@router.post(
    "/export/document",
    tags=["Exports"]
)
def download_document(
    request: DocumentExportRequest
):

    try:

        result = export_document(

            title=request.title,

            content=request.content,

            file_format=request.file_format

        )

        return Response(

            content=result["content"],

            media_type=result["media_type"],

            headers={

                "Content-Disposition": (
                    f'attachment; filename="{result["filename"]}"'
                )

            }

        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Document export failed."
        )


# ENDPOINT 8: Verified BibTeX downloads
@router.post(
    "/export/bibtex",
    tags=["Exports"]
)
def download_bibtex(
    request: BibtexExportRequest
):

    try:

        verifications = []

        # Remove duplicate DOI requests
        unique_dois = list(dict.fromkeys(

            normalize_doi(doi)
            for doi in request.dois

        ))

        for doi in unique_dois:

            verification = verify_citation_metadata(
                doi
            )

            if verification.status != "verified":

                raise HTTPException(

                    status_code=422,

                    detail={

                        "message": (
                            "Unverified reference cannot be exported."
                        ),

                        "doi": doi,

                        "status": verification.status

                    }

                )

            verifications.append(
                verification
            )

        content = export_bibtex(
            verifications
        )

        return Response(

            content=content,

            media_type="application/x-bibtex",

            headers={

                "Content-Disposition": (
                    'attachment; filename="references.bib"'
                )

            }

        )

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
            detail="BibTeX export failed."
        )