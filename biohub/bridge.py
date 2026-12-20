"""Receive the STM32 USB stream, relay it to ESP32, and record PC-side samples."""

import csv
from dataclasses import dataclass
from datetime import datetime
import json
import math
import os
from pathlib import Path
import re
import sys
import threading
import time

import serial


BAUD = 115200
FRESH_SECONDS = 4.5
AP_URL = "http://192.168.4.1/"
if getattr(sys, "frozen", False):
    local_app_data = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    DATA_DIRECTORY = local_app_data / "BioHub" / "data"
else:
    DATA_DIRECTORY = Path(__file__).resolve().parent / "data"
ENV_FIELDS = ("temperature_c", "humidity_rh", "illuminance_lx")
LEGACY = re.compile(r"BPM=(\d+(?:\.\d+)?)\s*\|\s*SpO2=(\d+(?:\.\d+)?)%")
AP_INFO = re.compile(r"BIOHUB,1,(BioHub-[0-9A-F]{6}),([0-9a-f]{16})," + re.escape(AP_URL))


@dataclass(frozen=True)
class Vitals:
    bpm: float | None = None
    spo2: float | None = None
    state: str = "wait_finger"

    def packet(self) -> bytes:
        def field(value):
            return "NA" if value is None else f"{value:.1f}"

        status = "error" if self.state == "sensor_error" else "ok"
        return f"VITALS,1,{field(self.bpm)},{field(self.spo2)},{status}\n".encode("ascii")


def number(value, minimum, maximum):
    if type(value) in (int, float) and minimum <= value <= maximum and math.isfinite(value):
        return float(value)
    return None


