from datetime import datetime

from sqlalchemy.orm import Session

from app.core.time import as_utc
from app.models.device import Device
from app.models.enums import DeviceStatus


def upsert_device(db: Session, ip_address: str, observed_at: datetime) -> Device:
    """Record that `ip_address` was seen at `observed_at`. Devices are
    discovered implicitly from traffic — there's no separate device
    registration step."""
    device = db.query(Device).filter_by(ip_address=ip_address).one_or_none()
    if device is None:
        device = Device(
            ip_address=ip_address,
            first_seen=observed_at,
            last_seen=observed_at,
            status=DeviceStatus.ONLINE,
        )
        db.add(device)
    elif as_utc(observed_at) > as_utc(device.last_seen):
        device.last_seen = observed_at
        device.status = DeviceStatus.ONLINE
    db.commit()
    db.refresh(device)
    return device
