from fastapi.testclient import TestClient
from app.api.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_interview_validates_required_fields():
    response = client.post("/api/interviews", json={"candidate_name": "", "target_role": "Developer"})
    assert response.status_code == 422