def unique_object(pairs):
    """Require unique field names within each object in a serial frame."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate field in serial frame")
    return result


def read_vitals(line):
    if line == "STATUS:WAIT_FINGER":
        return Vitals()
    if line.startswith("FAILED:") or line == "STATUS:SENSOR_ERROR":
        return Vitals(state="sensor_error")

    if line.startswith("{"):
        try:
            data = json.loads(line, object_pairs_hook=unique_object)
        except (ValueError, RecursionError):
            return None
        if not isinstance(data, dict) or not {"bpm", "spo2"} <= data.keys():
            return None
        bpm = number(data["bpm"], 0.1, 999)
        spo2 = number(data["spo2"], 0.1, 100)
        if ((data["bpm"] is not None and bpm is None)
                or (data["spo2"] is not None and spo2 is None)):
            return None
    else:
        match = LEGACY.fullmatch(line)
        if not match:
            return None
        bpm, spo2 = map(float, match.groups())
        # The original LCD firmware uses 0 for unavailable readings.
        if bpm > 999 or spo2 > 100 or 0 < bpm < 0.1 or 0 < spo2 < 0.1:
            return None
        bpm = number(bpm, 0.1, 999)
        spo2 = number(spo2, 0.1, 100)

    return Vitals(bpm, spo2, "reading" if bpm is not None or spo2 is not None else "wait_finger")


def read_snapshot(line):
    if not line.startswith("SNAP "):
        return None
    try:
        data = json.loads(line[5:], object_pairs_hook=unique_object)
    except (ValueError, RecursionError):
        return None
    if (not isinstance(data, dict) or type(data.get("v")) is not int
            or data["v"] != 1 or not set(ENV_FIELDS) <= data.keys()):
        return None
    fields = {
        "temperature_c": number(data["temperature_c"], -50, 150),
        "humidity_rh": number(data["humidity_rh"], 0, 100),
        "illuminance_lx": number(data["illuminance_lx"], 0, 55000),
    }
    if any(data[key] is not None and fields[key] is None for key in ENV_FIELDS):
        return None
    return fields


class LineBuffer:
    """Keep partial reads across cycles and discard an entire oversized line."""

    def __init__(self):
        self.data = bytearray()
        self.discard = False

    def feed(self, chunk):
        for byte in chunk:
            if byte == 10:
                if not self.discard and self.data:
                    try:
                        yield self.data.decode("ascii").rstrip("\r")
                    except UnicodeDecodeError:
                        pass
                self.data.clear()
                self.discard = False
            elif not self.discard:
                if len(self.data) < 512:
                    self.data.append(byte)
                else:
                    self.data.clear()
                    self.discard = True


class SerialLink:
    """Reconnect only to the explicitly selected port."""

    def __init__(self, name, *, assert_dtr=False):
        self.name = name
        self.assert_dtr = assert_dtr
        self.port = None
        self.error = ""
        self.retry_at = 0.0
        self.lines = LineBuffer()

    def read(self, now):
        if self.port is None and now >= self.retry_at:
            port = serial.Serial(baudrate=BAUD, timeout=0, write_timeout=0.3)
            port.port = self.name
            port.dtr = self.assert_dtr
            port.rts = False
            try:
                port.open()
            except (serial.SerialException, OSError) as error:
                port.close()
                self.disconnect(now, error)
            else:
                self.port = port
                self.error = ""
                self.lines = LineBuffer()
        if self.port is None:
            return ()
        try:
            return list(self.lines.feed(self.port.read(1024)))
        except (serial.SerialException, OSError) as error:
            self.disconnect(now, error)
            return ()

    def write(self, message, now):
        if self.port is None:
            return False
        try:
            if self.port.write(message) != len(message):
                raise serial.SerialException("Incomplete serial write")
            return True
        except (serial.SerialException, OSError) as error:
            self.disconnect(now, error)
            return False

    def disconnect(self, now, error):
        self.close()
        self.error = str(error)
        self.retry_at = now + 2.0

    def close(self):
        if self.port is not None:
            self.port.close()
            self.port = None


@dataclass(frozen=True)
class View:
    stm_connected: bool = False
    esp_connected: bool = False
    stm_error: str = ""
    esp_error: str = ""
    vitals: Vitals | None = None
    environment: dict | None = None
    ap: tuple[str, str] | None = None
    wifi_failed: bool = False
    csv_path: Path | None = None
    csv_error: str = ""


class Bridge(threading.Thread):
    def __init__(self, stm_port, esp_port, *, record=True, directory=DATA_DIRECTORY):
        super().__init__(daemon=True)
        if not stm_port or not esp_port or stm_port.upper() == esp_port.upper():
            raise ValueError("Select different COM ports for the STM32 and ESP32.")
        # STM32duino gates CDC output on host DTR. Keep ESP32's reset lines low.
        self.stm = SerialLink(stm_port, assert_dtr=True)
        self.esp = SerialLink(esp_port)
        self.stop_requested = threading.Event()
        self.view = View()
        self.record = record
        self.directory = directory

    def stop(self):
        self.stop_requested.set()

    def run(self):
        log = writer = None
        csv_path = None
        csv_error = ""
        vitals = ap = environment = None
        last_stm = last_esp = -math.inf
        next_hello = next_log = 0.0
        esp_confirmed = wifi_failed = False
        try:
            while not self.stop_requested.is_set():
                now = time.monotonic()
                # The ESP32 timestamps receipt. A new INFO reply cannot make
                # an earlier STM32 measurement fresh again.
                new_sample = None
                for line in self.stm.read(now):
                    sample = read_vitals(line)
                    if sample is not None:
                        vitals = new_sample = sample
                        last_stm = now
                if not self.stm.port or now - last_stm >= FRESH_SECONDS:
                    vitals = new_sample = None

                for line in self.esp.read(now):
                    match = AP_INFO.fullmatch(line)
                    if match or line == "BIOHUB,1,-,-,-":
                        esp_confirmed = True
                        wifi_failed = not match
                        ap = match.groups() if match else None
                    snapshot = read_snapshot(line)
                    if snapshot is not None:
                        environment, last_esp = snapshot, now
                if self.esp.port is not None:
                    if now >= next_hello:
                        self.esp.write(b"BIOHUB,INFO?\n", now)
                        next_hello = now + (8.0 if esp_confirmed else 2.0)
                    if esp_confirmed and new_sample is not None:
                        self.esp.write(new_sample.packet(), now)
                if not self.esp.port or now - last_esp >= FRESH_SECONDS:
                    environment = None
                if not self.esp.port:
                    esp_confirmed = wifi_failed = False
                    next_hello = 0.0
                    ap = None

                if self.record and not csv_error and now >= next_log and (vitals or environment is not None):
                    next_log = now + 1.0
                    try:
                        if log is None:
                            self.directory.mkdir(parents=True, exist_ok=True)
                            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                            csv_path = self.directory / f"biohub-{stamp}.csv"
                            log = csv_path.open("x", newline="", encoding="utf-8-sig")
                            writer = csv.writer(log)
                            writer.writerow(("pc_time", "stm32_state", "bpm", "spo2_percent",
                                             "esp32_stream", *ENV_FIELDS))
                        writer.writerow((datetime.now().astimezone().isoformat(timespec="milliseconds"),
                                         vitals.state if vitals else "offline", vitals.bpm if vitals else None,
                                         vitals.spo2 if vitals else None, "online" if environment is not None else "offline",
                                         *((environment or {}).get(field) for field in ENV_FIELDS)))
                        log.flush()
                    except OSError as error:
                        csv_error = str(error)
                self.view = View(bool(self.stm.port), bool(self.esp.port), self.stm.error, self.esp.error,
                                 vitals, environment, ap, wifi_failed, csv_path, csv_error)
                self.stop_requested.wait(0.04)
        finally:
            self.stm.close()
            self.esp.close()
            if log is not None:
                log.close()
