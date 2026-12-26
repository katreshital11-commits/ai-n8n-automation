import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("OMNIOPS_DATABASE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("OMNIOPS_API_KEY", "test-key-that-is-long-enough")
    with TestClient(app) as test_client:
        yield test_client


def headers(key="enquiry-0001"):
    return {"X-API-Key": "test-key-that-is-long-enough", "Idempotency-Key": key}


def sample_payload():
    return {
        "name": "Aarav Sharma",
        "email": "AARAV@example.com",
        "phone": "+91 90000 00000",
        "channel": "website",
        "message": "Need a 2BHK property. Please arrange a site visit this week and share the price.",
        "contact_consent": True,
    }


def test_health_and_dashboard(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/").status_code == 200


def test_api_requires_key(client):
    response = client.get("/api/v1/leads")
    assert response.status_code == 401


def test_create_lead_and_normalise_fields(client):
    response = client.post("/api/v1/leads", json=sample_payload(), headers=headers())
    assert response.status_code == 200
    body = response.json()
    assert body["duplicate"] is False
    assert body["lead"]["email"] == "aarav@example.com"
    assert body["lead"]["priority"] == "high"


def test_same_idempotency_key_returns_existing_lead(client):
    first = client.post("/api/v1/leads", json=sample_payload(), headers=headers())
    second = client.post("/api/v1/leads", json=sample_payload(), headers=headers())
    assert first.json()["lead"]["id"] == second.json()["lead"]["id"]
    assert second.json()["duplicate"] is True


def test_reused_key_with_different_payload_conflicts(client):
    client.post("/api/v1/leads", json=sample_payload(), headers=headers())
    changed = sample_payload()
    changed["message"] = "Different enquiry for another property."
    response = client.post("/api/v1/leads", json=changed, headers=headers())
    assert response.status_code == 409


def test_contact_consent_is_required(client):
    payload = sample_payload()
    payload["contact_consent"] = False
    response = client.post("/api/v1/leads", json=payload, headers=headers())
    assert response.status_code == 422


def test_status_change_is_audited_and_reflected_in_summary(client):
    created = client.post("/api/v1/leads", json=sample_payload(), headers=headers()).json()["lead"]
    response = client.patch(
        f"/api/v1/leads/{created['id']}/status",
        json={"status": "qualified"},
        headers={"X-API-Key": "test-key-that-is-long-enough"},
    )
    assert response.status_code == 200
    assert response.json()["lead"]["status"] == "qualified"
    summary = client.get(
        "/api/v1/dashboard/summary",
        headers={"X-API-Key": "test-key-that-is-long-enough"},
    ).json()
    assert summary["total_leads"] == 1
    assert summary["by_status"]["qualified"] == 1
