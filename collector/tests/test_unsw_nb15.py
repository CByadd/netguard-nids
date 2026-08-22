from collector.parsers.unsw_nb15 import UnswNb15Adapter

VALID_ROW = {
    "srcip": "175.45.176.0",
    "sport": "13284",
    "dstip": "149.171.126.6",
    "dsport": "80",
    "proto": "tcp",
    "state": "FIN",
    "dur": "1.2",
    "sbytes": "500",
    "dbytes": "300",
    "Spkts": "6",
    "Dpkts": "4",
    "Stime": "1421927414",
    "attack_cat": "Exploits",
}


def test_parses_valid_row():
    flow = UnswNb15Adapter().parse_row(VALID_ROW)
    assert flow is not None
    assert flow.protocol == "TCP"
    assert flow.packet_count == 10
    assert flow.byte_count == 800
    assert flow.connection_state == "FIN"
    assert flow.label == "Exploits"


def test_skips_row_with_missing_field():
    row = dict(VALID_ROW)
    del row["srcip"]
    assert UnswNb15Adapter().parse_row(row) is None


def test_skips_row_with_invalid_port():
    row = dict(VALID_ROW)
    row["dsport"] = "99999"
    assert UnswNb15Adapter().parse_row(row) is None
