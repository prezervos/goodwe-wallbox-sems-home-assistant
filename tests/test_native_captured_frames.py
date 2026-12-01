"""Replay sanitized physical cable observations with independent expectations."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location(
    "captured_native_protocol", ROOT / "custom_components/sems_wallbox/native_protocol.py"
)
protocol = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = protocol
SPEC.loader.exec_module(protocol)
CAPTURE = json.loads((ROOT / "tests/fixtures/hca_idle_cable.json").read_text())


@pytest.mark.parametrize("record", CAPTURE["frames"],
                         ids=lambda row: f"{row['phase']}-{row['command']}")
def test_physical_idle_cable_report(record):
    """Confirmed cable phases must survive parsing of real device payloads."""
    decoder = protocol.NativeDecoder()
    frames = decoder.feed(bytes.fromhex(record["hex"]))
    assert len(frames) == 1 and not decoder.buffer
    frame = frames[0]
    assert frame.command == record["command"]
    status = protocol.decode_status(frame, CAPTURE["serial"])
    assert status.connection == record["expected_connection"]
    assert status.state == record["expected_state"]
    assert status.power_kw == record["expected_power_kw"]
    assert status.currents_a == (0.0, 0.0, 0.0)
    assert status.stopped and not status.charging


def _status_variant(command, extension):
    """Build a checksummed variant from a captured status payload."""
    raw = bytearray.fromhex(CAPTURE["frames"][0]["hex"])
    raw[6:8] = command.to_bytes(2, "little")
    raw[-1:-1] = extension
    raw[2:4] = len(raw).to_bytes(2, "little")
    raw[-1] = sum(raw[6:-1]) & 255
    return raw


@pytest.mark.parametrize("command", [104, 2104])
@pytest.mark.parametrize("extension", [b"", bytes.fromhex("0102030405060708")])
def test_supported_status_lengths_preserve_identity_checksum_and_ack(command, extension):
    raw = _status_variant(command, extension)
    serial = CAPTURE["serial"]
    frame, = protocol.NativeDecoder().feed(raw)
    baseline, = protocol.NativeDecoder().feed(_status_variant(command, b""))
    assert protocol.decode_status(frame, serial) == protocol.decode_status(baseline, serial)
    assert not protocol.identifies(frame, "WRONG-SERIAL")
    with pytest.raises(ValueError, match="identity"):
        protocol.decode_status(frame, "WRONG-SERIAL")

    ack = protocol.acknowledgement(frame)
    if command == 104:
        reply, = protocol.NativeDecoder().feed(ack)
        assert (reply.command, reply.sequence, reply.identity) == (103, frame.sequence, frame.identity)
    else:
        assert ack is None

    raw[-2] ^= 1
    with pytest.raises(ValueError, match="checksum"):
        protocol.NativeDecoder().feed(raw)


@pytest.mark.parametrize(("command", "length"), [(104, 240), (2104, 248),
                                                (102, 77), (106, 130), (202, 327)])
def test_other_command_length_combinations_are_rejected(command, length):
    raw = _status_variant(command, b"")
    payload = raw[:-1].ljust(length - 1, b"\x00")[:length - 1]
    payload[2:4] = length.to_bytes(2, "little")
    payload.append(sum(payload[6:]) & 255)
    frame, = protocol.NativeDecoder().feed(payload)
    assert not protocol.identifies(frame, CAPTURE["serial"])
    assert protocol.acknowledgement(frame) is None
