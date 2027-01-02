# RESOWares Botaurus

Four-layer carriers for the [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html). **Every v0.1 design includes the dual SMA breakaway attached.** The first fabrication run is pending.

[![Botaurus-XQ, OL and PI with their SMA breakaways at the same scale](tools/sma/Family-preview.png)](tools/sma/Family.png)

[Four layers across all three boards](tools/sma/Copper-family.png) · [Zoomable SVG](tools/sma/Copper-family.svg)

[Bare front](tools/sma/Top-down-bare.png) · [Bare rear](tools/sma/Underside-upright-bare.png) · [Populated boards](tools/sma/Top-down.png) · [Antenna mounting](PI%20-%20Raspberry%20Pi/docs/sma/Snap-assembly.png)

| Model | Host | Supplied PCB (mm) | After separation (mm) | Files |
| --- | --- | --- | --- | --- |
| [Botaurus-XQ](XQ%20-%20XIAO%20and%20QT%20Py/) | Seeed XIAO or Adafruit QT Py ESP32-S3 | 40 × 88.50 | 40 × 70 | [KiCad](XQ%20-%20XIAO%20and%20QT%20Py/design/RESOWares-Botaurus-XQ.kicad_pro) · [Copper](XQ%20-%20XIAO%20and%20QT%20Py/docs/routing/Copper.png) · [Review ZIP](XQ%20-%20XIAO%20and%20QT%20Py/manufacturing/packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) |
| [Botaurus-OL](OL%20-%20Olimex%20ESP32-P4/) | Olimex ESP32-P4-DevKit Rev F | 40 × 154.62 | 40 × 136.12 | [KiCad](OL%20-%20Olimex%20ESP32-P4/design/RESOWares-Botaurus-OL.kicad_pro) · [Copper](OL%20-%20Olimex%20ESP32-P4/docs/routing/Copper.png) · [Review ZIP](OL%20-%20Olimex%20ESP32-P4/manufacturing/packages/RESOWares_Botaurus_OL_0.1_SMD.zip) |
| [Botaurus-PI](PI%20-%20Raspberry%20Pi/) | Raspberry Pi 4 Model B or Pi 5 | 83.50 × 56 | 65 × 56 | [KiCad](PI%20-%20Raspberry%20Pi/design/RESOWares-Botaurus-PI.kicad_pro) · [Copper](PI%20-%20Raspberry%20Pi/docs/routing/Copper.png) · [Review ZIP](PI%20-%20Raspberry%20Pi/manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip) |

Dimensions exclude connector and host overhangs. The host and radio models illustrate placement. XQ (four holes), OL (six) and each SMA strip (one) use 3.3 mm unplated holes for M3 screws. The four PI carrier mounts take M2.5 screws through 2.75 mm unplated holes.

## SMA breakaway

Each board includes the same [40 × 16.50 mm bracket](tools/sma/). Two D-shaped openings on 27 mm centres accept compatible bulkheads. The plated contacts and washer rings carry ground only. Use a separate coax lead from each active radio socket to its antenna.

Leave it flat or [mount it upright](tools/sma/XQ-upright.png). Ground crosses both tabs on all four layers. Cutting the rear copper alone leaves the strip grounded. To detach it, disconnect power, support both pieces and trim through both perforation rows. Dress the edges and check for loose copper before fitting pins.

[![Attached strip and clean separation on Botaurus-XQ](tools/sma/XQ-side-by-side.png)](tools/sma/Breakaway-labels.png)

