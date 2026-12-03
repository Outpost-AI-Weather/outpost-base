
import pytest

from outpost_base.decoder.framing import (
    build_frame,
    calculate_checksum,
    parse_frame,
)


def test_checksum_reference():
    assert calculate_checksum(b"123456789") == 0x29B1


def test_frame_roundtrip():
    payload = bytes(range(23))
    frame = build_frame(payload)

    assert len(frame) == 27
    assert parse_frame(frame) == payload


def test_invalid_payload():
    with pytest.raises(ValueError):
        build_frame(bytes(22))


def test_corrupted_payload():
    frame = bytearray(build_frame(bytes(23)))
    frame[5] ^= 0x01

    with pytest.raises(ValueError, match="Checksum"):
        parse_frame(bytes(frame))


def test_corrupted_checksum():
    frame = bytearray(build_frame(bytes(23)))
    frame[-1] ^= 0x01

    with pytest.raises(ValueError, match="Checksum"):
        parse_frame(bytes(frame))


def test_invalid_start_byte():
    frame = bytearray(build_frame(bytes(23)))
    frame[0] = 0

    with pytest.raises(ValueError):
        parse_frame(bytes(frame))


def test_invalid_length_byte():
    frame = bytearray(build_frame(bytes(23)))
    frame[1] = 22

    with pytest.raises(ValueError):
        parse_frame(bytes(frame))


def test_incomplete_frame():
    frame = build_frame(bytes(23))

    with pytest.raises(ValueError):
        parse_frame(frame[:-1])
