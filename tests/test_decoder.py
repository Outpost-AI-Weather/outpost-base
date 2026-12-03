
import json
import struct
from datetime import UTC, datetime
from pathlib import Path

import pytest

from outpost_base.decoder import decode_packet

PACKET_FORMAT = "<BBHIhHIHHHB"
RECEIVED_AT = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)


def make_packet(
    version=1,
    timestamp=1793836800,
    temperature=-425,
    humidity=6520,
    pressure=101325,
    wind_speed=525,
    wind_direction=1800,
    battery=12500,
    flags=0,
):
    return struct.pack(
        PACKET_FORMAT,
        version,
        1,
        1042,
        timestamp,
        temperature,
        humidity,
        pressure,
        wind_speed,
        wind_direction,
        battery,
        flags,
    )


def test_normal_packet():
    payload = make_packet()
    result = decode_packet(payload, RECEIVED_AT)

    assert result["protocol_version"] == 1
    assert result["node_id"] == 1
    assert result["sequence"] == 1042
    assert result["temperature_c"] == -4.25
    assert result["humidity_pct"] == 65.2
    assert result["pressure_pa"] == 101325
    assert result["wind_speed_ms"] == 5.25
    assert result["wind_direction_deg"] == 180.0
    assert result["battery_mv"] == 12500
    assert result["faults"] == []
    assert result["raw_payload_hex"] == payload.hex()
    assert result["received_at"] == "2026-11-20T12:00:00Z"


def test_missing_readings():
    payload = make_packet(
        temperature=0x7FFF,
        humidity=0xFFFF,
        pressure=0xFFFFFFFF,
        wind_speed=0xFFFF,
        wind_direction=0xFFFF,
        battery=0xFFFF,
        timestamp=0xFFFFFFFF,
        flags=0b01111111,
    )

    result = decode_packet(payload, RECEIVED_AT)

    for field in [
        "temperature_c",
        "humidity_pct",
        "pressure_pa",
        "wind_speed_ms",
        "wind_direction_deg",
        "battery_mv",
        "node_timestamp",
    ]:
        assert result[field] is None


@pytest.mark.parametrize(
    "bit, fault",
    [
        (0, "temperature"),
        (1, "humidity"),
        (2, "pressure"),
        (3, "wind_speed"),
        (4, "wind_direction"),
        (5, "low_battery"),
        (6, "clock_not_synced"),
    ],
)
def test_status_flags(bit, fault):
    payload = make_packet(flags=1 << bit)
    result = decode_packet(payload, RECEIVED_AT)

    assert result["faults"] == [fault]


def test_multiple_faults():
    payload = make_packet(flags=0b01000011)
    result = decode_packet(payload, RECEIVED_AT)

    assert result["faults"] == [
        "temperature",
        "humidity",
        "clock_not_synced",
    ]


def test_reserved_status_bit():
    payload = make_packet(flags=0b10000000)
    result = decode_packet(payload, RECEIVED_AT)

    assert result["status_flags"] == 128
    assert result["faults"] == []


@pytest.mark.parametrize("size", [0, 22, 24])
def test_invalid_packet_length(size):
    with pytest.raises(ValueError):
        decode_packet(bytes(size), RECEIVED_AT)


def test_unknown_protocol_version():
    payload = make_packet(version=99)

    with pytest.raises(ValueError):
        decode_packet(payload, RECEIVED_AT)


@pytest.mark.parametrize(
    "filename",
    [
        "mock_readings.jsonl",
        "mock_readings_messy.jsonl",
    ],
)
def test_mock_dataset(filename):
    path = Path("data/mock") / filename

    if not path.exists():
        pytest.skip(f"Dataset not found: {path}")

    count = 0

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            expected = json.loads(line)

            payload = bytes.fromhex(
                expected["raw_payload_hex"]
            )

            received_at = datetime.fromisoformat(
                expected["received_at"]
            )

            actual = decode_packet(payload, received_at)

            assert actual == expected, (
                f"Mismatch in {filename}, "
                f"line {line_number}"
            )

            count += 1

    assert count > 0
    print(f"\nValidated {count} packets from {filename}")