**For assembly and panel routing, keep both tabs and all four ground connections per tab intact.** The [compact 193 × 196 mm panel](panel/sma/README.md#six-carrier-pcbway-files) fits two of each model. [Other layouts](panel/sma/) support three, seven or nine complete units.

**Panel review** - The mixed panels include the XQ battery window, the open PI cable notch and a 15 × 15 mm radio ground opening on each carrier. Retain both SMA tabs and their ground connections on all four layers. Confirm tooling and supported separation with PCBWay before fabrication.

## Radio supply

All three carriers use JP1 closed for 5 V and JP2 open by default. Power down, cut JP1 and verify isolation before bridging JP2 for 3.3 V. Never close both. On PI the jumpers feed U3, which switches radio VCC. Check the radio voltage and host current budget before using 3.3 V.

For a separate radio supply on XQ or OL leave both open and use XQ J3.1 or OL J1.1 with pin 2 as ground. XQ J2.1 remains on host 5 V.

## Radio mounting

All three boards carry the two-line legend “NiceRF” over “LoRa Module”. The [LoRa2021F33-2G4](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=6) is the reference module for v0.1. The [LoRa1121F33-2G4](https://www.nicerf.com/pdf/lora1121f33-2g4-2w-high-power-lr1121-module-v1.3.pdf#page=5) and [LoRa1121F33-1G9](https://www.nicerf.com/pdf/lora1121f33-1g9-2w-high-power-lr1121-module-v1.3.pdf#page=5) have matching edge pitch and control pins. They reverse the antenna assignments on pads 9 and 10, use different underside contacts and need LR1121 firmware. All three carriers leave the two RF lands isolated. Check the module markings before connecting coax. Neither LR1121 option has been validated on Botaurus.

All models expose a 15 × 15 mm square of ground under U2. The centre is 5.92 mm towards the antenna end and 0.15 mm towards the VCC row from the module centre. The [contact overlay](tools/sma/Radio-contacts.png) shows the minimum nominal margins of 1.337 mm for the 2021, 0.07 mm for the 1121-2G4 and 0.15 mm for the 1121-1G9. Allow for dimensional tolerances and placement error, especially on the 1121 modules. Keep this square free of solder and paste. Check the module underside and actual gap before choosing an insulating thermal interface. Solder the 18 edge lands. Physical fit, cooling, RF behaviour and supply performance remain untested.

[Aligned bare-board views](tools/sma/Radio-windows.png) · [Measured copper clearances](panel/checks.md) · [Rebuild the comparisons](tools/sma/contacts.py)

### Alternative modules

No verified third-party drop-in was found. Compare pad numbering before applying power. The carrier supplies 5 V to pad 1.

| Module | Pad 1 | Pad 5 | SCK | NSS |
| --- | --- | --- | ---: | ---: |
| NiceRF LoRa2021F33-2G4 | VCC | CE | 12 | 13 |
| Seeed [Wio-LR2021](https://files.seeedstudio.com/wiki/Wio-LR2021/res/Wio-LR2021%20Module%20Datasheet.pdf#page=6) | VCC_IN | MOSI | 6 | 7 |
| Seeed [Wio-LR1121](https://files.seeedstudio.com/products/SenseCAP/Wio-LR1121/Wio-LR1121_Module_Datasheet.pdf#page=5) | GND | SCK | 5 | 4 |
| Ebyte [E80-900M2212S](https://www.ebyte.com/product/2922.html) and [E80-900M2213S](https://www.ebyte.com/product/2213.html) | GND | SCK | 5 | 6 |
| REYAX [RYLR40F](https://reyax.com/upload/products_download/download_file/RYLR40F.pdf#page=3) and [RYLR428](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8922/RYLR428.pdf#page=3) | Sub-GHz RF | VCC | 12 | 13 |

### Host interfaces

XQ and OL share a TCA9537 at 0x49 for CE and RESET. OL uses the Rev F I²C pull-ups and brings the spare ports to J4. PI uses direct GPIOs, a CAT24C32 ID EEPROM and a switched 5 V radio supply. The [PI package](PI%20-%20Raspberry%20Pi/manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip), [OL package](OL%20-%20Olimex%20ESP32-P4/manufacturing/packages/RESOWares_Botaurus_OL_0.1_SMD.zip) and [XQ package](XQ%20-%20XIAO%20and%20QT%20Py/manufacturing/packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) specify pre-tinning the 18 U2 edge pads during reflow. The radio is hand soldered afterwards. See the [XQ expander traces](XQ%20-%20XIAO%20and%20QT%20Py/docs/routing/U3.png).

See the [prototype review](panel/fabrication.md) for the HAT+ checks, sourcing and PCBWay constraints. All three package builders use the [same manufacturer part list](panel/parts.csv). Keep the panel folder alongside the board projects when rebuilding.

## Appearance

Use **Qwiic** with a capital Q and lowercase wiic on all Botaurus silkscreens, schematics and documentation. [SparkFun’s Qwiic guidelines](https://www.sparkfun.com/qwiic) permit this label on compatible boards without royalties or attribution.

## Development

All three models use 0603 (1608 metric) resistors rated at 100 mW with 1% tolerance. The 100 nF capacitors use 0805 and the 47 µF capacitors use 1210. All three carriers have a fitted 47 µF at C3 and two outlined spare positions at C1 and C2. Leave both spares empty with no stencil openings. PI also uses the same 47 µF at C6, before the switch. See the [shared parts list](panel/parts.csv).

Each model has one editable KiCad 10 project in its own `design/` folder. Keep the full repository together for the shared tools and parts list. See the [rebuild guide](tools/sma/#reproduce), [verification results](panel/checks.md) and [licence](LICENSE).

| Root command | Result |
| --- | --- |
| `make family-check` | Check all three projects, review packages and all nine bracket pairings |
| `make previews` | Rebuild the family, individual board and copper views |
| `make pcbway` | Rebuild the three single-board review packages and verify the plots |

Use v0.1 for the first run of each model. Advance the version only for a changed design going to fabrication. Development edits and identical reorders keep the current version.
