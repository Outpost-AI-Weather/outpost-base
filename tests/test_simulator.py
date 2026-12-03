
import json
from datetime import datetime
from pathlib import Path

import pytest

from outpost_base.decoder import decode_packet
from scripts.simulate_node import encode_packet


@pytest.mark.parametrize(
    "filename",
    [
        "mock_readings.jsonl",
        "mock_readings_messy.jsonl",
    ],
)
def test_encoder_decoder_roundtrip(filename):
    path = Path("data/mock") / filename

    if not path.exists():
        pytest.skip(f"Dataset not found: {path}")

    count = 0

    with path.open(encoding="utf-8") as file:
        for line in file:
            expected = json.loads(line)

            payload = encode_packet(expected)

            assert len(payload) == 23
            assert payload.hex() == expected["raw_payload_hex"]

            received_at = datetime.fromisoformat(
                expected["received_at"]
            )

            decoded = decode_packet(payload, received_at)

            assert decoded == expected

            count += 1

    assert count > 0

    print(f"\nRound-trip validated: {count} packets")
