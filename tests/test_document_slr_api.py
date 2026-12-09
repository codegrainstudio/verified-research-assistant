from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from uuid import uuid4

import pymupdf

from fastapi.testclient import TestClient

from backend.api.app import app


client = TestClient(app)


# Validate API registration
schema = client.get("/openapi.json").json()

paths = schema["paths"]

required_paths = [

    "/api/v1/documents/upload",

    "/api/v1/documents/{upload_id}/index",

    "/api/v1/documents/search",

    "/api/v1/slr/prepare",

    "/api/v1/slr/{session_id}/complete",

    "/api/v1/audit/prepare",

    "/api/v1/audit/{session_id}/complete",

    "/api/v1/audit/{session_id}/cancel"

]

for path in required_paths:

    assert path in paths, path

print("Eight API endpoints registered: PASS")


# Generate a real synthetic PDF
with pymupdf.open() as document:

    page = document.new_page()

    page.insert_text(
        (50, 50),
        "Synthetic research document."
    )

    pdf_bytes = document.tobytes()


# Keep uploaded test files separate from real user files
with TemporaryDirectory() as directory:

    with patch(

        "backend.api.document_routes.UPLOAD_DIRECTORY",

        Path(directory)

    ):

        # Test actual PDF upload
        response = client.post(

            "/api/v1/documents/upload",

            files={

                "file": (

                    "test.pdf",

                    pdf_bytes,

                    "application/pdf"

                )

            }

        )

        assert response.status_code == 200

        upload_id = response.json()["upload_id"]

        assert response.json()["total_pages"] == 1

        print("PDF upload endpoint: PASS")


        # Reject invalid PDF
        response = client.post(

            "/api/v1/documents/upload",

            files={

                "file": (

                    "invalid.pdf",

                    b"Invalid PDF content",

                    "application/pdf"

                )

            }

        )

        assert response.status_code == 400

        print("Invalid PDF protection: PASS")


        # Prevent indexing without permission
        response = client.post(

            f"/api/v1/documents/{upload_id}/index",

            json={

                "allow_external_processing": False

            }

        )

        assert response.status_code == 403

        print("Embedding permission protection: PASS")


        # Test indexing endpoint without paid embedding calls
        with patch(

            "backend.api.document_routes.index_pdf",

            return_value={

                "status": "indexed",

                "document_id": "TEST-DOC"

            }

        ):

            response = client.post(

                f"/api/v1/documents/{upload_id}/index",

                json={

                    "allow_external_processing": True

                }

            )

            assert response.status_code == 200

            assert response.json()["status"] == "indexed"

            print("PDF indexing endpoint: PASS")


        # Protect external document processing
        response = client.post(

            "/api/v1/audit/prepare",

            json={

                "upload_id": upload_id,

                "allow_external_search": False

            }

        )

        assert response.status_code == 403

        print("Audit permission protection: PASS")


        # Test audit preparation routing
        with patch(

            "backend.api.audit_routes.prepare_document_audit",

            return_value={

                "status": "awaiting_human_review",

                "audit": {"example": "Mock audit"},

                "evidence_bundles": [],

                "suggestions": []

            }

        ):

            response = client.post(

                "/api/v1/audit/prepare",

                json={

                    "upload_id": upload_id,

                    "allow_external_search": True

                }

            )

            assert response.status_code == 200

            session_id = response.json()["session_id"]

            assert session_id is not None

            print("Audit preparation endpoint: PASS")


        # Cancel pending audit
        response = client.post(

            f"/api/v1/audit/{session_id}/cancel"

        )

        assert response.status_code == 200

        assert response.json()["status"] == "cancelled"

        print("Audit cancellation endpoint: PASS")


        # Prevent repeated review processing
        response = client.post(

            f"/api/v1/audit/{session_id}/cancel"

        )

        assert response.status_code == 409

        print("Duplicate review protection: PASS")


# Test missing SLR session with invalid decision input
response = client.post(

    f"/api/v1/slr/{uuid4()}/complete",

    json={"human_decisions": []}

)

assert response.status_code == 422

print("Empty SLR approval protection: PASS")


print("\nDocument and SLR API integration tests passed!")