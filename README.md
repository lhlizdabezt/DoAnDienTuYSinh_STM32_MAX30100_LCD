# BioHub and STM32 MAX30100 Sensor Monitor

<p align="center">
  <a href="https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/latest"><img src="https://img.shields.io/github/v/release/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD?style=for-the-badge&logo=github&label=Release" alt="Latest biomedical prototype release" /></a>
  <a href="https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/tags"><img src="https://img.shields.io/github/v/tag/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD?style=for-the-badge&logo=git&label=Tag" alt="Latest repository tag" /></a>
  <img src="https://img.shields.io/badge/MCU-STM32F103C8T6-0f766e?style=for-the-badge" alt="STM32F103C8T6 microcontroller" />
  <img src="https://img.shields.io/badge/Sensor-MAX30100-2563eb?style=for-the-badge" alt="MAX30100 pulse-oximetry sensor" />
</p>

<p align="center">
  <img src="assets/project-hero.svg" alt="STM32 MAX30100 educational monitor overview" width="100%" />
</p>

This biomedical-electronics course prototype reads heart-rate and oxygen-saturation estimates from a MAX30100 module, updates a 16x2 LCD once per second, and mirrors results over `Serial1`. It is an educational demonstrator, not a medical device.

## BioHub extension

The November 2026 BioHub extension connects the STM32 and ESP32 through a two-port Python bridge. The PC records five signals to CSV. An ESP32 access point serves a local dashboard for the MAX30100 heart-rate and SpO2 estimates, AHT20 temperature and humidity, and BH1750 illuminance.

[BioHub setup and wiring](biohub/README.md) · [Windows installer build](biohub/docs/windows-packaging.md) · [Bench verification report](biohub/docs/bench-verification.md) · [BioHub source release](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/latest)

[![BioHub dashboard preview with synthetic readings](biohub/assets/dashboard-preview.png)](biohub/README.md)

## Original STM32 prototype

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

The firmware stops in a visible error state if sensor initialization fails. The callback reports detected beats; it does not perform clinical alarm logic.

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
- The Proteus project and presentation support course review; they do not establish hardware certification.

## FAQ

| Question | Answer |
|---|---|
| Does this repository use MAX30102? | The checked-in firmware includes `MAX30100_PulseOximeter.h`; the public technical description therefore names MAX30100 only. |
| Why call the result an estimate? | The repository contains no calibration or clinical-comparison evidence. |
| What should a reviewer open first? | Start with the BioHub setup guide for the five-channel extension or the original firmware and demonstration for the standalone STM32 monitor. |

<details>
<summary>Contact and professional links</summary>

| Channel | Link |
|---|---|
| GitHub | [lhlizdabezt](https://github.com/lhlizdabezt) |
| LinkedIn | [linkedin.com/in/lhlizdabezt](https://www.linkedin.com/in/lhlizdabezt) |
| Facebook | [facebook.com/wageseadrake](https://www.facebook.com/wageseadrake) |
| Instagram | [instagram.com/lhlizdabezt](https://www.instagram.com/lhlizdabezt) |
| YouTube | [youtube.com/@lhlizdabezt](https://www.youtube.com/@lhlizdabezt) |
| TikTok | [tiktok.com/@wageseadrake](https://www.tiktok.com/@wageseadrake) |
| Email | [22207056@student.hcmus.edu.vn](mailto:22207056@student.hcmus.edu.vn), [luonghailong.work@gmail.com](mailto:luonghailong.work@gmail.com) |
| Phone | [+84 988 114 708](tel:+84988114708) |

</details>
