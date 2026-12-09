from uuid import uuid4

from fastapi.testclient import TestClient

from backend.api.app import app

from backend.services.performance_service import (
    reset_performance_metrics
)


client = TestClient(app)

reset_performance_metrics()


# STEP 1: Test basic performance tracking
response = client.get("/api/v1/health")

assert response.status_code == 200

response = client.get("/invalid-test-route")

assert response.status_code == 404

response = client.get(
    "/api/v1/analytics/performance"
)

assert response.status_code == 200

metrics = response.json()

assert metrics["api"]["total_requests"] >= 2

assert metrics["api"]["failed_requests"] >= 1

print("API performance monitoring: PASS")

print("Failed request tracking: PASS")


# STEP 2: Validate cache statistics
assert "cache_hits" in metrics["integrity_cache"]

assert "cache_misses" in metrics["integrity_cache"]

assert "hit_rate" in metrics["integrity_cache"]

print("Cache statistics endpoint: PASS")


# STEP 3: Generate an actual citation network
response = client.post(

    "/api/v1/analytics/citation-network",

    json={

        "doi": "10.1038/nature14539",

        "limit": 5

    }

)

assert response.status_code == 200, response.text

graph = response.json()

assert graph["status"] == "success", graph["errors"]

assert graph["total_nodes"] > 1

assert graph["total_edges"] > 0

assert graph["total_nodes"] <= 11

node_ids = {

    node["id"]

    for node in graph["nodes"]

}

# Validate that every relationship connects real graph nodes
for edge in graph["edges"]:

    assert edge["source"] in node_ids

    assert edge["target"] in node_ids

    assert edge["relationship"] == "cites"


central = graph["central_paper_id"]

assert any(

    node["id"] == central

    and node["role"] == "central"

    for node in graph["nodes"]

)

print("Real citation network retrieval: PASS")

print("Graph node and edge validation: PASS")

print("Graph size protection: PASS")

print("\nCitation graph nodes:", graph["total_nodes"])

print("Citation graph edges:", graph["total_edges"])


# STEP 4: Validate invalid DOI protection
response = client.post(

    "/api/v1/analytics/citation-network",

    json={

        "doi": "invalid-doi",

        "limit": 5

    }

)

assert response.status_code == 400

print("Invalid DOI protection: PASS")


# STEP 5: Missing workflow protection
response = client.get(

    f"/api/v1/analytics/workflow/{uuid4()}"

)

assert response.status_code == 404

print("Missing workflow analytics protection: PASS")


print("\nAnalytics API integration tests passed!")