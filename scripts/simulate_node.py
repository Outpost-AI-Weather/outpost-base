
"""Simulate the environmental sensor node."""

import argparse
import json
import random
import struct
import time
from datetime import datetime
from pathlib import Path

from outpost_base.decoder import decode_packet

PACKET_FORMAT = "<BBHIhHIHHHB"

RESERVED_INT16 = 0x7FFF
RESERVED_UINT16 = 0xFFFF
RESERVED_UINT32 = 0xFFFFFFFF


def encode_value(value, reserved, scale=1):
    if value is None:
        return reserved

    return round(value * scale)


def encode_packet(reading: dict) -> bytes:
    """Convert a weather reading into a 23-byte packet."""

    return struct.pack(
        PACKET_FORMAT,
        reading["protocol_version"],
        reading["node_id"],
        reading["sequence"],
        encode_value(
            reading["node_timestamp"], RESERVED_UINT32
        ),
        encode_value(
            reading["temperature_c"], RESERVED_INT16, 100
        ),
        encode_value(
            reading["humidity_pct"], RESERVED_UINT16, 100
        ),
        encode_value(
            reading["pressure_pa"], RESERVED_UINT32
        ),
        encode_value(
            reading["wind_speed_ms"], RESERVED_UINT16, 100
        ),
        encode_value(
            reading["wind_direction_deg"], RESERVED_UINT16, 10
        ),
        encode_value(
            reading["battery_mv"], RESERVED_UINT16
        ),
        reading["status_flags"],
    )


def simulate(input_path, output_path, interval, drop_rate, limit):
    sent = 0
    dropped = 0
    rng = random.Random(42)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with (
        input_path.open(encoding="utf-8") as source,
        output_path.open("w", encoding="utf-8") as output,
    ):
        for index, line in enumerate(source):
            if limit is not None and index >= limit:
                break

            reading = json.loads(line)

            if rng.random() < drop_rate:
                dropped += 1
                continue

            payload = encode_packet(reading)

            if payload.hex() != reading["raw_payload_hex"]:
                raise ValueError(
                    f"Encoding mismatch at sequence "
                    f"{reading['sequence']}"
                )

            received_at = datetime.fromisoformat(
                reading["received_at"]
            )

            decoded = decode_packet(payload, received_at)

            output.write(json.dumps(decoded) + "\n")
            output.flush()

            sent += 1

            if interval > 0:
                time.sleep(interval)

    print("Simulation complete")
    print(f"Packets sent: {sent}")
    print(f"Packets dropped: {dropped}")
    print(f"Decoded output: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Environmental sensor node simulator"
    )

    parser.add_argument(
        "--input",
        default="data/mock/mock_readings.jsonl",
    )
    parser.add_argument(
        "--output",
        default="data/mock/simulated_readings.jsonl",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=0,
    )
    parser.add_argument(
        "--drop-rate",
        type=float,
        default=0,
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
    )

    args = parser.parse_args()

    if not 0 <= args.drop_rate <= 1:
        parser.error("Drop rate must be between 0 and 1")

    if args.interval < 0:
        parser.error("Interval must be non-negative")

    if args.limit is not None and args.limit < 0:
        parser.error("Limit must be non-negative")

    simulate(
        Path(args.input),
        Path(args.output),
        args.interval,
        args.drop_rate,
        args.limit,
    )


if __name__ == "__main__":
    main()
