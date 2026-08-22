import json

from app.models import Incident
from app.models.enums import Severity


def test_list_scenarios(client):
    response = client.get("/api/simulator/scenarios")
    assert response.status_code == 200
    assert "port_scan" in response.json()


def test_unknown_scenario_returns_404(client):
    response = client.post("/api/simulator/run/not-a-real-scenario")
    assert response.status_code == 404


def test_port_scan_scenario_creates_a_real_incident(client, db_session):
    response = client.post("/api/simulator/run/port_scan")
    assert response.status_code == 200
    body = response.json()
    assert body is not None
    assert body["attack_type"] == "reconnaissance"

    stored = db_session.get(Incident, body["id"])
    assert stored is not None
    assert stored.severity in (Severity.HIGH, Severity.CRITICAL)


def test_normal_scenario_never_produces_a_high_severity_incident(client):
    # The anomaly detector has a small configured false-positive rate (see
    # docs/ml.md), so "normal" traffic occasionally still trips it — that's
    # real model behavior, not a pipeline bug (same reasoning as
    # test_detection_pipeline.py's benign-traffic test).
    response = client.post("/api/simulator/run/normal")
    assert response.status_code == 200
    body = response.json()
    if body is not None:
        assert body["severity"] in ("low", "medium")


def test_simulator_run_broadcasts_over_websocket(client):
    with client.websocket_connect("/api/ws/events") as websocket:
        response = client.post("/api/simulator/run/port_scan")
        assert response.status_code == 200

        message = json.loads(websocket.receive_text())
        assert message["type"] in ("incident.new", "incident.updated")
        assert message["data"]["title"]
