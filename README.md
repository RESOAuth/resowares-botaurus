# RESOWares Botaurus

Four-layer carriers for the [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html). **Every v0.1 design includes the dual SMA breakaway attached.** The first fabrication run is pending.

[![Botaurus-XQ, OL and PI with their SMA breakaways at the same scale](tools/sma/Family-preview.png)](tools/sma/Family.png)

[Bare front](tools/sma/Top-down-bare.png) · [Bare rear](tools/sma/Underside-upright-bare.png) · [Populated boards](tools/sma/Top-down.png) · [Antenna mounting](PI%20-%20Raspberry%20Pi/docs/sma/Snap-assembly.png)

| Model | Host | Supplied PCB (mm) | After separation (mm) | Files |
| --- | --- | --- | --- | --- |
| [Botaurus-XQ](XQ%20-%20XIAO%20and%20QT%20Py/) | Seeed XIAO or Adafruit QT Py ESP32-S3 | 40 × 88.50 | 40 × 70 | [KiCad](XQ%20-%20XIAO%20and%20QT%20Py/design/RESOWares-Botaurus-XQ.kicad_pro) · [Copper](XQ%20-%20XIAO%20and%20QT%20Py/docs/routing/Copper.png) · [Review ZIP](XQ%20-%20XIAO%20and%20QT%20Py/manufacturing/packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) |
| [Botaurus-OL](OL%20-%20Olimex%20ESP32-P4/) | Olimex ESP32-P4-DevKit Rev F | 40 × 154.62 | 40 × 136.12 | [KiCad](OL%20-%20Olimex%20ESP32-P4/design/RESOWares-Botaurus-OL.kicad_pro) · [Copper](OL%20-%20Olimex%20ESP32-P4/docs/routing/Copper.png) · [Review ZIP](OL%20-%20Olimex%20ESP32-P4/manufacturing/packages/RESOWares_Botaurus_OL_0.1_SMD.zip) |
| [Botaurus-PI](PI%20-%20Raspberry%20Pi/) | Raspberry Pi 4 Model B or Pi 5 | 83.50 × 56 | 65 × 56 | [KiCad](PI%20-%20Raspberry%20Pi/design/RESOWares-Botaurus-PI.kicad_pro) · [Copper](PI%20-%20Raspberry%20Pi/docs/routing/Copper.png) · [Review ZIP](PI%20-%20Raspberry%20Pi/manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip) |

Dimensions exclude connector and host overhangs. The host and radio models illustrate placement.

## SMA breakaway

Each board includes the same [40 × 16.50 mm bracket](tools/sma/). Two D-shaped openings on 27 mm centres accept compatible bulkheads. The plated contacts and washer rings carry ground only. Use a separate coax lead from each active radio socket to its antenna.

Leave it flat or [mount it upright](tools/sma/XQ-upright.png). To detach it, disconnect power, cut both exposed rear ground links and support the carrier while separating the two perforated tabs. Dress the edges before fitting pins.

[![Attached strip and clean separation on Botaurus-XQ](tools/sma/XQ-side-by-side.png)](tools/sma/Breakaway-labels.png)

**For assembly and panel routing, keep both tabs and ground links intact.** The [mixed panel layouts](panel/sma/) provide separate factory tabs for six, seven or nine complete units.

## Radio mounting

All models expose a 13 × 13 mm square of ground under U2. The opening belongs to the local NiceRF footprint. Keep this square free of solder and paste. Check the module underside and actual gap before choosing an insulating thermal interface. Solder the 18 edge lands. Physical fit, cooling, RF behaviour and supply performance remain untested.

XQ and OL share a TCA9537 at 0x49 for CE and RESET. OL uses the Rev F I²C pull-ups and brings the spare ports to J4. PI uses direct GPIOs, a CAT24C32 ID EEPROM and a switched 5 V radio supply. The [PI package](PI%20-%20Raspberry%20Pi/manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip), [OL package](OL%20-%20Olimex%20ESP32-P4/manufacturing/packages/RESOWares_Botaurus_OL_0.1_SMD.zip) and [XQ package](XQ%20-%20XIAO%20and%20QT%20Py/manufacturing/packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) specify pre-tinning the 18 U2 edge pads during reflow. The radio is hand soldered afterwards. See the [XQ expander traces](XQ%20-%20XIAO%20and%20QT%20Py/docs/routing/U3.png).

See the [prototype review](panel/fabrication.md) for the HAT+ checks, sourcing and PCBWay constraints. All three package builders use the [same manufacturer part list](panel/parts.csv). Keep the panel folder alongside the board projects when rebuilding.

## Appearance

Use **Qwiic** with a capital Q and lowercase wiic on all Botaurus silkscreens, schematics and documentation. [SparkFun’s Qwiic guidelines](https://www.sparkfun.com/qwiic) permit this label on compatible boards without royalties or attribution.

## Development

All three models use 0603 (1608 metric) resistors rated at 100 mW with 1% tolerance. The 100 nF capacitors use 0805 and the 47 µF and PI-only 100 µF capacitors use 1210. See the [shared parts list](panel/parts.csv).

Each model has one editable KiCad 10 project in its own `design/` folder. Keep the full repository together for the shared tools and parts list. See the [rebuild guide](tools/sma/#reproduce), [verification results](panel/checks.md) and [licence](LICENSE).

| Root command | Result |
| --- | --- |
| `make family-check` | Check all three projects, review packages and all nine bracket pairings |
| `make previews` | Rebuild the family, individual board and copper views |
| `make pcbway` | Rebuild the three single-board review packages and verify the plots |

Use v0.1 for the first run of each model. Advance the version only for a changed design going to fabrication. Development edits and identical reorders keep the current version.
