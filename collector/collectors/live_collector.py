"""Live packet capture collector.

Captures for a fixed window on a given interface, aggregates packets into
per-source-IP flow lists, and feeds them through the exact same detection
pipeline the simulator and dataset ingestion use — no separate "live" code
path that could drift from what's actually tested.

Requires scapy (and, on most platforms, elevated privileges to open a raw
capture handle) — but only this collector process needs that. The API,
dashboard, and every other part of the app run fine without it. If capture
can't start for any reason (scapy missing, no permission, bad interface),
this fails safely: it logs why and stops, it does not crash or silently
fake data (spec section 20).

Usage:
    python collector/collectors/live_collector.py                # auto-picks an interface
    python collector/collectors/live_collector.py --interface eth0
"""

import argparse
import logging
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from scapy.all import IP, TCP, UDP, sniff
    from scapy.error import Scapy_Exception

    SCAPY_AVAILABLE = True
except ImportError:
    SCAPY_AVAILABLE = False


class CollectorUnavailable(Exception):
    """Raised when live capture cannot proceed — missing dependency,
    insufficient permissions, or an unusable interface. Always caught at
    the top level; never left to crash the process."""


FlowKey = tuple[str, str, int, int, str]

# TCP flag sets that indicate a connection never completed a handshake —
# same vocabulary as feature_extraction.FAILED_CONNECTION_STATES.
_SYN_FLAG = "S"
_ACK_FLAG = "A"
_RST_FLAG = "R"


@dataclass
class FlowAccumulator:
    packet_count: int = 0
    byte_count: int = 0
    first_seen: datetime | None = None
    last_seen: datetime | None = None
    flags_seen: set = field(default_factory=set)

    def connection_state(self) -> str | None:
        if not self.flags_seen:
            return None
        if _RST_FLAG in self.flags_seen:
            return "RSTO"
        if _SYN_FLAG in self.flags_seen and _ACK_FLAG not in self.flags_seen:
            return "S0"
        return "ESTABLISHED"

    def duration(self) -> float:
        if self.first_seen is None or self.last_seen is None:
            return 0.0
        return max(0.0, (self.last_seen - self.first_seen).total_seconds())


def _flow_key(pkt) -> FlowKey | None:
    if IP not in pkt:
        return None
    ip = pkt[IP]
    if TCP in pkt:
        return (ip.src, ip.dst, pkt[TCP].sport, pkt[TCP].dport, "TCP")
    if UDP in pkt:
        return (ip.src, ip.dst, pkt[UDP].sport, pkt[UDP].dport, "UDP")
    return None


def _accumulate(pkt, flows: dict[FlowKey, FlowAccumulator]) -> None:
    key = _flow_key(pkt)
    if key is None:
        return

    acc = flows[key]
    now = datetime.now(timezone.utc)
    acc.packet_count += 1
    acc.byte_count += len(pkt)
    acc.first_seen = acc.first_seen or now
    acc.last_seen = now

    if TCP in pkt:
        flags = str(pkt[TCP].flags)
        acc.flags_seen.update(flags)


def _default_interface() -> str:
    from scapy.all import conf

    return conf.iface


def _resolve_interface(interface):
    """None (or the literal 'auto') picks scapy's own default interface —
    the one on the machine's default route — instead of requiring the
    caller to already know an OS-specific device name.

    On Windows, scapy's default interface (conf.iface) is a rich interface
    object, not a plain string — this must stay idempotent when called
    again on an already-resolved value (run() resolves once, then
    capture_flows() resolves again defensively on every loop iteration),
    so only strings are inspected for the 'auto' literal.
    """
    if interface is None:
        pass
    elif isinstance(interface, str):
        if interface.lower() != "auto":
            return interface
    else:
        return interface  # already a resolved (non-string) interface object

    try:
        return _default_interface()
    except Exception as exc:
        raise CollectorUnavailable(f"Could not auto-detect a network interface: {exc}") from exc


