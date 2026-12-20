# BioHub Sensor Monitor

BioHub extends the STM32 MAX30100 course prototype with a two-port Python bridge, session-based CSV logging, and an ESP32 dashboard. The STM32 retains its LCD1602 display and sends heart-rate and peripheral oxygen-saturation estimates to the PC. The ESP32 adds temperature, relative humidity, and illuminance from an AHT20 and BH1750.

![BioHub ESP32 dashboard with illustrative values](assets/dashboard-preview.png)

The dashboard preview uses synthetic readings. The November 27, 2026 bench test used the STM32, ESP32, and both environmental sensors.

## Hardware and firmware

![System connections for STM32, ESP32, and the PC bridge](assets/01-system-connections.svg)

| Platform | Interfaces and purpose |
| --- | --- |
| STM32F103C8T6 Blue Pill | I2C1 to MAX30100 at `0x57`, LCD1602 in 4-bit mode, and USB CDC to the PC |
| ESP32 Dev Module | I2C at 100 kHz on GPIO21 (SDA) and GPIO22 (SCL), USB-to-UART to the PC, and a local Wi-Fi access point |
| Windows PC | Python 3.10 or newer, Tkinter, and pySerial for connection handling, forwarding, and CSV export |

### Set up Arduino IDE

Use Arduino IDE 2. Open **File > Preferences** and add the [STM32duino package index](https://raw.githubusercontent.com/stm32duino/BoardManagerFiles/main/package_stmicroelectronics_index.json) and the [Espressif stable package index](https://espressif.github.io/arduino-esp32/package_esp32_index.json) in **Additional Boards Manager URLs**. Install **STM32 MCU based boards** version **2.12.0** and **esp32 by Espressif Systems** version **3.3.5** in **Boards Manager**. Install **LiquidCrystal 1.0.7** and **MAX30100lib 1.2.1** in **Library Manager** for the STM32 sketch.

### Wire and program the boards

1. Disconnect power before wiring. Check the breakout pin labels and confirm that the ESP32 expansion board supplies 3.3 V.
2. Wire the STM32 using the [MAX30100, LCD, and SWD diagram](assets/02-stm32-max30100-lcd-swd.svg). Open [STM32BioHub.ino](firmware/STM32BioHub/STM32BioHub.ino). Select **Generic STM32F1 series** and **BluePill F103C8**, enable generic USB CDC, and use ST-LINK over SWD.
3. Wire the ESP32 using the [AHT20 and BH1750 diagram](assets/03-esp32-aht20-bh1750.svg). Select **ESP32 Dev Module**, open [ESP32Hub.ino](firmware/ESP32Hub/ESP32Hub.ino), and upload through the ESP32 USB port.
4. Connect both boards to the PC with data-capable USB cables. Close any serial monitors before starting the bridge.

The AHT20 uses address `0x38`. Remove a DHT20 on the same bus before installing the AHT20. The BH1750 uses `0x23` with ADD pulled low and `0x5C` with ADD pulled high. Verify pull-up voltage and the wiring for your specific breakout.

## Start the bridge

The public BioHub release contains firmware and application source. Follow the [Windows installer build guide](docs/windows-packaging.md) to create a per-user installer, or use the steps below to run the bridge from source.

1. Open PowerShell in `biohub/` and create the Python environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

2. Select the STM32 and ESP32 COM ports, then select **Connect**. Use **Refresh ports** if Windows assigned new port numbers.
3. Join the ESP32 Wi-Fi network using the network name and password displayed in BioHub. Open `http://192.168.4.1/` on the connected device. The access point serves a local page and does not provide internet access.
4. Keep the bridge running for STM32 updates. When CSV recording is enabled, use **Open CSV folder** to find one file per connection session. Source runs save CSV files under `data/`.

## Data and validation

| Signal | Source | Unit |
| --- | --- | --- |
| Heart rate and SpO2 | MAX30100 via STM32 and PC bridge | bpm and % |
| Air temperature and relative humidity | AHT20 on ESP32 | °C and % RH |
| Illuminance | BH1750 on ESP32 | lx |

USB serial links use 115200 bit/s, 8N1, and newline-delimited frames. The PC forwards vital signs to the ESP32 as `VITALS,1,<bpm>,<spo2>,<status>`. The browser polls `GET /api/telemetry` about once per second. Missing values appear as `null` in JSON and blank fields in CSV. After 4.5 seconds without a valid forwarded frame, the ESP32 expires the pulse-oximeter values while the environmental channels continue updating.

The [November 27 bench verification report](docs/bench-verification.md) records the successful five-channel CSV run, stale-reading expiration, and link recovery after restart. The current bridge sends a vital-sign frame only when it reads a valid STM32 frame in that polling cycle and has confirmed the ESP32 connection. A delayed connection can therefore wait one more reporting interval for the next reading. The PC can still display and log a recent sample while it waits.

## Check the serial protocol without boards

From `biohub/`, use the Python environment above and put a C++17 compiler named `g++` on your PATH. The checks need no boards or network connection.

~~~powershell
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe tests\check_receiver.py
.\.venv\Scripts\python.exe tests\check_bridge_receiver.py
~~~

| Check | Scope | Expected result |
| --- | --- | --- |
| [Python bridge](test_bridge.py) | Serial input, duplicate JSON fields, connection handling, CSV output, and freshness | 15 tests pass |
| [C++ receiver](tests/check_receiver.py) | Split and malformed packets, timeouts, and a 32-bit timer wrapping to zero | 16 snapshots match |
| [Bridge and receiver](tests/check_bridge_receiver.py) | Forwarded bytes, returned telemetry, and changing environmental values | 12 snapshots match |

The tests compile the serial and telemetry functions from [ESP32Hub.ino](firmware/ESP32Hub/ESP32Hub.ino) with a [simulated clock, serial port, and sensors](tests/receiver.cpp). The integration test captures every byte the Python bridge writes to the simulated ESP32 port, including information requests. It feeds those bytes to the receiver, then replays the receiver’s JSON output through the bridge on the following poll. The test checks both directions and verifies that the returned snapshots do not change the outgoing bytes.

### Worked timing example

At 5,000 ms, the bridge finishes reading a split STM32 frame and sends `VITALS,1,72.0,99.0,ok`. At 9,000 ms, it receives `{"bpm":73,"bpm":88,"spo2":97}`. Version 1.3.3 kept the second heart rate. The bridge now rejects a repeated field anywhere in a JSON frame from either board. A rejected frame leaves the previous data and its expiration time unchanged.

| Simulated time (ms) | Event | Receiver result |
| ---: | --- | --- |
| 5,000 | First complete valid frame | 72.0 bpm and 99.0% SpO2 |
| 8,040 | ESP32 information reply | No retransmission |
| 9,000 and 9,400 | Repeated field, then out-of-range SpO2 | Last valid pair remains |
| 9,499 | 4,499 ms since the last accepted packet | 72.0 bpm and 99.0% SpO2 |
| 9,500 | 4,500 ms elapsed | Offline with both fields set to `null` |
| 10,000 | Next valid frame | 76.5 bpm and 98.0% SpO2 |

At expiration, the simulated AHT20 inputs change from 26.2 °C and 58.5% RH to 26.3 °C and 58.4% RH. The simulated BH1750 input changes from 0 to 120 lx. All three values reach the PC on its next poll. These timestamps are selected test points. The physical dashboard refreshes about once a second.

The [v1.3.3 test record](docs/serial-check.pdf) describes the two earlier, independent checks. Version 1.3.4 adds the combined replay and leaves both boards’ firmware unchanged. The [hardware session](docs/bench-verification.md) used BioHub 1.1.0. The replay does not test the radio, sensor accuracy, or the board toolchain.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing COM port | Use a data-capable cable, check Device Manager, and close other serial tools. |
| Room readings with blank heart rate or SpO2 | Keep the PC bridge open and check the STM32 COM selection, sensor contact, and I2C wiring. |
| Temperature and humidity missing | Check 3.3 V, common ground, SDA/SCL, and any duplicate device at `0x38`. |
| Dashboard unavailable | Join the ESP32 access point before opening `192.168.4.1`. |

BioHub is a biomedical electronics teaching prototype. The bench checks established transport, presentation, and reconnect behavior. Sensor accuracy and clinical performance were outside the test scope.

## References

- [ESP32 Arduino Wi-Fi API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/wifi.html)
- [ESP32 Arduino I2C API](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/i2c.html)
- [Arduino ESP32 installation](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html)
- [STM32duino installation](https://github.com/stm32duino/Arduino_Core_STM32/wiki/Getting-Started)
- [MAX30100 Arduino library](https://github.com/oxullo/Arduino-MAX30100)
- [pySerial API](https://pyserial.readthedocs.io/en/latest/pyserial_api.html)
