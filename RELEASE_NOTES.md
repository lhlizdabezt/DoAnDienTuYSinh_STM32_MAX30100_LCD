# v1.2.2 - Firmware and Evidence Correction

## Changes

- Replaced the generic reviewer template with a firmware-led technical guide.
- Corrected the public sensor description to MAX30100, matching the checked-in library and source.
- Translated firmware comments, LCD labels, and serial diagnostics to ASCII-safe US English.
- Documented the exact display pins, one-second reporting period, 115200-baud diagnostics, and error behavior.
- Preserved the Proteus project, editable presentation, demonstration video, and generated visual assets.

## Verification

- Firmware structure and visible output strings were reviewed against `stm-max30100-lcd.ino`.
- README links and local media references were checked against tracked files.
- SVG assets were rendered and checked for ASCII safety, clipping, and connector-line interference.

## Boundary

This is an educational biomedical-electronics prototype. It is not calibrated, clinically validated, or certified as a medical device.
