import enum


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, enum.Enum):
    NEW = "new"
    INVESTIGATING = "investigating"
    CONFIRMED = "confirmed"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"


class DetectionStatus(str, enum.Enum):
    NEW = "new"
    CORRELATED = "correlated"
    DISMISSED = "dismissed"


class DeviceStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"


class DetectionMethod(str, enum.Enum):
    RULE = "rule"
    ML = "ml"


class TrafficSource(str, enum.Enum):
    """Distinguishes where a flow/event originated — never present dataset
    or simulated records as live traffic (spec section 7)."""

    DATASET = "dataset"
    SIMULATED = "simulated"
    LIVE = "live"
