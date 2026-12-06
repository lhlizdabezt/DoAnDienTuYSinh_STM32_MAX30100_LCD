# v1.3.0 - BioHub sensor bridge and dashboard

- Adds the November 2026 BioHub source for STM32 MAX30100/LCD, ESP32 AHT20 and BH1750, and the Windows Python bridge.
- Documents wiring, USB serial framing, CSV recording, and the dashboard in American English.
- Includes three editable wiring diagrams and a dashboard preview populated by synthetic values.
- Four Python bridge tests passed. The November hardware session verified transport and reconnect behavior; this source release localizes the existing interface.

# v1.2.4 - Hardware demonstration and LCD preview

- Added a still from the 00:02 mark of the bench demonstration and documented the LCD formatting difference between that recording and the current sketch.
- Replaced the moving waveform with a three-stage LCD sequence that uses illustrative values and unbroken, fixed label positions.
- Verified the still and every GIF frame at their native size. Firmware, wiring, simulation, and original coursework are carried forward from the prior release.