def capture_flows(interface: str | None, window_seconds: float) -> dict[FlowKey, FlowAccumulator]:
    """Capture for `window_seconds` on `interface` (None/'auto' picks
    scapy's default). Raises CollectorUnavailable on any failure to start
    capture."""
    if not SCAPY_AVAILABLE:
        raise CollectorUnavailable(
            "scapy is not installed — run `pip install -r collector/requirements.txt`"
        )

    interface = _resolve_interface(interface)
    flows: dict[FlowKey, FlowAccumulator] = defaultdict(FlowAccumulator)
    try:
        sniff(iface=interface, timeout=window_seconds, prn=lambda p: _accumulate(p, flows), store=False)
    except PermissionError as exc:
        raise CollectorUnavailable(
            f"Insufficient permissions to capture on '{interface}' — live capture "
            f"typically needs elevated privileges (root/Administrator or a capture "
            f"capability like Npcap); the rest of the app does not."
        ) from exc
    except OSError as exc:
        raise CollectorUnavailable(f"Could not open interface '{interface}': {exc}") from exc
    except Scapy_Exception as exc:
        raise CollectorUnavailable(str(exc)) from exc
    except RuntimeError as exc:
        # Scapy raises a plain RuntimeError (not OSError/Scapy_Exception) on
        # Windows when Npcap/WinPcap isn't installed — the single most
        # likely first-run failure on a fresh Windows machine, so it gets
        # its own message rather than falling through uncaught.
        raise CollectorUnavailable(
            f"Could not start capture on '{interface}': {exc}. On Windows this "
            f"usually means Npcap isn't installed — see https://npcap.com/#download "
            f"(check 'Install Npcap in WinPcap API-compatible mode')."
        ) from exc

    return flows


def group_by_source(flows: dict[FlowKey, FlowAccumulator]) -> dict[str, list]:
    """Groups accumulated flows by source IP into FlowLike-shaped objects
    (matching app.services.feature_extraction.FlowLike) for process_window."""
    from dataclasses import dataclass as _dataclass

    @_dataclass
    class LiveFlow:
        destination_ip: str
        source_port: int
        destination_port: int
        protocol: str
        packet_count: int
        byte_count: int
        duration: float
        connection_state: str | None

    by_source: dict[str, list] = defaultdict(list)
    for (src, dst, sport, dport, proto), acc in flows.items():
        by_source[src].append(
            LiveFlow(
                destination_ip=dst,
                source_port=sport,
                destination_port=dport,
                protocol=proto,
                packet_count=acc.packet_count,
                byte_count=acc.byte_count,
                duration=acc.duration(),
                connection_state=acc.connection_state(),
            )
        )
    return by_source


def run(interface: str | None, window_seconds: float = 5.0) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

    from app.database.session import SessionLocal
    from app.models.enums import TrafficSource
    from app.services.detection_pipeline import process_window

    try:
        resolved_interface = _resolve_interface(interface)
    except CollectorUnavailable as exc:
        logger.error("Live capture unavailable, stopping collector: %s", exc)
        return

    logger.info("Starting live capture on '%s' (%.1fs windows)", resolved_interface, window_seconds)
    while True:
        try:
            flows = capture_flows(resolved_interface, window_seconds)
        except CollectorUnavailable as exc:
            logger.error("Live capture unavailable, stopping collector: %s", exc)
            logger.error("The rest of the application is unaffected — this process only feeds live telemetry.")
            return

        observed_at = datetime.now(timezone.utc)
        db = SessionLocal()
        try:
            for source_ip, source_flows in group_by_source(flows).items():
                process_window(
                    db, source_ip, source_flows, window_seconds, observed_at,
                    traffic_source=TrafficSource.LIVE,
                )
        finally:
            db.close()


def list_interfaces() -> None:
    """Prints every interface scapy can see, with its IP(s) — auto-detection
    (conf.iface / conf.route) picks a single "default" interface, but on a
    machine with several real + virtual adapters (VPN, Docker, WSL, a
    disconnected Wi-Fi card that's still nominally "up") that guess can be
    wrong. This gives an easy way to find the right one to pass explicitly.
    """
    if not SCAPY_AVAILABLE:
        print("scapy is not installed — run `pip install -r collector/requirements.txt`")
        return

    from scapy.all import get_if_list

    try:
        from scapy.arch.windows import get_windows_if_list

        for iface in get_windows_if_list():
            print(f"{iface.get('name')!r}  ips={iface.get('ips')}")
    except ImportError:
        for name in get_if_list():
            print(repr(name))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--interface",
        default=None,
        help="Network interface to capture on. Omit or pass 'auto' to use "
        "scapy's default (the interface on the machine's default route) — "
        "if that picks the wrong one, run with --list-interfaces to see "
        "your options and pass the right name explicitly.",
    )
    parser.add_argument("--window-seconds", type=float, default=5.0)
    parser.add_argument(
        "--list-interfaces",
        action="store_true",
        help="List available network interfaces (with their IPs) and exit.",
    )
    args = parser.parse_args()

    if args.list_interfaces:
        list_interfaces()
        return

    logging.basicConfig(level=logging.INFO)
    run(args.interface, args.window_seconds)


if __name__ == "__main__":
    main()
