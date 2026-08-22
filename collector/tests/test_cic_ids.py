from collector.parsers.cic_ids import CicIdsAdapter

VALID_ROW = {
    "Source IP": "192.168.1.5",
    "Source Port": "51321",
    "Destination IP": "10.0.0.9",
    "Destination Port": "80",
    "Protocol": "6",
    "Timestamp": "5/7/2017 08:42:12",
    "Flow Duration": "2500000",  # microseconds -> 2.5s
    "Total Fwd Packets": "10",
    "Total Backward Packets": "8",
    "Total Length of Fwd Packets": "600",
    "Total Length of Bwd Packets": "400",
    "Label": "BENIGN",
}


def test_parses_valid_row():
    flow = CicIdsAdapter().parse_row(VALID_ROW)
    assert flow is not None
    assert flow.source_ip == "192.168.1.5"
    assert flow.protocol == "TCP"
    assert flow.packet_count == 18
    assert flow.byte_count == 1000
    assert flow.duration == 2.5
    assert flow.label == "BENIGN"


def test_skips_row_with_missing_field():
    row = dict(VALID_ROW)
    del row["Destination IP"]
    assert CicIdsAdapter().parse_row(row) is None


def test_skips_row_with_unparseable_timestamp():
    row = dict(VALID_ROW)
    row["Timestamp"] = "not-a-date"
    assert CicIdsAdapter().parse_row(row) is None


def test_skips_row_with_negative_duration():
    row = dict(VALID_ROW)
    row["Flow Duration"] = "-100"
    assert CicIdsAdapter().parse_row(row) is None
