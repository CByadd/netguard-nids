"""Controlled traffic simulator: generates flows shaped like known traffic
patterns so the real detection pipeline can be exercised end-to-end without
needing live packet capture. This produces flows only — it never fabricates
a detection or incident directly; everything still passes through
`detection_pipeline.process_window` (spec sections 19/26).
"""

import random
from dataclasses import dataclass


@dataclass
class SimulatedFlow:
    destination_ip: str
    source_port: int
    destination_port: int
    protocol: str
    packet_count: int
    byte_count: int
    duration: float
    connection_state: str | None = None


def _ephemeral_port(rng: random.Random) -> int:
    return rng.randint(1024, 65535)


def _normal_traffic(rng: random.Random) -> list[SimulatedFlow]:
    return [
        SimulatedFlow(
            "10.0.0.5", _ephemeral_port(rng), 443, "TCP", rng.randint(3, 8), rng.randint(300, 900),
            round(rng.uniform(0.2, 2.0), 2), "ESTABLISHED",
        )
        for _ in range(rng.randint(2, 4))
    ]


def _port_scan(rng: random.Random) -> list[SimulatedFlow]:
    ports = rng.sample(range(1, 4000), rng.randint(20, 60))
    source_port = _ephemeral_port(rng)  # a scan typically reuses one source port per sweep
    return [
        SimulatedFlow("10.0.0.9", source_port, port, "TCP", 1, rng.randint(40, 80), 0.01, "S0")
        for port in ports
    ]


def _connection_flood(rng: random.Random) -> list[SimulatedFlow]:
    return [
        SimulatedFlow(
            "10.0.0.20", _ephemeral_port(rng), 80, "TCP", rng.randint(2, 4), rng.randint(150, 300), 0.02, "ESTABLISHED"
        )
        for _ in range(rng.randint(60, 150))
    ]


def _repeated_failed_connections(rng: random.Random) -> list[SimulatedFlow]:
    return [
        SimulatedFlow(
            "10.0.0.30", _ephemeral_port(rng), 22, "TCP", rng.randint(3, 6), rng.randint(200, 400),
            round(rng.uniform(0.2, 1.0), 2), "REJ",
        )
        for _ in range(rng.randint(10, 25))
    ]


def _traffic_anomaly(rng: random.Random) -> list[SimulatedFlow]:
    # High packet/byte rate on an unusual port, without matching a
    # specific rule signature — exercises the ML/anomaly path rather than
    # a named rule.
    return [
        SimulatedFlow(
            "10.0.0.40", _ephemeral_port(rng), 5000, "UDP", rng.randint(20, 40), rng.randint(1000, 2000), 0.01, "ESTABLISHED"
        )
        for _ in range(rng.randint(30, 60))
    ]


SCENARIOS = {
    "normal": _normal_traffic,
    "port_scan": _port_scan,
    "connection_flood": _connection_flood,
    "repeated_failed_connections": _repeated_failed_connections,
    "traffic_anomaly": _traffic_anomaly,
}


def generate_scenario(scenario: str, seed: int | None = None) -> tuple[str, list[SimulatedFlow]]:
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario '{scenario}'. Supported: {sorted(SCENARIOS)}")
    rng = random.Random(seed)
    source_ip = f"192.168.1.{rng.randint(2, 254)}"
    return source_ip, SCENARIOS[scenario](rng)
