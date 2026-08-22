from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import DeviceStatus


class DeviceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ip_address: str
    hostname: str | None
    mac_address: str | None
    device_type: str | None
    first_seen: datetime
    last_seen: datetime
    status: DeviceStatus
