import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import Mock, patch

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

    def test_stm32_rejects_duplicate_json_keys_before_forwarding(self):
        for line in (
            '{"bpm":73,"bpm":88,"spo2":97}',
            '{"bpm":72,"spo2":99,"spo2":99}',
            r'{"bpm":72,"b\u0070m":73,"spo2":99}',
            '{"bpm":72,"spo2":99,"extra":{"seq":1,"seq":2}}',
        ):
            with self.subTest(line=line):
                self.assertIsNone(bridge.read_vitals(line))

    def test_esp32_rejects_duplicate_version_and_sensor_fields(self):
        valid = ESP_SNAPSHOT.decode().strip()
        for field in ('"v":2', '"humidity_rh":0', '"illuminance_lx":0', r'"temperature_\u0063":24'):
            with self.subTest(field=field):
                self.assertIsNone(bridge.read_snapshot(valid.replace("{", "{" + field + ",")))

    def test_snapshot_requires_integer_version_and_numeric_or_null_fields(self):
        raw = ESP_SNAPSHOT.decode().strip()
        for version in ("true", "1.0", '"1"', "2"):
            with self.subTest(version=version):
                self.assertIsNone(bridge.read_snapshot(raw.replace('"v":1', '"v":' + version)))
        for value in ('"26.2"', "true", "NaN", "Infinity", "1e999", "151"):
            with self.subTest(value=value):
                self.assertIsNone(bridge.read_snapshot(raw.replace("26.2", value)))
        missing = bridge.read_snapshot(raw.replace("26.2", "null"))
        self.assertIsNone(missing["temperature_c"])
        self.assertEqual(missing["humidity_rh"], 58.5)

    def test_invalid_vitals_do_not_count_as_new_readings(self):
        for value in ("NaN", "Infinity", "-5", "1000", "1e999"):
            with self.subTest(value=value):
                self.assertIsNone(bridge.read_vitals('{"bpm":' + value + ',"spo2":98}'))
        self.assertIsNone(bridge.read_vitals("BPM=0.01 | SpO2=98%"))
        self.assertIsNone(bridge.read_vitals("STATUS:SENSOR_ERROR_OLD"))
        self.assertEqual(bridge.read_vitals('{"bpm":80,"spo2":null}').bpm, 80)
        self.assertEqual(bridge.read_vitals("STATUS:SENSOR_ERROR").state, "sensor_error")


class BridgeTests(unittest.TestCase):
    def test_distinct_ports_required(self):
        for stm, esp in (("", "ESP"), ("STM", ""), ("COM9", "com9")):
            with self.subTest(stm=stm, esp=esp):
                with self.assertRaisesRegex(ValueError, "different COM ports"):
                    bridge.Bridge(stm, esp)

    def test_short_write_disconnects_the_serial_link(self):
        link = bridge.SerialLink("ESP")
        port = Mock()
        port.write.return_value = 2
        link.port = port
        self.assertFalse(link.write(b"BIOHUB,INFO?\n", 12.0))
        self.assertIsNone(link.port)
        self.assertEqual(link.retry_at, 14.0)
        port.close.assert_called_once()

    def replay(self, events):
        """Execute one bridge loop per event on a simulated clock."""
        worker = bridge.Bridge("STM", "ESP", record=False)
        clock, sent, views = Mock(), [], []
        worker.stm.port = Mock()
        worker.esp.port = Mock()

        def send(message, now):
            sent.append((now, message))
            return True

        worker.esp.write = send

        def advance(_):
            views.append(worker.view)
            if len(views) == len(events):
                worker.stop()

        worker.stop_requested.wait = advance
        clock.monotonic.side_effect = [t for t, _, _ in events]
        worker.stm.read = Mock(side_effect=[lines for _, lines, _ in events])
        worker.esp.read = Mock(side_effect=[lines for _, _, lines in events])
        with patch.object(bridge, "time", clock):
            worker.run()
        return [(t, m) for t, m in sent if m.startswith(b"VITALS,")], views

    def test_periodic_info_does_not_refresh_an_old_sample(self):
        info = "BIOHUB,1,-,-,-"
        sample = '{"bpm":72,"spo2":99}'
        sent, views = self.replay([
            (0.0, [], [info]),
            (5.0, [sample], []),
            (8.0, [], []),
            (8.04, [], [info]),
            (9.50, [], [ESP_SNAPSHOT.decode().strip()]),
            (10.0, [sample], []),
        ])
        self.assertEqual(sent, [(5.0, b"VITALS,1,72.0,99.0,ok\n"),
                                (10.0, b"VITALS,1,72.0,99.0,ok\n")])
        self.assertIsNone(views[4].vitals)
        self.assertEqual(views[4].environment["illuminance_lx"], 0)

    def test_late_confirmation_waits_for_a_new_frame(self):
        sent, views = self.replay([
            (0.0, ['{"bpm":70,"spo2":99}'], []),
            (4.4, [], ["BIOHUB,1,-,-,-"]),
            (5.0, ['{"bpm":71,"spo2":99}'], []),
        ])
        self.assertEqual(views[0].vitals.bpm, 70)
        self.assertEqual(sent, [(5.0, b"VITALS,1,71.0,99.0,ok\n")])

    def test_multiple_frames_forward_only_latest(self):
        sent, views = self.replay([
            (1.0, ['{"bpm":72,"spo2":98}', 'STATUS:WAIT_FINGER'], ["BIOHUB,1,-,-,-"]),
            (2.0, ['STATUS:SENSOR_ERROR'], []),
        ])
        self.assertEqual(sent, [(1.0, b"VITALS,1,NA,NA,ok\n"),
                                (2.0, b"VITALS,1,NA,NA,error\n")])
        self.assertTrue(views[-1].wifi_failed)

    def test_invalid_input_does_not_postpone_expiration(self):
        valid = ESP_SNAPSHOT.decode().strip()
        bad = valid.replace('"v":1', '"v":true')
        sent, views = self.replay([
            (0.0, ['{"bpm":70,"spo2":99}'], ["BIOHUB,1,-,-,-", valid]),
            (4.4, ['{"bpm":70,"spo2":Infinity}'], [bad]),
            (4.5, [], []),
        ])
        self.assertEqual(len(sent), 1)
        self.assertIsNotNone(views[1].vitals)
        self.assertIsNone(views[2].vitals)
        self.assertIsNone(views[2].environment)

    def test_duplicate_fields_cannot_restart_either_timer(self):
        valid = ESP_SNAPSHOT.decode().strip()
        duplicate = valid.replace('"humidity_rh":', '"humidity_rh":2,"humidity_rh":')
        sent, views = self.replay([
            (0.0, ['{"bpm":72,"spo2":99}'], ["BIOHUB,1,-,-,-", valid]),
            (4.4, ['{"bpm":73,"bpm":88,"spo2":97}'], [duplicate]),
            (4.5, [], []),
            (5.0, ['{"bpm":76.5,"spo2":98}'], [valid]),
        ])
        self.assertEqual(sent, [(0.0, b"VITALS,1,72.0,99.0,ok\n"),
                                (5.0, b"VITALS,1,76.5,98.0,ok\n")])
        self.assertEqual(views[1].vitals, views[0].vitals)
        self.assertEqual(views[1].environment, views[0].environment)
        self.assertIsNone(views[2].vitals)
        self.assertIsNone(views[2].environment)
        self.assertEqual(views[3].vitals.bpm, 76.5)
        self.assertEqual(views[3].environment, views[0].environment)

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
                return len(message)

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
