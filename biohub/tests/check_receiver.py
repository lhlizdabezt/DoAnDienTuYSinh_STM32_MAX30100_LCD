"""Exercise ESP32Hub.ino serial parsing and expiry using a host C++ compiler."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import bridge


def build(work):
    source = (ROOT / "firmware/ESP32Hub/ESP32Hub.ino").read_text(encoding="utf-8")
    # Use the firmware functions verbatim. Stop before hardware initialization.
    start = source.index("constexpr uint32_t VITALS_TIMEOUT_MS")
    end = source.index("void startAccessPoint()", start)
    (work / "receiver.inc").write_text(source[start:end], encoding="utf-8")
    binary = work / ("receiver.exe" if sys.platform == "win32" else "receiver")
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                    "-I", str(work), str(HERE / "receiver.cpp"), "-o", str(binary)],
                   check=True)
    return binary


def run(binary):
    sample = bridge.Vitals(72, 99, "reading").packet()
    error = bridge.Vitals(state="sensor_error").packet()
    offline = ("offline", None, None)
    reading = ("online", 72.0, 99.0)
    # Times are in milliseconds. The last three events cross the uint32_t wrap.
    events = [
        (0, b"", offline),
        (4900, sample[:7], offline),
        (5000, sample[7:], reading),
        (8040, b"BIOHUB,INFO?\n", reading),
        (9000, b"VITALS,1,80.0,101,ok\n", reading),
        (9499, b"", reading),
        (9500, b"", offline),
        (10000, b"x" * 96 + sample, offline),
        (11000, b"\x00" + sample, offline),
        (12000, sample.replace(b"\n", b"\r\n"), reading),
        (13000, error, ("sensor_error", None, None)),
        (14000, bridge.Vitals().packet(), ("online", None, None)),
        (15000, b"VITALS,1,72,NA,ok\n", ("online", 72.0, None)),
        ((1 << 32) - 1000, sample, reading),
        (3499, b"", reading),
        (3500, b"", offline),
    ]
    data = "".join(f"{ms} {payload.hex()}\n" for ms, payload, _ in events)
    output = subprocess.check_output([str(binary)], input=data, text=True)
    rows = [json.loads(line) for line in output.splitlines()]
    if len(rows) != len(events):
        raise ValueError(f"Expected {len(events)} snapshots, received {len(rows)}")
    for (ms, _, expected), row in zip(events, rows):
        actual = row["stm32"], row["bpm"], row["spo2"]
        if actual != expected:
            raise ValueError(f"At {ms} ms expected {expected}, received {actual}")
        fields = bridge.read_snapshot("SNAP " + json.dumps(row))
        if fields != dict(temperature_c=26.2, humidity_rh=58.5, illuminance_lx=0.0):
            raise ValueError(f"Environmental channels changed at {ms} ms")
    print(f"{len(rows)} simulated receiver snapshots passed, including timer wraparound.")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run(build(Path(tmp)))
