"""Replay the bridge's serial writes through the ESP32 receiver on the host."""

from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from check_receiver import bridge, build


OFFLINE = ("offline", None, None)
FIRST = ("online", 72.0, 99.0)
RECOVERED = ("online", 76.5, 98.0)
ROOM = (26.2, 58.5, 0.0)
CHANGED = (26.3, 58.4, 120.0)
INFO = b"BIOHUB,1,-,-,-\r\n"


@dataclass(frozen=True)
class Poll:
    ms: int
    stm: bytes
    expected: tuple
    ambient: tuple = ROOM
    reply: bytes = b""

    @property
    def environment(self):
        temp, rh, lux = self.ambient
        return {"temperature_c": temp, "humidity_rh": rh, "illuminance_lx": lux}


POLLS = (
    Poll(0, b"", OFFLINE, reply=INFO),
    Poll(4400, b'{"bpm":70,"spo2":92,"spo2":98}\n', OFFLINE),
    Poll(4900, b'{"bpm":72,', OFFLINE),
    Poll(5000, b'"spo2":99}\r\n', FIRST),
    Poll(8000, b"", FIRST),
    Poll(8040, b"", FIRST, reply=INFO),
    Poll(9000, b'{"bpm":73,"bpm":88,"spo2":97}\n', FIRST),
    Poll(9400, b'{"bpm":74,"spo2":101}\n', FIRST),
    Poll(9499, b"", FIRST),
    Poll(9500, b"", OFFLINE, CHANGED),
    Poll(10000, b'{"bpm":76.5,"spo2":98}\n', RECOVERED, CHANGED),
    Poll(10040, b"", RECOVERED, CHANGED),
)


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected!r}, received {actual!r}")


def capture(snapshots=()):
    """Run the real polling loop, line buffers, decoders and serial writes."""
    worker = bridge.Bridge("STM", "ESP", record=False)
    stm, esp, clock = Mock(), Mock(), Mock()
    writes = [bytearray() for _ in POLLS]
    views = []
    clock.monotonic.side_effect = [poll.ms / 1000 for poll in POLLS]
    stm.read.side_effect = [poll.stm for poll in POLLS]
    # On the return pass, each PC poll can read the preceding receiver snapshot.
    esp.read.side_effect = [
        poll.reply + (b"SNAP " + snapshots[i - 1] + b"\r\n" if snapshots and i else b"")
        for i, poll in enumerate(POLLS)
    ]

    def write(packet):
        writes[len(views)].extend(packet)
        return len(packet)

    def tick(_):
        views.append(worker.view)
        if len(views) == len(POLLS):
            worker.stop()

    esp.write.side_effect = write
    worker.stop_requested.wait = tick
    with patch.object(bridge.serial, "Serial", side_effect=[stm, esp]), patch.object(bridge, "time", clock):
        worker.run()
    stm.write.assert_not_called()
    return writes, views


def run(binary):
    writes, _ = capture()
    # Pass every outgoing byte, including information queries, to readBridge().
    events = "".join(
        f"{poll.ms} {packet.hex()}\t{' '.join(map(str, poll.ambient))}\n"
        for poll, packet in zip(POLLS, writes, strict=True)
    )
    output = subprocess.check_output([str(binary)], input=events.encode("ascii"), timeout=10)
    snapshots = output.splitlines()
    check("Snapshot count", len(snapshots), len(POLLS))
    returned, views = capture(snapshots)
    check("Serial writes with receiver feedback", returned, writes)
    check("Complete wire trace", [(p.ms, bytes(b)) for p, b in zip(POLLS, writes) if b], [
        (0, b"BIOHUB,INFO?\n"),
        (5000, b"VITALS,1,72.0,99.0,ok\n"),
        (8000, b"BIOHUB,INFO?\n"),
        (10000, b"VITALS,1,76.5,98.0,ok\n"),
    ])

    print("Simulated clock and sensors. A dash means a missing value or no serial write.")
    print("    ms  STM32      bpm  SpO2 %     C  RH %     lx  Bytes sent to ESP32 (without LF)")
    for i, (poll, line, view) in enumerate(zip(POLLS, snapshots, views, strict=True)):
        row = json.loads(line, object_pairs_hook=bridge.unique_object)
        check(f"Receiver at {poll.ms} ms", (row["stm32"], row["bpm"], row["spo2"]), poll.expected)
        pc = ("online", view.vitals.bpm, view.vitals.spo2) if view.vitals else OFFLINE
        check(f"PC at {poll.ms} ms", pc, poll.expected)
        fields = bridge.read_snapshot("SNAP " + line.decode("ascii"))
        check(f"Receiver sensors at {poll.ms} ms", fields, poll.environment)
        previous = POLLS[i - 1].environment if i else None
        check(f"PC sensor feedback at {poll.ms} ms", view.environment, previous)
        bpm, spo2 = ("-" if row[key] is None else row[key] for key in ("bpm", "spo2"))
        packet = writes[i].decode("ascii").rstrip("\n") or "-"
        print(f"{poll.ms:6}  {row['stm32']:7}  {bpm:>5}  {spo2:>6}  "
              f"{row['temperature_c']:4}  {row['humidity_rh']:4}  {row['illuminance_lx']:5}  {packet}")
    print(f"{len(snapshots)} simulated bridge and receiver snapshots passed.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run(build(Path(tmp)))
