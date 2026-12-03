
import argparse
import json
import random
import socket
import time
from pathlib import Path

from simulate_node import encode_packet

from outpost_base.decoder.framing import build_frame


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default="data/mock/mock_readings.jsonl",
    )
    parser.add_argument("--port", type=int, default=7000)
    parser.add_argument("--interval", type=float, default=0.1)
    parser.add_argument("--drop-rate", type=float, default=0)
    parser.add_argument("--corrupt-rate", type=float, default=0)
    parser.add_argument("--limit", type=int, default=None)

    args = parser.parse_args()

    if not 0 <= args.drop_rate <= 1:
        parser.error("Drop rate must be between 0 and 1")

    if not 0 <= args.corrupt_rate <= 1:
        parser.error("Corruption rate must be between 0 and 1")

    if args.interval < 0:
        parser.error("Interval must be non-negative")

    if args.limit is not None and args.limit < 0:
        parser.error("Limit must be non-negative")

    rng = random.Random(42)

    sent = 0
    dropped = 0
    corrupted = 0

    with socket.socket(
        socket.AF_INET, socket.SOCK_STREAM
    ) as server:

        server.bind(("127.0.0.1", args.port))
        server.listen(1)

        print(f"Waiting for decoder on port {args.port}...")

        connection, address = server.accept()

        with connection:
            print(f"Decoder connected: {address}")

            with Path(args.input).open(
                encoding="utf-8"
            ) as file:

                for index, line in enumerate(file):
                    if args.limit is not None and index >= args.limit:
                        break

                    reading = json.loads(line)

                    if rng.random() < args.drop_rate:
                        dropped += 1
                        continue

                    payload = encode_packet(reading)
                    frame = build_frame(payload)

                    if rng.random() < args.corrupt_rate:
                        damaged = bytearray(frame)
                        damaged[5] ^= 0x01
                        frame = bytes(damaged)
                        corrupted += 1

                    connection.sendall(frame)
                    sent += 1

                    time.sleep(args.interval)

    print("Transmission complete")
    print(f"Frames sent: {sent}")
    print(f"Packets dropped: {dropped}")
    print(f"Frames corrupted: {corrupted}")


if __name__ == "__main__":
    main()
