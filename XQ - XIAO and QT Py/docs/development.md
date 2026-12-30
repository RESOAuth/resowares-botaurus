# Developing Botaurus-XQ v0.1

Edit [the KiCad 10 project](../design/RESOWares-Botaurus-XQ.kicad_pro) directly. Local symbol and footprint tables use project-relative paths. The three custom STEP files illustrate the module envelopes. Install KiCad's standard 3D library for the remaining parts.

## Tools

Use KiCad 10 with `kicad-cli` on PATH, Python 3.12 or newer and GNU Make. ReportLab produces the assembly guide and overview. Run the commands from the `XQ - XIAO and QT Py/` directory.

| Command | Result |
| --- | --- |
| `make setup` | Create a local virtual environment and install drawing and geometry dependencies |
| `make open` | Open the project on macOS or Linux |
| `make check` | Perform ERC, DRC, netlist, pad, drill and assembly checks |
| `make previews` | Render both faces bare and fitted, the alternate QT Py assembly, exposed expander and an angled view |
| `make review` | Run checks and generate the plots, bare PCB ZIP, renders and guide |
| `make pcbway` | Also generate fabrication and placement drawings, BOM, SMT positions and review packages |

Use `make setup PYTHON=python3.12` to pick an interpreter. Without Make, run `python scripts/botaurus.py check` or `python scripts/botaurus.py review` from an environment with the required packages. Builds use copies in a temporary directory. Output appears under `build/` after success.

1. Update the schematic, update the PCB from it, route changes, refill zones and save. Keep both modules on F, with J1 to J4 on B. KiCad shows F by default.
2. Review [Nets.txt](../verification/Nets.txt), [parts.csv](../assembly/parts.csv), physical checks in [botaurus.py](../scripts/botaurus.py) and guide geometry in [guide.py](../scripts/guide.py) for intentional changes. The assertions target Botaurus-XQ v0.1.
3. Run `make pcbway`. The top stencil includes 18 U2 edge pads for pre-tinning and 32 apertures for the ten placements. Keep [Assembly-notes.txt](../assembly/Assembly-notes.txt) consistent with the placement list. Review the outputs and the 1:1 scale bar. Copy `build/verification/` to `verification/`, `build/assembly/` to `assembly/native/`, `build/manufacturing/` to `manufacturing/native/` and `build/packages/` to `manufacturing/packages/`. The working files in `design/` stay untouched.

To regenerate the [bare front and rear view](renders/bare-pcb.png), [rear pin map](renders/rear-map.png), comparison plate, pull-up illustrations and [power overview](../assembly/native/Power.pdf) preview, run `python scripts/figures.py` after `make review`. The script needs ReportLab and Poppler’s `pdftoppm`. Copy the PNGs from `build/previews/` to `docs/renders/`.

`make pcbway` also runs `scripts/copper.py` to compare all four Gerbers to KiCad and create the offline viewer. Then [expander.py](../scripts/expander.py) checks U3 copper, paste and mask geometry and draws [U3.svg](routing/U3.svg). To regenerate the PNG and SVG plates, install Playwright in the same environment with `python -m pip install playwright` and `python -m playwright install chromium`, then run `python scripts/maps.py`. Copy the results from `build/routing/` to `docs/routing/`. These commands read generated files and leave the design untouched.

## Clock routing

[Inspect the aligned layers](routing/Botaurus-Aligned.png) or [select a net offline](routing/Botaurus-Copper.html). SCK runs 54.548 mm on the front from U1.9 through J2.6 to U2.12. A 1.399 mm tap serves J4.7, keeping the main line over L2 ground at the header. The total SCK track length is 55.947 mm. MOSI and MISO also stay on F. NSS and IRQ cross the board on B from the left sockets, then run down the right side. BUSY runs diagonally to J4.5. J4 plated barrels return these signals to the front radio pads.

U3, C3 and R2 through R5 sit in the gap between the modules. No carrier SMD part is under U1. SDA and SCL reach J5 and U3 on F. C3 is 2.28 mm from U3.10 pad centre to pad centre. P2 and CE stay on the front. P3 and RESET each change layers once. The 1 mm rear rail between J2.1 and J3.1 now works in parallel with L3 RF_5V. Two vias at the JP1 radio pad feed that region and two beside C1 connect it to the top. J3.1 also joins all three radio supply layers. VBUS reaches JP1.1 through two vias from U1.14. Only the rear neck connects the two supplies. All four pours leave a clear corridor below the cut. The four-layer [checks](../verification/) inspect both the saved and refilled zones.

L2 gives the front SPI traces a continuous reference outside their own drill clearances. On the rear, the NSS, IRQ, BUSY, RESET and P3 tracks run above the 3V3 region of L3. The power split follows the USB edge and left header to avoid a reference change along those tracks. Forty GND vias join the outside pours to L2. Three 3V3 vias feed Qwiic, the expander and the reset pull-ups. The J2.3 to U1.12 socket connection remains direct.

## Capacitor placement and return paths

[Inspect the plotted front copper](routing/Botaurus-Layout.png). With USB at the top, the 1 mm feed from J3.1 angles right by 0.72 mm before it reaches C1. The C1 supply pad feeds the radio horizontally and C2 vertically. Three local ground vias serve the two radio capacitors. The upper C1 ground via is 1.38 mm from the pad centre. RF_5V changes layers at X 6.75, Y 31.08 and 33.70 mm from the top left. Both holes are outside the solder mask openings.

The small front ground area at C3 sits between the SDA and SCL tracks. Its only via is 1.17 mm left of the C3 ground pad. Keep this return beside the expander bypass capacitor.

## Electrical and mechanical interfaces

