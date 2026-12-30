# RESOWares Botaurus

Four-layer carriers for the [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html). All three models are at **v0.1**, ahead of the first fabrication run.

[![Populated Botaurus-XQ, Botaurus-OL and Botaurus-PI at the same scale](panel/populated-preview.png)](panel/populated.png)

[PI carrier without the host](panel/populated-carriers.png) · [Bare carriers](panel/family.png)

The dimensions refer to each carrier. The top views use illustrative STEP models for the hosts and radios.

| Model | Host | PCB | KiCad 10 |
| --- | --- | --- | --- |
| [Botaurus-XQ](XQ%20-%20XIAO%20and%20QT%20Py/) | Seeed XIAO or Adafruit QT Py ESP32-S3 | 40 × 69 mm | [Project](XQ%20-%20XIAO%20and%20QT%20Py/design/RESOWares-Botaurus-XQ.kicad_pro) · [Board](XQ%20-%20XIAO%20and%20QT%20Py/design/RESOWares-Botaurus-XQ.kicad_pcb) · [Schematic](XQ%20-%20XIAO%20and%20QT%20Py/design/RESOWares-Botaurus-XQ.kicad_sch) |
| [Botaurus-OL](OL%20-%20Olimex%20ESP32-P4/) | Olimex ESP32-P4-DevKit Rev F | 40 × 138 mm | [Project](OL%20-%20Olimex%20ESP32-P4/design/RESOWares-Botaurus-OL.kicad_pro) · [Board](OL%20-%20Olimex%20ESP32-P4/design/RESOWares-Botaurus-OL.kicad_pcb) · [Schematic](OL%20-%20Olimex%20ESP32-P4/design/RESOWares-Botaurus-OL.kicad_sch) |
| [Botaurus-PI](PI%20-%20Raspberry%20Pi/) | Raspberry Pi 4 Model B or Pi 5 | 65 × 56 mm | [Project](PI%20-%20Raspberry%20Pi/design/RESOWares-Botaurus-PI.kicad_pro) · [Board](PI%20-%20Raspberry%20Pi/design/RESOWares-Botaurus-PI.kicad_pcb) · [Schematic](PI%20-%20Raspberry%20Pi/design/RESOWares-Botaurus-PI.kicad_sch) |

## Optional SMA strips and mixed panels

Each carrier has a separate [SMA option](tools/sma/README.md) with a detachable antenna bracket. The [PCBWay panel layouts](panel/sma/README.md) combine six, seven or nine carriers. Keep both ground links and the SMA strip attached to each unit during factory separation.

## Radio mounting

All models expose a 13 × 13 mm square of ground under U2. The opening belongs to the local NiceRF footprint. Keep this square free of solder and paste. Check the module underside and actual gap before choosing an insulating thermal interface. Solder the 18 edge lands. Physical fit, cooling, RF behaviour and supply performance remain untested.

XQ and OL share a TCA9537 at 0x49 for CE and RESET. OL uses the Rev F I²C pull-ups and brings the spare ports to J4. PI uses direct GPIOs, a CAT24C32 ID EEPROM and a switched 5 V radio supply. The [PI package](PI%20-%20Raspberry%20Pi/manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip), [OL package](OL%20-%20Olimex%20ESP32-P4/manufacturing/packages/RESOWares_Botaurus_OL_0.1_SMD.zip) and [XQ package](XQ%20-%20XIAO%20and%20QT%20Py/manufacturing/packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) specify pre-tinning the 18 U2 edge pads during reflow. The radio is hand soldered afterwards. See the [XQ expander traces](XQ%20-%20XIAO%20and%20QT%20Py/docs/routing/U3.png).

See the [prototype review](panel/fabrication.md) for the HAT+ checks, sourcing and PCBWay constraints. All three package builders use the [same manufacturer part list](panel/parts.csv). Keep the panel folder alongside the board projects when rebuilding.

## Appearance

Use **Qwiic** with a capital Q and lowercase wiic on all Botaurus silkscreens, schematics and documentation. [SparkFun’s Qwiic guidelines](https://www.sparkfun.com/qwiic) permit this label on compatible boards without royalties or attribution.

## Development

All three models use 0603 (1608 metric) resistors rated at 100 mW with 1% tolerance. The 100 nF capacitors use 0805 and the 47 µF and PI-only 100 µF capacitors use 1210. See the [shared parts list](panel/parts.csv).

Each folder contains its own design, libraries, assembly notes and checks. The individual root Make targets still build Botaurus-XQ. Run `make family-check` with KiCad 10, Python, sexpdata and Shapely to check all three designs. See the [shared verification results](panel/checks.md), [nine-board fit study](panel/) and [licence](LICENSE).

Use v0.1 for the first run of each model. Advance the version only for a changed design going to fabrication. Development edits and identical reorders keep the current version.
