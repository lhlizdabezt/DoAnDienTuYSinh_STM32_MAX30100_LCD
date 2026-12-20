# v1.3.4 - Reject duplicate serial fields and replay the bridge output

The Python bridge rejects repeated JSON fields from either board. In a [12-snapshot replay](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/blob/v1.3.4/biohub/README.md#worked-timing-example), version 1.3.3 forwarded two valid readings and two malformed frames. Version 1.3.4 forwarded only the two valid readings. The receiver cleared the pair 4,500 ms after the first valid packet and accepted the next valid frame. All three simulated environmental channels remained available.

All 15 Python tests passed. The [offline checks](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/blob/v1.3.4/biohub/README.md#check-the-serial-protocol-without-boards) also verified 16 standalone receiver snapshots and 12 combined snapshots with Python 3.14.3, pySerial 3.5, and GCC 16.1.0. Both board programs remain unchanged. The November bench session used BioHub 1.1.0.

Download **BioHub-source-v1.3.4.zip** for the source and instructions. **bridge-replay.txt** contains the simulated timeline. The included **serial-check.pdf** documents the earlier v1.3.3 checks.

# v1.3.3 - Serial forwarding and timeout checks

The Python bridge now waits for a new STM32 frame after a delayed ESP32 connection. Repeated Wi-Fi information replies no longer cause an old measurement to restart the receiver’s timeout. The bridge also rejects malformed numeric fields and reconnects after incomplete writes.

The [test record](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/blob/v1.3.3/biohub/docs/serial-check.pdf) describes 12 Python tests and 16 receiver snapshots with simulated inputs. The original November bench test used BioHub 1.1.0. This revision preserves the board firmware and has only been tested offline.

The download includes the [source and instructions](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/tree/v1.3.3/biohub), wiring diagrams, test code, and Windows packaging recipe.

# v1.3.2 - BioHub Windows installer recipe

- Published the Inno Setup recipe and build steps for a per-user Windows x64 installation of the English BioHub bridge. The release contains the recipe, application, and firmware source.
- Ran four bridge regression tests, launched the frozen desktop app, and compiled the installer with Inno Setup 6.7.4 on Windows 11.

# v1.3.1 - BioHub setup and bench report

- Added the Board Manager setup procedure for both firmware targets and clarified how to run the public source release.
- Published the November 27, 2026 bench verification report in English. The report identifies the checks performed and separates bench observations from sensor calibration.
- Re-ran all four Python bridge tests against the published source.

# v1.3.0 - BioHub sensor bridge and dashboard

- Adds the November 2026 BioHub source for STM32 MAX30100/LCD, ESP32 AHT20 and BH1750, and the Windows Python bridge.
- Documents wiring, USB serial framing, CSV recording, and the dashboard in American English.
- Includes three editable wiring diagrams and a dashboard preview populated by synthetic values.
- Four Python bridge tests passed. The November hardware session verified transport and reconnect behavior; this source release localizes the existing interface.

# v1.2.4 - Hardware demonstration and LCD preview

- Added a still from the 00:02 mark of the bench demonstration and documented the LCD formatting difference between that recording and the current sketch.
- Replaced the moving waveform with a three-stage LCD sequence that uses illustrative values and unbroken, fixed label positions.
- Verified the still and every GIF frame at their native size. Firmware, wiring, simulation, and original coursework are carried forward from the prior release.
