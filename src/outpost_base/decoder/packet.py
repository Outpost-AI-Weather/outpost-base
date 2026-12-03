
import struct
from datetime import UTC, datetime

PACKET_FORMAT = "<BBHIhHIHHHB"
PACKET_SIZE = struct.calcsize(PACKET_FORMAT)
PROTOCOL_VERSION = 1

RESERVED_INT16 = 0x7FFF
RESERVED_UINT16 = 0xFFFF
RESERVED_UINT32 = 0xFFFFFFFF

FAULT_BITS = {
    "temperature": 0,
    "humidity": 1,
    "pressure": 2,
    "wind_speed": 3,
    "wind_direction": 4,
    "low_battery": 5,
    "clock_not_synced": 6,
}


def decode_value(value, reserved, scale=1):
    if value == reserved:
        return None

    if scale == 1:
        return value

    return value / scale


def decode_packet(payload: bytes, received_at: datetime) -> dict:
    """Decode a 23-byte sensor packet into the agreed JSON format."""

    if len(payload) != PACKET_SIZE:
        raise ValueError(f"Invalid packet length: {len(payload)}")

    (
        protocol_version,
        node_id,
        sequence,
        node_timestamp,
        temperature,
        humidity,
        pressure,
        wind_speed,
        wind_direction,
        battery,
        status_flags,
    ) = struct.unpack(PACKET_FORMAT, payload)

    if protocol_version != PROTOCOL_VERSION:
        raise ValueError(f"Unknown protocol version: {protocol_version}")

    if received_at.utcoffset() is None:
        raise ValueError("received_at must include timezone information")

    faults = [
        name
        for name, bit in FAULT_BITS.items()
        if status_flags & (1 << bit)
    ]

    return {
        "protocol_version": protocol_version,
        "node_id": node_id,
        "sequence": sequence,
        "node_timestamp": decode_value(
            node_timestamp, RESERVED_UINT32
        ),
        "received_at": received_at.astimezone(UTC).isoformat().replace(
            "+00:00", "Z"
        ),
        "temperature_c": decode_value(
            temperature, RESERVED_INT16, 100
        ),
        "humidity_pct": decode_value(
            humidity, RESERVED_UINT16, 100
        ),
        "pressure_pa": decode_value(
            pressure, RESERVED_UINT32
        ),
        "wind_speed_ms": decode_value(
            wind_speed, RESERVED_UINT16, 100
        ),
        "wind_direction_deg": decode_value(
            wind_direction, RESERVED_UINT16, 10
        ),
        "battery_mv": decode_value(
            battery, RESERVED_UINT16
        ),
        "status_flags": status_flags,
        "faults": faults,
        "rssi_dbm": None,
        "snr_db": None,
        "raw_payload_hex": payload.hex(),
    }
