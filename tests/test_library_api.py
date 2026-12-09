from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from functools import partial

from fastapi.testclient import TestClient

from backend.api.app import app

from backend.services.library_service import (
    save_reference,
    list_references,
    get_reference,
    delete_reference
)


client = TestClient(app)

route_module = "backend.api.library_routes"


# Isolated database protects actual saved references
with TemporaryDirectory() as directory:

    database = Path(directory) / "test_library.sqlite3"

    with (
        patch(
            f"{route_module}.save_reference",
            partial(save_reference, database_path=database)
        ),

        patch(
            f"{route_module}.list_references",
            partial(list_references, database_path=database)
        ),

        patch(
            f"{route_module}.get_reference",
            partial(get_reference, database_path=database)
        ),

        patch(
            f"{route_module}.delete_reference",
            partial(delete_reference, database_path=database)
        )
    ):

        paper = {

            "paper_id": "TEST-001",

            "title": "Agentic AI Research",

            "authors": ["Test Author"],

            "year": 2026,

            "doi": "10.0000/test-agentic",

            "source": "Test"

        }

        # Save reference
        response = client.post(

            "/api/v1/library/references",

            json={

                "paper": paper,

                "notes": "Important research paper.",

                "tags": ["AI", "Agents"]

            }

        )

        assert response.status_code == 200

        reference_id = response.json()["reference_id"]

        print("Save reference endpoint: PASS")

        # List references
        response = client.get(
            "/api/v1/library/references"
        )

        assert response.status_code == 200

        assert response.json()["total"] == 1

        print("List references endpoint: PASS")

        # Search reference
        response = client.get(

            "/api/v1/library/references",

            params={"query": "Agentic AI"}

        )

        assert response.json()["total"] == 1

        print("Library search endpoint: PASS")

        # Retrieve individual reference
        response = client.get(

            f"/api/v1/library/references/{reference_id}"

        )

        assert response.status_code == 200

        print("Individual reference endpoint: PASS")

        # Update existing reference
        response = client.post(

            "/api/v1/library/references",

            json={

                "paper": paper,

                "notes": "Updated research notes."

            }

        )

        assert response.status_code == 200

        assert response.json()["notes"] == (
            "Updated research notes."
        )

        assert response.json()["reference_id"] == reference_id

        print("Reference update endpoint: PASS")

        # Remove test reference
        response = client.delete(

            f"/api/v1/library/references/{reference_id}"

        )

        assert response.status_code == 200

        assert response.json()["deleted"] is True

        print("Reference deletion endpoint: PASS")

        # Missing reference handling
        response = client.get(

            f"/api/v1/library/references/{reference_id}"

        )

        assert response.status_code == 404

        print("Missing reference protection: PASS")


print("\nResearch library API tests passed!")