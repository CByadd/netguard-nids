from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base, Device, Incident
from app.models.enums import DeviceStatus, IncidentStatus, Severity


def test_models_create_and_query_roundtrip():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    now = datetime.now(timezone.utc)

    with Session(engine) as session:
        session.add(
            Device(
                ip_address="192.168.1.10",
                first_seen=now,
                last_seen=now,
                status=DeviceStatus.ONLINE,
            )
        )
        session.add(
            Incident(
                incident_number="INC-00001",
                title="Test incident",
                attack_type="port_scan",
                source="192.168.1.10",
                target="192.168.1.20",
                severity=Severity.HIGH,
                confidence=0.9,
                risk_score=80.0,
                status=IncidentStatus.NEW,
                first_seen=now,
                last_seen=now,
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()

        device = session.query(Device).filter_by(ip_address="192.168.1.10").one()
        assert device.status == DeviceStatus.ONLINE

        incident = session.query(Incident).filter_by(incident_number="INC-00001").one()
        assert incident.severity == Severity.HIGH
        assert incident.status == IncidentStatus.NEW