The two U1 female strips remain 1×7. J1 through J4 are identical 1×8 strips on B. J1.8 and J2.8 are expander ports. U3 uses the TI DGS pinout at 0x49. Check U3 pin 1 against the triangle before fitting the host. Use TCA9537DGSR. C3 and all five pull-ups use host 3.3 V. R4 holds U3 pin 6 high. Pin 7 is unused. R5 biases the radio RESET when P1 is an input. JP1 is a closed net tie on B. Pin 1 leads to U1.14 and pin 2 supplies U2.1, C1, C2, J2.1 and J3.1.

The [rear pin map](renders/rear-map.png) identifies the nearest XIAO pin and corresponding QT Py label on each side. The build checks both special markers, eight direct links, all 32 rear pad labels and 64 plotted ink-to-pad or spacer distances. The front uses [component values](../assembly/#component-markings) and labels the expander EXP. Its last two rows on the rear read EXP P0 and EXP P1. The silkscreen omits the socket outline, radio outline and rear header boxes. The build measures both pairs of module labels in the Gerber plot against the footprint centres. Their fabrication outlines remain in the footprints. The build compares both whitespace gaps around the rear inscription in the plotted legend. The logo edges facing the centre are both 8.40 mm from the board centreline. The 24 × 12 mm factory area below the connection table remains clear. The WEEE mark sits outside it on the right. The project footprint for U3 includes a filled triangle pointing to pin 1. See [fabrication notes](../manufacturing/#silkscreen-and-placement).

The [RadioLib adapter](../firmware/) redirects RESET to U3 without changing upstream driver code. The [assembly notes](../assembly/#first-firmware-checks) cover sequencing, the separate Qwiic bus on QT Py and the reason for choosing a higher pull-up resistance on NSS.

The optional QT Py render uses a model substitution on a temporary copy only. To view it interactively change the U1 STEP reference from XIAO-socketed.step to QTPy-S3-socketed.step. The reference schematic uses XIAO names for the shared socket.

## References

- [TI TCA9537 datasheet](https://www.ti.com/lit/ds/symlink/tca9537.pdf), [I²C pull-up calculation](https://www.ti.com/lit/an/slva689/slva689.pdf), [Semtech LR20xx datasheet](https://files.seeedstudio.com/products/100039980/v2/LR20xxDatasheet_V2_2.pdf).

- [QT Py ESP32-S3 pinouts](https://learn.adafruit.com/adafruit-qt-py-esp32-s3/pinouts), [board dimensions and contacts](https://github.com/adafruit/Adafruit-QT-Py-ESP32-S3-PCB), [SparkFun Qwiic](https://www.sparkfun.com/qwiic) and [I²C pull-up examples](https://learn.sparkfun.com/tutorials/qwiic-micro-oled-hookup-guide).
- [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html) and [V1.3 datasheet](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf), sections 4-9. See also the [PADS footprint archive](https://www.nicerf.com/upload/20260615/39d79385f95830a548820f001a5b7406.zip).
- [Seeed XIAO ESP32S3 pin map and power guidance](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/), [USB and module schematic](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/202003751_XIAO%20ESP32S3_v1.4_SCH_260226.pdf.pdf) sheet 4 and [XIAO library](https://files.seeedstudio.com/wiki/XIAO-KiCad-Library/New_XIAO_Series_Footprints.zip), ESP32-S3 DIP reference.
- [MB-102 breadboard](https://www.handsontec.com/dataspecs/m102-830-bread-board.pdf) contact arrangement.

## Credits

The [rear silkscreen](renders/headers.png) includes the [RESOAuth mark from Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/blob/v0.1/design/artwork/RESOAuth-White.svg). The [original SVG](../design/artwork/RESOAuth-White.svg) is included. The board uses vector outlines scaled to 7.02 mm high. Both logos face the reader with the rear visible and USB at the top. The [open source hardware gear](https://oshwa.org/resources/open-source-hardware-logo/) is by Macklin Chaffee, CC-SA. Its geometry comes from KiCad’s `Symbol:OSHW-Symbol_6.7x6mm_SilkScreen` footprint. This community mark carries no certification claim.

The crossed-out wheeled bin uses the six filled polygons in the [WEEE group on Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/blob/67a9fbc5da84527f23e68fa3c87ded501fcbc15bc9885a7fc6287b6a39c1a57c/design/RESOWares-Fulmar.kicad_pcb#L4842). The group is uniformly scaled to 6.50 mm high on the rear above the lower-right mounting hole.

Based on [RESOAuth's RESOWares Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/tree/v0.1) at commit `67a9fbc5da84527f23e68fa3c87ded501fcbc15bc9885a7fc6287b6a39c1a57c`, © 2026 RESOAuth. Botaurus adapts its project organisation, KiCad settings, drawing helpers, verification workflow and documentation for a new radio carrier. Fulmar's converter is a separate project. The carrier uses a new schematic, PCB, local libraries, guide and illustrative module models. The work is shared under [CC BY-SA 4.0](../../LICENSE). Retain attribution and describe changes when sharing adaptations.

U3, J5 and the 0603/0805/1210 parts use project copies of KiCad 10 standard footprints with simplified legends and respecified retention pad numbers. The DGS footprint adapts the outline to a 3 × 3 mm VSSOP-10 and uses the [modified TI land pattern](../manufacturing/#u3-and-black-solder-mask). Credit to the [KiCad Libraries contributors](https://www.kicad.org/libraries/license/), CC BY-SA 4.0 with the library exception. The KiCad standard 3D models are external references under the [KiCad library licence](https://www.kicad.org/libraries/license/). The vendor files are linked for dimensional and electrical reference. Product names and marks belong to their respective owners.
