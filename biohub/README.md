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

The [test record](docs/serial-check.pdf) follows a simulated frame through an ESP32 information request and the exact 4.5-second expiration boundary. Run the 12 [Python tests](test_bridge.py) from `biohub/` using the environment above.

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

To test the receiving side with a C++17 compiler, put `g++` on your PATH and run the following command in the same directory.

```powershell
.\.venv\Scripts\python.exe tests\check_receiver.py
```

The [receiver test](tests/check_receiver.py) compiles the serial parser and telemetry functions from [ESP32Hub.ino](firmware/ESP32Hub/ESP32Hub.ino) with a [simulated clock, serial port, and sensor inputs](tests/receiver.cpp). It checks 16 snapshots covering split input, malformed packets, expiration, and the 32-bit millisecond timer wrapping to zero. It uses the host compiler and leaves the hardware untouched. This test does not cover radio performance, sensor calibration, or the board toolchain.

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
