
import binascii

START_BYTE = 0xAA
PAYLOAD_SIZE = 23
FRAME_SIZE = 27


def calculate_checksum(payload: bytes) -> int:
    return binascii.crc_hqx(payload, 0xFFFF)


def build_frame(payload: bytes) -> bytes:
    if len(payload) != PAYLOAD_SIZE:
        raise ValueError("Invalid payload size")

    checksum = calculate_checksum(payload)

    return (
        bytes([START_BYTE, PAYLOAD_SIZE])
        + payload
        + checksum.to_bytes(2, "little")
    )


def parse_frame(frame: bytes) -> bytes:
    if len(frame) != FRAME_SIZE:
        raise ValueError("Invalid frame size")

    if frame[0] != START_BYTE:
        raise ValueError("Invalid start byte")

    if frame[1] != PAYLOAD_SIZE:
        raise ValueError("Invalid payload length")

    payload = frame[2:25]

    received_checksum = int.from_bytes(
        frame[25:27], "little"
    )

    if received_checksum != calculate_checksum(payload):
        raise ValueError("Checksum mismatch")

    return payload
