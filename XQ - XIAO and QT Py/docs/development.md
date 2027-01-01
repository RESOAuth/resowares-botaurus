# Developing Botaurus-XQ v0.1

Edit [the KiCad 10 project](../design/RESOWares-Botaurus-XQ.kicad_pro) directly. Local symbol and footprint tables use project-relative paths. The three custom STEP files illustrate the module envelopes. Install KiCad's standard 3D library for the remaining parts.

## Tools

Use KiCad 10, Python 3.12 and GNU Make. Set `KICAD10_3DMODEL_DIR` to the KiCad STEP library. From the repository root follow the [shared build guide](../../tools/sma/#reproduce). The XQ project uses the complete 40 × 88.50 mm attached outline as the plot datum.

- Run `make check` here for the local schematic, layout, header, silkscreen and JP1 checks.
- Run `make pcbway` here to regenerate the native fabrication, assembly and review files.
- Run `make previews` at the repository root for the KiCad gallery and aligned copper plots.

Check [Nets.txt](../verification/Nets.txt), the [full parts list](../assembly/parts.csv) and the [shared SMT list](../../panel/parts.csv) when editing the circuit. The [geometry checks](../scripts/botaurus.py) use the saved project and a temporary refilled copy.

## Clock routing

[Inspect the aligned layers](routing/Copper.png) or [inspect a layer offline](routing/Copper.html). SCK runs 43.979 mm on L4 from U1.9 through J2.6 to J4.7. The plated hole at J4.7 connects to the final 6.625 mm on L1 to U2.12. The local L1 ground zone beside U2.13 leaves a 0.234 mm connected strip between NSS and SCK. The clock has no branch or dedicated via. MOSI, MISO and IRQ stay on L1. NSS runs on L4 between U1.2 and J4.6. BUSY runs diagonally to J4.5. The plated holes at J4.5 and J4.6 bring BUSY and NSS to the front radio pads.

U3, C5 and R2 through R5 sit in the gap between the modules. No carrier SMD part is under U1. SDA and SCL reach J5 and U3 on F. C5 is 2.28 mm from U3.10 pad centre to pad centre. P2 and CE stay on the front. P3 and RESET each change layers once. L3 carries RF_VCC from the common side of JP1 and JP2 to J3.1 and the radio. Matching VBUS pours on L3 and L4 connect U1.14, J2.1 and JP1.1. Each side of JP1 has four tented vias on a 0.90 mm square grid. Only the rear neck connects the two supplies. The pours on all four layers leave a clear corridor below the cut. The four-layer [checks](../verification/) inspect both the saved and refilled zones.

L2 gives the front SPI traces a continuous reference outside their own drill clearances. On the rear, SCK, RESET and P3 run above the 3V3 region of L3. NSS and BUSY each cross the L3 split once near U1. NSS runs between BUSY and RESET, then around J4.5 to J4.6. L1 has continuous ground opposite the straight 29.43 mm section of SCK. A ground via connects the 0.81 mm strip of L4 ground between SCK and NSS beside J4.5 to L2. Forty GND vias join the outside pours to L2. Three 3V3 vias feed Qwiic, the expander and the reset pull-ups. The Qwiic 3V3 feed is 0.44 mm wide from J5.2 to its via, leaving 0.20 mm clearance on each side between the header pads. The J2.3 to U1.12 socket connection remains direct.

## Capacitor placement and return paths

[5 V detail](../../tools/sma/Radio-supply.png) · [All copper layers](routing/Copper.png)

With USB at the top, C1, C2 and C3 have their centres at X 4.555 mm. Their 5 V pads align with J3 pin 1 at X 6.03 mm. Fit C3 and leave the two outlined positions for optional hand soldering. The front 5 V fill has a straight left edge from C1 to J3 and a 45° chamfer at the radio VCC land. C4 sits vertically to the right of C2. Its 5 V pad is 2.92 mm from U2 pin 1, centre to centre. The ground via sits 1.80 mm to the right of the ground pad centre, in line with the rightmost 5 V via. The rear ground fill now extends to this return. Check the voltage at U2 pin 1 during transmit transitions.

Four 0.30 mm 5 V vias connect the front pour to L3. They lie at X 7.10, 8.00, 8.90 and 9.80 mm, all at Y 31.0144 mm from the upper left. The via drills clear C3 by at least 0.345 mm and U2 pin 1 by 0.45 mm. The stepped U2 courtyard follows the 21 × 39 mm body at both ends, with at least 0.25 mm around the body and all 18 rounded lands. The nominal gap from the C4 body to the radio is 0.875 mm.

The small front ground area at C5 sits between the SDA and SCL tracks. Its only via is 1.17 mm left of the C5 ground pad. Keep this return beside the expander bypass capacitor.

## Electrical and mechanical interfaces

The two U1 female strips remain 1×7. J1 through J4 are identical 1×8 strips on B. J1.8 and J2.8 are expander ports. U3 uses the TI DGS pinout at 0x49. Check U3 pin 1 against the triangle before fitting the host. Use TCA9537DGSR. C5 and all five pull-ups use host 3.3 V. R4 holds U3 pin 6 high. Pin 7 is unused. R5 biases the radio RESET when P1 is an input. JP1 is a closed net tie on B. Pin 1 leads to U1.14 and J2.1. Pin 2 supplies U2.1, C1 to C4 and J3.1. JP2 is normally open. Closing both links would short the rails.

The [rear pin map](renders/rear-map.png) identifies the nearest XIAO pin and corresponding QT Py label on each side. The build checks both special markers, eight direct links, all 32 rear pad labels and 64 plotted ink-to-pad or spacer distances. The front uses [component values](../assembly/#component-markings) and labels the expander EXP. The last two rows read EXP P0 and EXP P1. The footer reads `EXP TCA9537 0x49`. The silkscreen omits the socket outline, radio outline and rear header boxes. The build measures both pairs of module labels in the Gerber plot against the footprint centres. Their fabrication outlines remain in the footprints. The build compares both whitespace gaps around the rear inscription in the plotted legend. The logo edges facing the centre are both 8.40 mm from the board centreline. The rear has a 22 × 4 mm clear legend area between the table and the centred WEEE mark. The project footprint for U3 includes a filled triangle pointing to pin 1. See [fabrication notes](../manufacturing/#silkscreen-and-placement).

The [RadioLib adapter](../firmware/) redirects RESET to U3 without changing upstream driver code. The [assembly notes](../assembly/#first-firmware-checks) cover sequencing, the separate Qwiic bus on QT Py and the reason for choosing a higher pull-up resistance on NSS.

The optional QT Py render uses a model substitution on a temporary copy only. To view it interactively change the U1 STEP reference from XIAO-socketed.step to QTPy-S3-socketed.step. The reference schematic uses XIAO names for the shared socket.

## References

- [TI TCA9537 datasheet](https://www.ti.com/lit/ds/symlink/tca9537.pdf), [I²C pull-up calculation](https://www.ti.com/lit/an/slva689/slva689.pdf), [Semtech LR20xx datasheet](https://files.seeedstudio.com/products/100039980/v2/LR20xxDatasheet_V2_2.pdf).

- [QT Py ESP32-S3 pinouts](https://learn.adafruit.com/adafruit-qt-py-esp32-s3/pinouts), [board dimensions and contacts](https://github.com/adafruit/Adafruit-QT-Py-ESP32-S3-PCB), [SparkFun Qwiic](https://www.sparkfun.com/qwiic) and [I²C pull-up examples](https://learn.sparkfun.com/tutorials/qwiic-micro-oled-hookup-guide).
- [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html) and [V1.3 datasheet](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf), sections 4-9. See also the [PADS footprint archive](https://www.nicerf.com/upload/20260615/39d79385f95830a548820f001a5b7406.zip).
- [Seeed XIAO ESP32S3 pin map and power guidance](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/), [USB and module schematic](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/202003751_XIAO%20ESP32S3_v1.4_SCH_260226.pdf.pdf) sheet 4 and [XIAO library](https://files.seeedstudio.com/wiki/XIAO-KiCad-Library/New_XIAO_Series_Footprints.zip), ESP32-S3 DIP reference.
- [MB-102 breadboard](https://www.handsontec.com/dataspecs/m102-830-bread-board.pdf) contact arrangement.

## Credits

The [front silkscreen](renders/bare-modules.png) includes the [RESOAuth mark from Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/blob/v0.1/design/artwork/RESOAuth-White.svg). The [original SVG](../design/artwork/RESOAuth-White.svg) is included. The board uses vector outlines scaled to 7.02 mm high. With USB at the top, the lion sits above RESOWares, centred between the right header body and the edge. The [open source hardware gear](https://oshwa.org/resources/open-source-hardware-logo/) is by Macklin Chaffee, CC-SA. Its geometry comes from KiCad’s `Symbol:OSHW-Symbol_6.7x6mm_SilkScreen` footprint. This community mark carries no certification claim.

The crossed-out wheeled bin uses the six filled polygons in the [WEEE group on Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/blob/67a9fbc5da84527f23e68fa3c87ded501fcbc15bc9885a7fc6287b6a39c1a57c/design/RESOWares-Fulmar.kicad_pcb#L4842). The bin and gear flank the rear title. Both stand 7.02 mm high. The 24 × 10 mm area below the table is free of silkscreen for factory markings.

Based on [RESOAuth's RESOWares Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/tree/v0.1) at commit `67a9fbc5da84527f23e68fa3c87ded501fcbc15bc9885a7fc6287b6a39c1a57c`, © 2026 RESOAuth. Botaurus adapts its project organisation, KiCad settings, drawing helpers, verification workflow and documentation for a new radio carrier. Fulmar's converter is a separate project. The carrier uses a new schematic, PCB, local libraries, guide and illustrative module models. The work is shared under [CC BY-SA 4.0](../../LICENSE). Retain attribution and describe changes when sharing adaptations.

U3, J5 and the 0603/0805/1210 parts use project copies of KiCad 10 standard footprints with simplified legends and respecified retention pad numbers. The DGS footprint adapts the outline to a 3 × 3 mm VSSOP-10 and uses the [modified TI land pattern](../manufacturing/#u3-and-black-solder-mask). Credit to the [KiCad Libraries contributors](https://www.kicad.org/libraries/license/), CC BY-SA 4.0 with the library exception. The KiCad standard 3D models are external references under the [KiCad library licence](https://www.kicad.org/libraries/license/). The vendor files are linked for dimensional and electrical reference. Product names and marks belong to their respective owners.
