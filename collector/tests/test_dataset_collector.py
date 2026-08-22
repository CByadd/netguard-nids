import csv

import pytest

from collector.collectors.dataset_collector import read_dataset

CIC_HEADER = [
    "Source IP",
    "Source Port",
    "Destination IP",
    "Destination Port",
    "Protocol",
    "Timestamp",
    "Flow Duration",
    "Total Fwd Packets",
    "Total Backward Packets",
    "Total Length of Fwd Packets",
    "Total Length of Bwd Packets",
    "Label",
]


def _write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def test_reads_and_normalizes_valid_rows(tmp_path):
    csv_path = tmp_path / "sample.csv"
    _write_csv(
        csv_path,
        CIC_HEADER,
        [
            [
                "192.168.1.5",
                "51321",
                "10.0.0.9",
                "80",
                "6",
                "5/7/2017 08:42:12",
                "2500000",
                "10",
                "8",
                "600",
                "400",
                "BENIGN",
            ]
        ],
    )

    flows = list(read_dataset(csv_path, "cic-ids"))
    assert len(flows) == 1
    assert flows[0].source_ip == "192.168.1.5"


def test_skips_malformed_rows_without_raising(tmp_path):
    csv_path = tmp_path / "sample.csv"
    _write_csv(
        csv_path,
        CIC_HEADER,
        [
            ["", "", "", "", "", "", "", "", "", "", "", ""],
            [
                "192.168.1.5",
                "51321",
                "10.0.0.9",
                "80",
                "6",
                "5/7/2017 08:42:12",
                "2500000",
                "10",
                "8",
                "600",
                "400",
                "BENIGN",
            ],
        ],
    )

    flows = list(read_dataset(csv_path, "cic-ids"))
    assert len(flows) == 1


def test_unknown_format_raises():
    with pytest.raises(ValueError):
        list(read_dataset("unused.csv", "not-a-real-format"))
