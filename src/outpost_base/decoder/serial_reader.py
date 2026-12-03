
import argparse
import json
import logging
from datetime import UTC, datetime

import serial

from .framing import (
    FRAME_SIZE,
    PAYLOAD_SIZE,
    START_BYTE,
    parse_frame,
)
from .packet import decode_packet

logger = logging.getLogger(__name__)


def read_packets(port):
    buffer = bytearray()

    while True:
        chunk = port.read(1)

        if not chunk:
            continue

        buffer.extend(chunk)

        while buffer:
            if buffer[0] != START_BYTE:
                del buffer[0]
                continue

            if len(buffer) < 2:
                break

            if buffer[1] != PAYLOAD_SIZE:
                del buffer[0]
                continue

            if len(buffer) < FRAME_SIZE:
                break

            frame = bytes(buffer[:FRAME_SIZE])

            try:
                payload = parse_frame(frame)
            except ValueError as error:
                logger.warning("Rejected frame: %s", error)
                del buffer[0]
                continue

            del buffer[:FRAME_SIZE]

            try:
                yield decode_packet(
                    payload, datetime.now(UTC)
                )
            except ValueError as error:
                logger.warning("Rejected packet: %s", error)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--port",
        default="socket://localhost:7000",
    )
    parser.add_argument(
        "--baud-rate",
        type=int,
        default=115200,
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    try:
        with serial.serial_for_url(
            args.port,
            baudrate=args.baud_rate,
            timeout=1,
        ) as port:
            for reading in read_packets(port):
                print(json.dumps(reading), flush=True)

    except KeyboardInterrupt:
        pass
    except serial.SerialException as error:
        logger.info("Serial connection closed: %s", error)


if __name__ == "__main__":
    main()
#Next semester, we can change the port from socket://localhost:7000 to a physical USB port such as COM3 without rewriting the decoder.