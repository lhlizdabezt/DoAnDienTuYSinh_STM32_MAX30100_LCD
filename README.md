# BioHub sensor monitor

The STM32 estimates heart rate and oxygen saturation with a MAX30100. A Python bridge forwards the values to an ESP32 and records five channels to CSV. The ESP32 reads temperature, humidity, and illuminance from the AHT20 and BH1750 and serves a local Wi-Fi dashboard.

[Setup and wiring](biohub/) · [Source download](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/latest) · [Windows installer build](biohub/docs/windows-packaging.md) · [Original STM32 project](#original-stm32-prototype)

[![BioHub dashboard with five synthetic readings](biohub/assets/dashboard-preview.png)](biohub/)

The dashboard preview uses synthetic values. This is a classroom prototype for studying data acquisition and serial communication.

## What happens when the STM32 stops reporting?

The ESP32 clears both incoming estimates 4.5 seconds after the last accepted frame. The three local channels continue updating. The [November 2026 bench record](biohub/docs/bench-verification.md) documents that behavior after the PC bridge stopped.

The revised bridge also handles a different case. If the bridge stays open while the STM32 falls silent, a Wi-Fi information response can no longer trigger a retransmission of an old reading. The [offline test record](biohub/docs/serial-check.pdf) shows the timing. Run the [Python and C++ checks](biohub/README.md#check-the-serial-protocol-without-boards) to reproduce the simulated sequence.

## Original STM32 prototype

The earlier standalone sketch reads the MAX30100, updates a 16 × 2 LCD once per second, and mirrors results over `Serial1`. BioHub adds USB CDC and the separate ESP32 link.

| Element | Repository evidence |
|---|---|
| Microcontroller | STM32F103C8T6-compatible STM32duino target |
| Sensor | `MAX30100_PulseOximeter` over I2C through `Wire` |
| Display | LCD1602 in 4-bit parallel mode through `LiquidCrystal` |
| Output cadence | `REPORTING_PERIOD_MS = 1000` |
| Serial diagnostics | `Serial1` at 115200 baud |
| Displayed values | Heart rate in BPM and estimated SpO2 percentage |

## Firmware flow

```text
Initialize Serial1 and LCD
        -> initialize MAX30100 over I2C
        -> service pox.update() continuously
        -> read BPM and SpO2 every second
        -> update LCD1602 and Serial1
```

The firmware stops in a visible error state if sensor initialization fails. The callback reports detected beats. The prototype has no clinical alarm function.

## Repository map

| Path | Purpose |
|---|---|
| [`stm-max30100-lcd.ino`](stm-max30100-lcd.ino) | Firmware, pin map, sensor service loop, LCD output, and serial diagnostics |
| [`STM32F103C8T6 MAX30100 LCD 2025.pdsprj`](STM32F103C8T6%20MAX30100%20LCD%202025.pdsprj) | Proteus project retained as simulation evidence |
| [`22207056_DoAnDienTuYSinh_22DTV_CLC1.pptx`](22207056_DoAnDienTuYSinh_22DTV_CLC1.pptx) | Editable course presentation |
| [`22207056_DoAnYSinh_LuongHaiLong.mp4`](22207056_DoAnYSinh_LuongHaiLong.mp4) | Recorded demonstration |
| [`assets/pulse-wave.gif`](assets/pulse-wave.gif) | Illustrated LCD startup and reporting sequence |
| [`scripts/render_pulse_wave.py`](scripts/render_pulse_wave.py) | Generator for the illustration and static preview |

## Pin assignment

| Signal | STM32 pin |
|---|---|
| LCD RS | `PB12` |
| LCD Enable | `PB14` |
| LCD D4-D7 | `PB15`, `PA8`, `PA9`, `PA10` |
| MAX30100 | Board I2C pins selected by the STM32duino `Wire` implementation |

Confirm the board core, voltage levels, pull-up resistors, and module wiring before powering hardware. The repository does not provide a certified electrical design.

## Run the firmware

1. Install Arduino IDE or another STM32duino-compatible build environment.
2. Install the STM32 board core, `LiquidCrystal`, and a compatible `MAX30100_PulseOximeter` library.
3. Select the correct STM32F103C8T6 board and upload interface.
4. Verify the LCD pin mapping and the board's I2C pins.
5. Upload `stm-max30100-lcd.ino`, then monitor `Serial1` at 115200 baud.
6. Keep a finger steady on the sensor and allow readings to settle before interpreting the display.

## Visual evidence

<p align="center">
  <img src="assets/lcd-hardware-demo.jpg" alt="STM32 prototype and LCD1602 showing example heart-rate and SpO2 results in the recorded bench demonstration" width="640" />
</p>

Still from the recorded bench demonstration at 00:02. The demo shows decimal BPM on the LCD. The current sketch prints whole BPM on the LCD and one decimal place on the serial console.

<p align="center">
  <img src="assets/pulse-wave.gif" alt="Illustrated stages show sensor initialization, updates, and reporting to the LCD and Serial1" width="760" />
</p>

The illustration uses example values to explain the display sequence. See the [static preview](assets/pulse-wave-preview.png) for a single frame or run `python scripts/render_pulse_wave.py` with Pillow to regenerate both assets.

## Original prototype downloads

| Artifact | Purpose |
|---|---|
| [Firmware](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/download/v1.2.4/stm-max30100-lcd.ino) | STM32duino source used by the prototype |
| [Editable presentation](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/download/v1.2.4/22207056_DoAnDienTuYSinh_22DTV_CLC1.pptx) | Course presentation |
| [Recorded demonstration](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/download/v1.2.4/22207056_DoAnYSinh_LuongHaiLong.mp4) | Prototype demonstration video |
| [Proteus project](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/download/v1.2.4/STM32F103C8T6-MAX30100-LCD-2025.pdsprj) | Simulation project |
| [Source snapshot](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/download/v1.2.4/DoAnDienTuYSinh_STM32_MAX30100_LCD-source-v1.2.4.zip) | Tracked source and supporting artifacts |
| [Hardware still](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/download/v1.2.4/lcd-hardware-demo.jpg) | Frame from the repository demonstration video |
| [LCD sequence](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/download/v1.2.4/pulse-wave.gif) | Animated illustration with example values |

## Safety and limitations

- Not certified for diagnosis, treatment, clinical monitoring, or safety-critical use.
- No calibration study, reference-instrument comparison, uncertainty budget, or clinical dataset is included.
- MAX30100 estimates depend on sensor contact, motion, perfusion, ambient light, and library behavior.
- The Proteus project and presentation document the original coursework.

## FAQ

| Question | Answer |
|---|---|
| Does this repository use MAX30102? | The firmware uses the MAX30100 module and its `MAX30100_PulseOximeter.h` library. |
| Why call the result an estimate? | The repository contains no calibration or clinical-comparison evidence. |
| What should a reviewer open first? | Start with the BioHub setup guide for the five-channel extension or the original firmware and demonstration for the standalone STM32 monitor. |

[Luong Hai Long](https://github.com/lhlizdabezt) · [LinkedIn](https://www.linkedin.com/in/lhlizdabezt)
