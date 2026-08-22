from dataclasses import dataclass
from datetime import datetime, timezone

from app.models import Incident, NetworkFlow
from app.models.enums import IncidentStatus, TrafficSource
from app.services.detection_pipeline import process_window

NOW = datetime.now(timezone.utc)


@dataclass
class Flow:
    destination_ip: str
    destination_port: int
    protocol: str
    packet_count: int
    byte_count: int
    duration: float
    connection_state: str | None = None
    source_port: int = 51000


def port_scan_flows(n_ports=40):
    return [
        Flow("10.0.0.9", port, "TCP", 1, 60, 0.01, connection_state="S0")
        for port in range(1, n_ports + 1)
    ]


def seed_incident(db_session):
    return process_window(
        db_session, "10.0.0.50", port_scan_flows(), window_seconds=2.0, observed_at=NOW
    )


def seed_flow(db_session):
    flow = NetworkFlow(
        timestamp=NOW,
        source_ip="10.0.0.60",
        destination_ip="10.0.0.61",
        source_port=51000,
        destination_port=443,
        protocol="TCP",
        packet_count=5,
        byte_count=500,
        duration=1.0,
        source=TrafficSource.SIMULATED,
    )
    db_session.add(flow)
    db_session.commit()
    return flow


def test_health_endpoint(client):
    response = client.get("/api/system/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_summary_reflects_seeded_incident(client, db_session):
    seed_incident(db_session)

    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["open_incidents"] >= 1
    assert len(body["recent_detections"]) >= 1
    assert any(t["attack_type"] == "reconnaissance" for t in body["threat_distribution"])


def test_traffic_listing(client, db_session):
    seed_flow(db_session)

    response = client.get("/api/traffic")
    assert response.status_code == 200
    flows = response.json()
    assert any(f["source_ip"] == "10.0.0.60" for f in flows)


def test_traffic_filter_by_source_ip(client, db_session):
    seed_flow(db_session)

    response = client.get("/api/traffic", params={"source_ip": "10.0.0.60"})
    assert all(f["source_ip"] == "10.0.0.60" for f in response.json())

    response = client.get("/api/traffic", params={"source_ip": "9.9.9.9"})
    assert response.json() == []


def test_detections_list_and_get(client, db_session):
    seed_incident(db_session)

    listing = client.get("/api/detections")
    assert listing.status_code == 200
    detections = listing.json()
    assert len(detections) >= 1

    detail = client.get(f"/api/detections/{detections[0]['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == detections[0]["id"]


def test_get_detection_404(client):
    response = client.get("/api/detections/99999")
    assert response.status_code == 404


def test_incidents_list_and_detail(client, db_session):
    incident = seed_incident(db_session)

    listing = client.get("/api/incidents")
    assert listing.status_code == 200
    assert any(i["id"] == incident.id for i in listing.json())

    detail = client.get(f"/api/incidents/{incident.id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["incident_number"] == incident.incident_number
    assert len(body["evidence"]) >= 1
    assert len(body["timeline"]) >= 2
    assert "rule" in body["detection_methods"]


def test_incident_status_patch_valid_transition(client, db_session):
    incident = seed_incident(db_session)

    response = client.patch(f"/api/incidents/{incident.id}", json={"status": "investigating"})
    assert response.status_code == 200
    assert response.json()["status"] == "investigating"


def test_incident_status_patch_invalid_transition_returns_409(client, db_session):
    incident = seed_incident(db_session)

    response = client.patch(f"/api/incidents/{incident.id}", json={"status": "resolved"})
    assert response.status_code == 409


def test_incident_404(client):
    response = client.get("/api/incidents/99999")
    assert response.status_code == 404


def test_devices_listing(client, db_session):
    seed_incident(db_session)

    response = client.get("/api/devices")
    assert response.status_code == 200
    ips = {d["ip_address"] for d in response.json()}
    assert "10.0.0.50" in ips  # the source
    assert "10.0.0.9" in ips  # the destination


def test_models_listing_reads_real_trained_metadata(client):
    response = client.get("/api/models")
    assert response.status_code == 200
    body = response.json()
    names = {m["model_name"] for m in body}
    assert {"random_forest", "isolation_forest"} <= names
    for model in body:
        assert "evaluation_metrics" in model


def test_rules_listing(client):
    response = client.get("/api/rules")
    assert response.status_code == 200
    rule_ids = {r["rule_id"] for r in response.json()}
    assert "RULE-PORT-SCAN" in rule_ids


def test_websocket_connects_and_disconnects(client):
    with client.websocket_connect("/api/ws/events") as websocket:
        websocket.close()
