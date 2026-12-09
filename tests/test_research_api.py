from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.api.app import app


client = TestClient(app)


# STEP 1: Health endpoint
response = client.get("/api/v1/health")

assert response.status_code == 200

print("API health: PASS")


# STEP 2: Academic sources
response = client.get(
    "/api/v1/research/sources"
)

assert response.status_code == 200

assert response.json()["total_sources"] == 8

print("Academic sources endpoint: PASS")


# STEP 3: Available publishers
response = client.get(
    "/api/v1/research/publishers"
)

assert response.status_code == 200

assert len(response.json()["publishers"]) > 0

print("Publisher endpoint: PASS")


# STEP 4: Validate a research request
# Mock external APIs to avoid unnecessary requests
with patch(

    "backend.api.research_routes.search_research_papers",

    return_value={

        "status": "success",

        "total_returned": 1,

        "papers": [

            {"title": "Synthetic test research paper"}

        ]

    }

) as mock_search:

    response = client.post(

        "/api/v1/research/search",

        json={

            "query": "artificial intelligence",

            "limit": 5

        }

    )

    assert response.status_code == 200

    assert response.json()["total_returned"] == 1

    mock_search.assert_called_once()

    print("Research search endpoint: PASS")


# STEP 5: Input validation
response = client.post(

    "/api/v1/research/search",

    json={

        "query": "",

        "limit": 100

    }

)

assert response.status_code == 422

print("Input validation: PASS")


# STEP 6: Real citation metadata verification
response = client.post(

    "/api/v1/citations/verify",

    json={

        "doi": "10.1038/nature14539"

    }

)

assert response.status_code == 200

verification = response.json()

assert verification["status"] == "verified"

print("Citation verification endpoint: PASS")


# STEP 7: Citation generation using verified result
from backend.models.citation_schemas import (
    CitationVerificationResult
)

verified_record = (
    CitationVerificationResult.model_validate(
        verification
    )
)

with patch(

    "backend.api.research_routes.verify_citation_metadata",

    return_value=verified_record

):

    response = client.post(

        "/api/v1/citations/generate",

        json={

            "doi": "10.1038/nature14539",

            "style": "apa"

        }

    )

    assert response.status_code == 200

    assert "LeCun" in response.json()["citation"]

    print("Citation generation endpoint: PASS")


    # STEP 8: Verified BibTeX download
    response = client.post(

        "/api/v1/export/bibtex",

        json={

            "dois": ["10.1038/nature14539"]

        }

    )

    assert response.status_code == 200

    assert "@article" in response.text

    print("BibTeX download endpoint: PASS")


# STEP 9: Reject unverified citation generation
with patch(

    "backend.api.research_routes.verify_citation_metadata",

    return_value=verified_record.model_copy(
        update={"status": "conflict"}
    )

):

    response = client.post(

        "/api/v1/citations/generate",

        json={

            "doi": "10.1038/nature14539",

            "style": "apa"

        }

    )

    assert response.status_code == 422

    print("Unverified citation protection: PASS")


# STEP 10: Publication integrity endpoint
response = client.post(

    "/api/v1/integrity/check",

    json={

        "doi": "10.1016/S0140-6736(97)11096-0"

    }

)

assert response.status_code == 200

assert response.json()["status"] == "retracted"

print("Publication integrity endpoint: PASS")


# STEP 11: PDF and Word export downloads
for file_format in ["pdf", "docx"]:

    response = client.post(

        "/api/v1/export/document",

        json={

            "title": "Research API Test",

            "content": "# Introduction\nTest research content.",

            "file_format": file_format

        }

    )

    assert response.status_code == 200

    assert (
        "attachment"
        in response.headers["content-disposition"]
    )

    if file_format == "pdf":

        assert response.content.startswith(b"%PDF")

    else:

        assert response.content.startswith(b"PK")

    print(f"{file_format.upper()} export endpoint: PASS")


print("\nResearch API integration tests passed!")