"""Reproducible synthetic training data for the ML layer.

There is no real labeled dataset (CIC-IDS2017 etc.) bundled with this
project — those are multi-GB downloads under their own license terms. This
module generates feature-space samples shaped like each attack category's
known signature (same thresholds the rule engine uses, since both describe
the same real phenomena) so the training pipeline is genuinely exercised
and reproducible (fixed seed), not faked.

LIMITATION: metrics computed on this data describe how well a model
separates these synthetic shapes, not real-world accuracy. Documented in
ml/evaluation and the ML docs — never quote these numbers as real-world
performance.
"""

from dataclasses import dataclass, field
from typing import NamedTuple

import numpy as np

CLASSES = ["normal", "port_scan", "brute_force", "dos"]


@dataclass
class SyntheticFeatures:
    """Mirrors app.services.feature_extraction.TrafficFeatureSet's shape so
    ml.preprocessing.vectorize() can consume it without ml/ depending on
    backend/."""

    packets_per_second: float
    bytes_per_second: float
    unique_destination_ports: int
    unique_destination_addresses: int
    failed_connection_ratio: float
    connection_frequency: float
    flow_duration: float
    protocol_distribution: dict = field(default_factory=dict)


class Sample(NamedTuple):
    features: SyntheticFeatures
    label: str


def _protocol_mix(rng: np.random.Generator, tcp_bias: float) -> dict:
    tcp = float(np.clip(rng.normal(tcp_bias, 0.05), 0.0, 1.0))
    return {"TCP": tcp, "UDP": round(1.0 - tcp, 3)}


def _normal(rng: np.random.Generator) -> SyntheticFeatures:
    pps = rng.uniform(0.5, 8.0)
    return SyntheticFeatures(
        packets_per_second=pps,
        bytes_per_second=pps * rng.uniform(50, 150),
        unique_destination_ports=int(rng.integers(1, 7)),
        unique_destination_addresses=int(rng.integers(1, 3)),
        failed_connection_ratio=rng.uniform(0.0, 0.2),
        connection_frequency=rng.uniform(0.1, 3.5),
        flow_duration=rng.uniform(0.1, 5.0),
        protocol_distribution=_protocol_mix(rng, 0.75),
    )


def _port_scan(rng: np.random.Generator) -> SyntheticFeatures:
    pps = rng.uniform(3.0, 50.0)
    return SyntheticFeatures(
        packets_per_second=pps,
        bytes_per_second=pps * rng.uniform(40, 80),
        unique_destination_ports=int(rng.integers(5, 200)),
        unique_destination_addresses=int(rng.integers(1, 3)),
        failed_connection_ratio=rng.uniform(0.3, 0.95),
        connection_frequency=rng.uniform(3.0, 50.0),
        flow_duration=rng.uniform(0.01, 0.6),
        protocol_distribution=_protocol_mix(rng, 0.9),
    )


def _brute_force(rng: np.random.Generator) -> SyntheticFeatures:
    pps = rng.uniform(0.8, 10.0)
    return SyntheticFeatures(
        packets_per_second=pps,
        bytes_per_second=pps * rng.uniform(60, 120),
        unique_destination_ports=int(rng.integers(1, 4)),
        unique_destination_addresses=1,
        failed_connection_ratio=rng.uniform(0.35, 0.95),
        connection_frequency=rng.uniform(0.5, 12.0),
        flow_duration=rng.uniform(0.2, 3.0),
        protocol_distribution=_protocol_mix(rng, 0.95),
    )


def _dos(rng: np.random.Generator) -> SyntheticFeatures:
    pps = rng.uniform(15.0, 500.0)
    return SyntheticFeatures(
        packets_per_second=pps,
        bytes_per_second=pps * rng.uniform(30, 70),
        unique_destination_ports=int(rng.integers(1, 3)),
        unique_destination_addresses=1,
        failed_connection_ratio=rng.uniform(0.0, 0.4),
        connection_frequency=rng.uniform(10.0, 200.0),
        flow_duration=rng.uniform(0.01, 0.3),
        protocol_distribution=_protocol_mix(rng, 0.7),
    )


_GENERATORS = {
    "normal": _normal,
    "port_scan": _port_scan,
    "brute_force": _brute_force,
    "dos": _dos,
}


def generate_dataset(n_per_class: int = 250, seed: int = 42) -> list[Sample]:
    """Deterministic given the same seed — reproducibility requirement."""
    rng = np.random.default_rng(seed)
    samples = []
    for label in CLASSES:
        generator = _GENERATORS[label]
        for _ in range(n_per_class):
            samples.append(Sample(features=generator(rng), label=label))
    rng.shuffle(samples)  # type: ignore[arg-type]
    return samples
