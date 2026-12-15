# BioHub Bench Verification

The November 27, 2026 bench session used BioHub 1.1.0 on Windows 11 x64, an STM32F103C8T6 Blue Pill with MAX30100 and LCD1602, and an ESP32 Dev Module with AHT20 and BH1750.

It checked firmware programming, transport over both USB links, CSV logging, and the ESP32 dashboard. The original record accompanied the BioHub 1.1.0 Windows handoff.

| Check | Method | Observed result |
| --- | --- | --- |
| ESP32 firmware installation | Build with Arduino ESP32 core 3.3.5, write the application image, and verify its flash hash. | The application image verified and the ESP32 reported AHT20 and BH1750 readings. |
| AHT20 driver behavior | Exercise the driver with mocked I2C responses. | The bench record covers initialization, measurement timing, busy status, CRC-8 failure, sensor absence, and retry. |
| STM32 measurement path | Connect the STM32 through USB CDC and observe the LCD1602 during a stable finger placement. | The operator confirmed heart-rate and SpO2 values on the LCD. |
| Five-channel acquisition | Run the bridge, open the dashboard API on the ESP32 access point, and inspect the session CSV. | The API and logged CSV rows contained heart rate, SpO2, temperature, relative humidity, and illuminance together. |
| Link interruption and recovery | Stop the PC bridge, observe ESP32 telemetry, and restart the bridge. | The ESP32 reported the STM32 as offline and cleared the stale vitals while retaining environmental updates. Restart restored STM32 telemetry. |
| Windows application | Install the 1.1.0 handoff and start it with a PATH limited to Windows directories. | The application started with its bundled Python runtime on the test PC. |
| Dashboard layout | Inspect the dashboard at viewport widths of 390 and 1440 pixels. | The page loaded at both widths. |

## Repeat the transport checks

1. Connect both sensor boards as shown in the [setup guide](../README.md) and start the PC bridge with session CSV recording enabled.
2. Open `http://192.168.4.1/api/telemetry` from a device connected to the ESP32 access point. Compare the five displayed fields with the session CSV and verify that each field uses the documented units.
3. Stop the PC bridge while leaving the ESP32 powered. Allow at least 4.5 seconds for forwarded vitals to expire and one refresh interval for the dashboard to update. Confirm that the two vital fields become empty while environmental updates continue. Restart the bridge and confirm that the vitals return.
4. Run [the current bridge regression tests](../test_bridge.py) from the `biohub` folder with `python -m unittest -v`.

The bench session covered one hardware setup and one Windows 11 system. Sensor calibration, comparison with reference instruments, clinical performance, and installation on a separate clean Windows system were outside its scope. The values in the repository dashboard preview are synthetic.
