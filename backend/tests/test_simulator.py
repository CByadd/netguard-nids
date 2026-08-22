import pytest

from app.services.simulator import SCENARIOS, generate_scenario


@pytest.mark.parametrize("scenario", sorted(SCENARIOS))
def test_every_scenario_generates_flows(scenario):
    source_ip, flows = generate_scenario(scenario, seed=1)
    assert source_ip.startswith("192.168.1.")
    assert len(flows) > 0


def test_same_seed_is_deterministic():
    a = generate_scenario("port_scan", seed=42)
    b = generate_scenario("port_scan", seed=42)
    assert a == b


def test_port_scan_touches_many_unique_ports():
    _, flows = generate_scenario("port_scan", seed=1)
    ports = {f.destination_port for f in flows}
    assert len(ports) >= 15  # matches the port-scan rule's threshold


def test_unknown_scenario_raises():
    with pytest.raises(ValueError):
        generate_scenario("not-a-real-scenario")
