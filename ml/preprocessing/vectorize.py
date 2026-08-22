"""Turns a TrafficFeatureSet into the fixed-width numeric vector scikit-learn
models expect. This is the one place that mapping happens — training and
inference both call `vectorize()` so the feature order can never drift
between the two (train/serve skew).
"""

# Order matters: models are trained against this exact sequence, and it's
# saved in each model's metadata so a mismatch is detectable, not silent.
FEATURE_NAMES = [
    "packets_per_second",
    "bytes_per_second",
    "unique_destination_ports",
    "unique_destination_addresses",
    "failed_connection_ratio",
    "connection_frequency",
    "flow_duration",
    "tcp_ratio",
    "udp_ratio",
    "other_protocol_ratio",
]


def vectorize(features) -> list[float]:
    """`features` is a TrafficFeatureSet (or anything with the same
    attributes) — kept structurally typed to avoid ml/ depending on backend/.
    """
    protocol_distribution = features.protocol_distribution or {}
    tcp_ratio = protocol_distribution.get("TCP", 0.0)
    udp_ratio = protocol_distribution.get("UDP", 0.0)
    other_ratio = max(0.0, 1.0 - tcp_ratio - udp_ratio)

    return [
        features.packets_per_second,
        features.bytes_per_second,
        float(features.unique_destination_ports),
        float(features.unique_destination_addresses),
        features.failed_connection_ratio,
        features.connection_frequency,
        features.flow_duration,
        tcp_ratio,
        udp_ratio,
        other_ratio,
    ]
