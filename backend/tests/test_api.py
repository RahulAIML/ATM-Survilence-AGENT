"""Integration tests for the AwareX API (LLM and heavy CV models not required)."""


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["service"] == "AwareX"


def test_health_reports_capabilities(client):
    response = client.get("/api/v1/system/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "operational"
    assert "detectors" in body["capabilities"]
    assert "knowledge_base" in body["capabilities"]


def test_auth_login_seeded_admin(client):
    response = client.post("/api/v1/auth/login",
                           json={"email": "admin@example.com", "password": "admin1234"})
    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["user"]["role"] == "admin"


def test_auth_login_wrong_password(client):
    response = client.post("/api/v1/auth/login",
                           json={"email": "admin@example.com", "password": "wrong"})
    assert response.status_code == 401


def test_camera_crud(client):
    created = client.post("/api/v1/cameras", json={
        "name": "Test Cam", "source_type": "rtsp",
        "source": "rtsp://example/stream", "location": "lab",
        "enabled": False,
        "zones": [{"name": "door", "polygon": [[0.1, 0.1], [0.5, 0.1], [0.5, 0.5]]}],
    })
    assert created.status_code == 201
    camera = created.json()
    assert camera["running"] is False

    listed = client.get("/api/v1/cameras").json()
    assert any(c["id"] == camera["id"] for c in listed)

    patched = client.patch(f"/api/v1/cameras/{camera['id']}", json={"location": "gate"})
    assert patched.json()["location"] == "gate"

    deleted = client.delete(f"/api/v1/cameras/{camera['id']}")
    assert deleted.status_code == 204


def test_threat_config_roundtrip(client):
    config = client.get("/api/v1/system/threat-config").json()
    assert "weights" in config
    updated = client.put("/api/v1/system/threat-config",
                         json={"weights": {"loitering": 17.5}})
    assert updated.status_code == 200
    assert updated.json()["weights"]["loitering"] == 17.5


def test_incident_list_and_404(client):
    assert client.get("/api/v1/incidents").status_code == 200
    assert client.get("/api/v1/incidents/999999").status_code == 404


def test_analytics(client):
    body = client.get("/api/v1/incidents/analytics").json()
    assert "total_incidents" in body
    assert "incidents_by_level" in body


def test_nl_search_fallback(client):
    response = client.post("/api/v1/search", json={"query": "show all high threat incidents today"})
    assert response.status_code == 200
    body = response.json()
    assert "HIGH" in body["interpretation"]["threat_levels"]
    assert body["interpretation"]["hours_back"] == 24


def test_detect_rejects_non_image(client):
    response = client.post("/api/v1/analysis/detect",
                           files={"file": ("x.jpg", b"not-an-image", "image/jpeg")})
    assert response.status_code == 400


def test_legacy_history_endpoint(client):
    assert client.get("/history").status_code == 200
