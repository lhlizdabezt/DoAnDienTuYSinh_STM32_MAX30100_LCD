# STM32 Biomedical SpO2 and Heart-Rate Monitor

![Profile](https://img.shields.io/badge/Profile-lhlizdabezt-0B3D91?style=for-the-badge)
![Writing](https://img.shields.io/badge/Writing-IEEE%20and%20Harvard%20style-1F6F5B?style=for-the-badge)
![Language](https://img.shields.io/badge/Language-English%20US-7A1E3A?style=for-the-badge)
![Review](https://img.shields.io/badge/Status-Reviewer%20Ready-333333?style=for-the-badge)

![STM32 Biomedical SpO2 and Heart-Rate Monitor reviewer card](assets/reviewer-card.svg)

## Executive Summary

This repository documents an embedded biomedical electronics prototype that reads pulse-oximetry data through the MAX30100 or MAX30102 family, processes heart-rate and SpO2 values on an STM32F103C8T6 board, and displays the result through an LCD1602 module. The public presentation is scoped as an educational engineering prototype, not a certified medical device.

## Project Snapshot

| Field | Details |
|---|---|
| Repository | [lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD) |
| Portfolio Track | Biomedical electronics, STM32 firmware, sensor integration, and display evidence |
| Public Status | Reviewer-ready English guide with release-backed evidence |
| Latest Release | [Open stable release](https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/releases/latest) |
| Owner Profile | [lhlizdabezt](https://github.com/lhlizdabezt) |
| Contact | 22207056@student.hcmus.edu.vn; luonghailong.work@gmail.com; Tel: +84988114708 |

## Reviewer Evidence Map

- Firmware source for sensor acquisition, display output, and serial monitoring.
- Proteus and visual assets that support the hardware integration narrative.
- English reviewer notes that clarify educational scope and safety limitations.
- Release-backed visual evidence for seminar, HR, and academic review.

## Implementation Review Notes

| Review Point | What To Check |
|---|---|
| Problem framing | Confirm that the README explains the engineering purpose without exaggerated claims. |
| Technical evidence | Inspect the source folders, reports, scripts, schematics, or visual assets listed below. |
| Reproducibility | Use the local instructions where tools are available, or rely on the release snapshot for portfolio review. |
| Communication quality | Check headings, captions, tables, and release notes for clear English technical writing. |
| Professional boundary | Treat the repository as educational or portfolio evidence unless the source explicitly proves production deployment. |

## Repository Structure

| Path | Reviewer Purpose |
|---|---|
| `*.ino` | Firmware sketch for the STM32 biomedical monitoring prototype. |
| `assets/` | Pulse-wave visuals, generated reviewer card, and release images. |
| `scripts/` | Utility scripts used to render public visual evidence. |
| `RELEASE_NOTES.md` | Release changelog for the English reviewer guide. |

## How To Review

- Read the educational scope first so the prototype is not mistaken for a medical product.
- Inspect the firmware to understand sensor reading, display update, and serial-output flow.
- Review the pulse-wave visual assets for demonstration context.
- Use the latest release as the stable portfolio snapshot.

## How To Use Or Inspect Locally

- Open the firmware sketch in Arduino IDE or a compatible STM32duino workflow.
- Connect the pulse-oximetry sensor through I2C and the LCD1602 through the documented display wiring.
- Upload to an STM32F103C8T6-compatible board after confirming board support and library dependencies.
- Use the serial monitor and LCD output for educational validation only.

## Visual Evidence

![Animated English reviewer card.](assets/reviewer-card.svg)

*Animated English reviewer card.*

![Pulse-wave preview for the biomedical prototype.](assets/pulse-wave-preview.png)

*Pulse-wave preview for the biomedical prototype.*

## Release, Tags, And Topics

- Current release target: `reviewer-guide-2026-06-02`.
- Recommended topic set: `stm32, max30100, pulse-oximeter, lcd1602, i2c, biomedical-electronics, embedded-systems, proteus, firmware, sensor-integration`.
- Release notes are maintained in [`RELEASE_NOTES.md`](RELEASE_NOTES.md) for stable reviewer traceability.
- The release archive is intended for HR review, seminar evidence, and academic portfolio verification.

## Contact And Professional Links

| Channel | Link |
|---|---|
| GitHub | [https://github.com/lhlizdabezt](https://github.com/lhlizdabezt) |
| LinkedIn | [https://www.linkedin.com/in/lhlizdabezt](https://www.linkedin.com/in/lhlizdabezt) |
| Facebook | [https://www.facebook.com/wageseadrake](https://www.facebook.com/wageseadrake) |
| Instagram | [https://www.instagram.com/lhlizdabezt](https://www.instagram.com/lhlizdabezt) |
| YouTube | [https://www.youtube.com/@lhlizdabezt](https://www.youtube.com/@lhlizdabezt) |
| TikTok | [https://www.tiktok.com/@wageseadrake](https://www.tiktok.com/@wageseadrake) |
| Academic Email | [22207056@student.hcmus.edu.vn](mailto:22207056@student.hcmus.edu.vn) |
| Professional Email | [luonghailong.work@gmail.com](mailto:luonghailong.work@gmail.com) |
| Phone | [+84988114708](tel:+84988114708) |

## FAQ

| Question | Answer |
|---|---|
| Is this a medical device? | No. It is an educational prototype and is not certified for diagnosis, treatment, or clinical monitoring. |
| Why are MAX30100 and MAX30102 both mentioned? | They belong to the same pulse-oximetry learning context; reviewers should verify the exact sensor module used in the local build. |
| What is the engineering value? | The project demonstrates embedded sensor integration, display control, timing awareness, and public documentation discipline. |

## Scope And Boundaries

- This repository is presented as public engineering portfolio evidence.
- Claims are intentionally limited to what the repository, report, source files, simulations, or visual assets can support.
- Public text is written in English (United States) for HR, faculty, and engineering reviewers.
- SVG text is kept ASCII-safe to reduce rendering errors, mojibake, and missing-glyph blocks.
- Motion visuals avoid moving dotted paths, curved connector lines, and text-over-line compositions.

## Writing Standard

The public README, release notes, captions, and reviewer-facing metadata are written in a restrained IEEE and Harvard-inspired style: concise, evidence-first, technically accurate, and suitable for Electronics and Telecommunications portfolio review.
