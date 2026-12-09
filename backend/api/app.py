from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from dotenv import load_dotenv

from datetime import datetime, timezone


# STEP 1: Load environment variables
load_dotenv()


# STEP 2: Initialize the FastAPI application
app = FastAPI(

    title="Verified Research Assistant API",

    description=(
        "An evidence-based multi-agent research "
        "assistant with academic paper discovery, "
        "systematic literature reviews, document auditing, "
        "citation verification and human approval."
    ),

    version="1.0.0",

    docs_url="/docs",

    redoc_url="/redoc"

)


# STEP 3: Define allowed frontend origins
ALLOWED_ORIGINS = [

    "http://localhost:5173",

    "http://127.0.0.1:5173"

]


# STEP 4: Configure secure development CORS
app.add_middleware(

    CORSMiddleware,

    allow_origins=ALLOWED_ORIGINS,

    allow_credentials=False,

    allow_methods=[

        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS"

    ],

    allow_headers=[

        "Content-Type",
        "Authorization"

    ],

    expose_headers=[

        "Content-Disposition"

    ]

)


# STEP 5: Root endpoint
@app.get("/", tags=["System"])
def root():

    """Return basic application information."""

    return {

        "application": "Verified Research Assistant",

        "version": "1.0.0",

        "status": "running",

        "documentation": "/docs"

    }


# STEP 6: Health check endpoint
@app.get("/api/v1/health", tags=["System"])
def health_check():

    """Confirm the API server is operational."""

    return {

        "status": "healthy",

        "service": "Verified Research Assistant",

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()

    }


# STEP 7: Application capabilities
@app.get("/api/v1/capabilities", tags=["System"])
def get_capabilities():

    """Return planned application capabilities."""

    return {

        "features": [

            "Academic Paper Search",

            "Multi-Agent Research Assistant",

            "Evidence-Based Claim Verification",

            "PDF Question Answering",

            "Systematic Literature Review",

            "Document Auditing",

            "Human-in-the-Loop Approval",

            "Research Library",

            "Verified Citation Generation",

            "PDF Export",

            "DOCX Export",

            "BibTeX Export"

        ],

        "supported_citation_styles": [

            "APA",

            "IEEE",

            "BibTeX"

        ],

        "supported_export_formats": [

            "PDF",

            "DOCX",

            "BibTeX"

        ],

        "integration_status": "in_progress"

    }
    
    # Register research and citation API routes
from backend.api.research_routes import router

app.include_router(router)

from backend.api.library_routes import (
    router as library_router
)

app.include_router(library_router)

from backend.api.workflow_routes import (
    router as workflow_router
)

app.include_router(workflow_router)

from backend.api.document_routes import (
    router as document_router
)

from backend.api.slr_routes import (
    router as slr_router
)

from backend.api.audit_routes import (
    router as audit_router
)

app.include_router(document_router)

app.include_router(slr_router)

app.include_router(audit_router)

import time

from fastapi import Request

from backend.api.analytics_routes import (
    router as analytics_router
)

from backend.services.performance_service import (
    record_request
)


app.include_router(analytics_router)


# Automatically measure API requests
@app.middleware("http")
async def monitor_api_performance(
    request: Request,
    call_next
):

    start_time = time.perf_counter()

    status_code = 500

    try:

        response = await call_next(request)

        status_code = response.status_code

        return response

    finally:

        # Use route templates rather than private session IDs
        route = request.scope.get("route")

        endpoint = getattr(
            route,
            "path",
            "unmatched"
        )

        # Exclude monitoring itself from measurements
        if endpoint != "/api/v1/analytics/performance":

            record_request(

                method=request.method,

                endpoint=endpoint,

                status_code=status_code,

                duration=(
                    time.perf_counter()
                    - start_time
                )

            )