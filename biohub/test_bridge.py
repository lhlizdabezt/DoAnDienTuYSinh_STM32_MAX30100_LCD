import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

import bridge


ESP_SNAPSHOT = (
    b'SNAP {"v":1,"stm32":"online","bpm":82.1,"spo2":98,'
    b'"temperature_c":26.2,"humidity_rh":58.5,"illuminance_lx":0}\r\n'
)


class ProtocolTests(unittest.TestCase):
    def test_stm32_usb_formats(self):
        self.assertEqual(bridge.read_vitals('{"bpm":82.1,"spo2":98,"ts":1000}').packet(),
                         b"VITALS,1,82.1,98.0,ok\n")
        self.assertEqual(bridge.read_vitals("BPM=80.0 | SpO2=0%").packet(),
                         b"VITALS,1,80.0,NA,ok\n")
        self.assertEqual(bridge.read_vitals("STATUS:WAIT_FINGER").packet(), b"VITALS,1,NA,NA,ok\n")
        self.assertEqual(bridge.read_vitals("FAILED: MAX30100").packet(), b"VITALS,1,NA,NA,error\n")
        self.assertIsNone(bridge.read_vitals('{"bpm":"82","spo2":98}'))
        self.assertIsNone(bridge.read_vitals('{"bpm":true,"spo2":98}'))
        self.assertIsNone(bridge.read_vitals("Beat detected"))

    def test_partial_and_oversize_lines(self):
        lines = bridge.LineBuffer()
        self.assertEqual(list(lines.feed(b"STAT")), [])
        self.assertEqual(list(lines.feed(b"US:WAIT_FINGER\r\n" + b"Z" * 513)), ["STATUS:WAIT_FINGER"])
        self.assertEqual(list(lines.feed(b"STATUS:WAIT_FINGER\n\xff\nOK\n")), ["OK"])

    def test_zero_lux_is_a_valid_measurement(self):
        sample = bridge.read_snapshot(ESP_SNAPSHOT.decode().strip())
        self.assertEqual(sample["illuminance_lx"], 0)
        self.assertIsNone(bridge.read_snapshot('SNAP {"v":1,"bpm":82}'))


class BridgeTests(unittest.TestCase):
    def test_forward_csv_and_expiration(self):
        sends = []
        modem_lines = {}
        inputs = {
            "STM": [b'{"bpm":82.1,', b'"spo2":98,"ts":1000}\r\n'],
            "ESP": [],
        }

        class Port:
            def __init__(self, **_):
                self.port = ""

            def open(self):
                modem_lines[self.port] = (self.dtr, self.rts)

            def close(self):
                pass

            def read(self, _):
                return inputs[self.port].pop(0) if inputs[self.port] else b""

            def write(self, message):
                sends.append((self.port, message))
                if message == b"BIOHUB,INFO?\n":
                    inputs["ESP"].append(b"BIOHUB,1,BioHub-ABC123,0123456789abcdef,http://192.168.4.1/\n")
                else:
                    inputs["ESP"].append(ESP_SNAPSHOT)

        with (
            TemporaryDirectory() as temp,
            patch.object(bridge.serial, "Serial", Port),
            patch.object(bridge, "FRESH_SECONDS", 0.45),
        ):
            worker = bridge.Bridge("STM", "ESP", directory=Path(temp))
            worker.start()
            try:
                until = time.monotonic() + 2
                while time.monotonic() < until and worker.view.environment is None:
                    time.sleep(0.01)
                self.assertEqual(worker.view.environment["illuminance_lx"], 0)
                self.assertIn(("ESP", b"VITALS,1,82.1,98.0,ok\n"), sends)
                self.assertFalse(any(port == "STM" for port, _ in sends))
                self.assertEqual(modem_lines, {"STM": (True, False), "ESP": (False, False)})
                path = worker.view.csv_path
                while time.monotonic() < until and worker.view.vitals is not None:
                    time.sleep(0.01)
                self.assertIsNone(worker.view.vitals)
            finally:
                worker.stop()
                worker.join(timeout=2)
            with path.open(newline="", encoding="utf-8-sig") as file:
                records = list(csv.DictReader(file))
            self.assertEqual(records[0]["bpm"], "82.1")
            self.assertNotIn("0123456789abcdef", str(records))


if __name__ == "__main__":
    unittest.main()
