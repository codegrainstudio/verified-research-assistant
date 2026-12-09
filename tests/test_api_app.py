from fastapi.testclient import TestClient

from backend.api.app import app


# Initialize API test client
client = TestClient(app)


# STEP 1: Test root endpoint
response = client.get("/")

assert response.status_code == 200

data = response.json()

assert data["status"] == "running"

assert data["version"] == "1.0.0"

print("Root endpoint: PASS")


# STEP 2: Test API health
response = client.get("/api/v1/health")

assert response.status_code == 200

assert response.json()["status"] == "healthy"

print("Health check endpoint: PASS")


# STEP 3: Test capabilities endpoint
response = client.get("/api/v1/capabilities")

assert response.status_code == 200

data = response.json()

assert "Document Auditing" in data["features"]

assert "APA" in data["supported_citation_styles"]

assert "PDF" in data["supported_export_formats"]

print("Capabilities endpoint: PASS")


# STEP 4: Test Swagger documentation
response = client.get("/docs")

assert response.status_code == 200

print("Swagger documentation: PASS")


# STEP 5: Test OpenAPI schema
response = client.get("/openapi.json")

assert response.status_code == 200

assert "/api/v1/health" in response.json()["paths"]

print("OpenAPI schema: PASS")


# STEP 6: Test allowed frontend origin
response = client.options(

    "/api/v1/health",

    headers={

        "Origin": "http://localhost:5173",

        "Access-Control-Request-Method": "GET"

    }

)

assert response.status_code == 200

assert response.headers.get(

    "access-control-allow-origin"

) == "http://localhost:5173"

print("Allowed frontend origin: PASS")


# STEP 7: Reject unauthorized frontend origin
response = client.options(

    "/api/v1/health",

    headers={

        "Origin": "https://unauthorized.example",

        "Access-Control-Request-Method": "GET"

    }

)

assert response.status_code == 400

assert "access-control-allow-origin" not in response.headers

print("Unauthorized origin protection: PASS")


# STEP 8: Test nonexistent endpoint
response = client.get("/api/v1/invalid")

assert response.status_code == 404

print("Invalid endpoint handling: PASS")


print("\nFastAPI initialization tests passed!")