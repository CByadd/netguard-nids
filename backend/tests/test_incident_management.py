from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base
from app.models.enums import IncidentStatus, Severity
from app.services.incident_management import (
    InvalidStatusTransition,
    add_evidence,
    create_incident,
    find_open_incident_for_source,
    touch_last_seen,
    update_status,
)

NOW = datetime.now(timezone.utc)


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def make_incident(db, **overrides):
    defaults = dict(
        title="Potential Port Scanning Activity",
        attack_type="reconnaissance",
        source="10.0.0.1",
        target="10.0.0.2",
        severity=Severity.HIGH,
        confidence=0.9,
        risk_score=80.0,
        first_seen=NOW,
        last_seen=NOW,
    )
    defaults.update(overrides)
    return create_incident(db, **defaults)


def test_create_incident_assigns_formatted_number(db):
    incident = make_incident(db)
    assert incident.incident_number == f"INC-{incident.id:05d}"
    assert incident.status == IncidentStatus.NEW


def test_add_evidence_links_to_incident(db):
    incident = make_incident(db)
    evidence = add_evidence(db, incident, event_id=1, evidence_type="rule", description="43 ports")
    assert evidence.incident_id == incident.id


def test_touch_last_seen_only_extends_forward(db):
    # SQLite doesn't preserve tzinfo through the ORM round-trip (Postgres
    # does) — compare naively here since that's a SQLite test-backend
    # quirk, not a real bug (see incident_management._as_utc).
    incident = make_incident(db)
    earlier = NOW - timedelta(minutes=5)
    touch_last_seen(db, incident, earlier)
    assert incident.last_seen.replace(tzinfo=None) == NOW.replace(tzinfo=None)

    later = NOW + timedelta(minutes=5)
    touch_last_seen(db, incident, later)
    assert incident.last_seen.replace(tzinfo=None) == later.replace(tzinfo=None)


def test_valid_status_transition_succeeds(db):
    incident = make_incident(db)
    updated = update_status(db, incident, IncidentStatus.INVESTIGATING)
    assert updated.status == IncidentStatus.INVESTIGATING


def test_invalid_status_transition_raises(db):
    incident = make_incident(db)
    with pytest.raises(InvalidStatusTransition):
        update_status(db, incident, IncidentStatus.RESOLVED)  # NEW -> RESOLVED not allowed


def test_same_status_transition_is_a_noop(db):
    incident = make_incident(db)
    updated = update_status(db, incident, IncidentStatus.NEW)
    assert updated.status == IncidentStatus.NEW


def test_find_open_incident_within_window(db):
    incident = make_incident(db, source="10.0.0.5")
    found = find_open_incident_for_source(db, "10.0.0.5", NOW + timedelta(seconds=30), window_seconds=300)
    assert found is not None
    assert found.id == incident.id


def test_find_open_incident_outside_window_returns_none(db):
    make_incident(db, source="10.0.0.5")
    found = find_open_incident_for_source(
        db, "10.0.0.5", NOW + timedelta(hours=2), window_seconds=300
    )
    assert found is None


def test_find_open_incident_ignores_resolved(db):
    incident = make_incident(db, source="10.0.0.5")
    update_status(db, incident, IncidentStatus.INVESTIGATING)
    update_status(db, incident, IncidentStatus.RESOLVED)

    found = find_open_incident_for_source(db, "10.0.0.5", NOW + timedelta(seconds=30), window_seconds=300)
    assert found is None
