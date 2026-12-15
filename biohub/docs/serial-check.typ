#set document(title: "BioHub | Serial forwarding and sample expiration", author: "Luong Hai Long")
#set page(paper: "a4", margin: (x: 19mm, y: 17mm))
#set text(font: "Times New Roman", size: 11.5pt, lang: "en", region: "US", fill: rgb("#132c3f"))
#set par(leading: 0.64em, spacing: 0.72em)
#let ink = rgb("#006964")
#show heading: set text(font: "Linux Biolinum", fill: ink)
#show heading.where(level: 1): set text(size: 21pt)
#show heading.where(level: 2): set text(size: 14pt)
#show heading: set block(above: 13pt, below: 6pt)
#show link: underline
#let source = "https://github.com/lhlizdabezt/DoAnDienTuYSinh_STM32_MAX30100_LCD/blob/v1.3.3/biohub/"
#text(font: "Linux Biolinum", size: 10.5pt, weight: "bold")[BIOHUB   /   EMBEDDED SYSTEMS #h(1fr) SOFTWARE TEST RECORD   /   v1.3.3]
#line(length: 100%, stroke: 0.8pt + ink)
= When should the dashboard clear a reading?
#text(size: 10.5pt)[Luong Hai Long #h(1fr) December 2026]

The PC runs a Python bridge between an STM32 and an ESP32. A valid serial frame starts a 4,500~ms timer on the ESP32. If the STM32 stops reporting, the dashboard should clear both incoming values while the three environmental channels remain available.

== Failure and correction
The earlier bridge could send a stored reading again when the ESP32 replied to a Wi-Fi information request. Because the receiver records arrival time, a duplicate restarted the timer. The revised bridge forwards only the newest valid STM32 frame received during the current polling cycle. It waits for a new frame if the ESP32 confirms its connection later.

== Two offline checks
The #link(source + "test_bridge.py")[Python tests] capture serial writes. The #link(source + "tests/check_receiver.py")[receiver test] compiles the parser and snapshot functions from #link(source + "firmware/ESP32Hub/ESP32Hub.ino")[the ESP32 firmware] with a simulated clock and serial port. Both tests use the same example timeline. Each runs independently.

#table(
 columns: (21%, 40%, 39%), inset: (x: 6pt, y: 6pt), align: left,
 stroke: (x: none, y: 0.4pt + rgb("#aac2c2")),
 fill: (x, y) => if y == 0 {rgb("#def0ec")},
 table.header([*Clock (ms)*], [*Simulated event*], [*Observed behavior*]),
 [5,000], [The receiver gets the complete frame with two synthetic values.], [The receiver reports 72.0~bpm and 99.0% oxygen saturation.],
 [8,040], [The bridge receives an information reply. The receiver test injects the corresponding query.], [The bridge sends no duplicate reading. The receiver retains the earlier values.],
 [9,499], [The receiver polls after 4,499~ms without a new valid frame.], [The two incoming values are still available.],
 [9,500], [The elapsed interval reaches 4,500~ms.], [Both incoming fields become `null`. Temperature, humidity, and illuminance remain available.],
)

== Reproduce the results
From the `biohub` directory, install pySerial 3.5 in a Python environment and make a C++17 compiler available as `g++`. Run the commands below. The checks require no boards, network access, or stored sensor data.

#block(width: 100%, inset: 9pt, fill: rgb("#eef4f3"))[
  #set text(size: 10.5pt)
  `python -m unittest -v` #h(1fr) 12 tests passed \
  `python tests/check_receiver.py` #h(1fr) 16 snapshots matched
]

The receiver checks also cover a split frame, malformed input, and timer wraparound. They use fixed environmental inputs. The #link(source + "docs/bench-verification.md")[November 2026 hardware session] tested BioHub 1.1.0 on one bench. The revised bridge has only been checked in software. These results establish neither sensor accuracy nor clinical performance.
