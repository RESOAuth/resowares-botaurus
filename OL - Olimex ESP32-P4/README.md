# RESOWares Botaurus-OL v0.1

A four-layer breadboard carrier for the [Olimex ESP32-P4-DevKit Rev F](https://www.olimex.com/Products/IoT/ESP32-P4/ESP32-P4-DevKit/open-source-hardware) and [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html). Six direct GPIOs carry SPI, IRQ and BUSY. A TCA9537 controls CE and RESET over the shared 3.3 V Qwiic bus. GPIO17 and GPIO19 are available at the breadboard.

[KiCad 10 project](design/RESOWares-Botaurus-OL.kicad_pro) · [Board](design/RESOWares-Botaurus-OL.kicad_pcb) · [Schematic](docs/RESOWares-Botaurus-OL.svg) · [Parts](assembly/bom.csv) · [Pin map](assembly/pinout.csv) · [Firmware controls](firmware/botaurus_p4.h) · [Checks](verification/)

[![Botaurus-OL bare and fitted views](docs/SMA-Overview-preview.png)](docs/SMA-Overview.png)

[Angled assembly](docs/SMA-Assembly.png) · [Front](docs/assembly.png) · [Rear](docs/rear.png) · [Breadboard](docs/breadboard.png)

**Supplied with the [SMA breakaway](docs/SMA.md) attached.** The PCB measures 40 × 154.62 mm overall and 40 × 136.12 mm after separation and edge dressing. The bracket contacts carry ground only. Fit a coax lead for each antenna.

[Silkscreen detail](docs/silkscreen.png) · [Expander detail](docs/expander.png) · [Interactive copper](docs/routing/Copper.html) · [PCBWay review package](manufacturing/packages/RESOWares_Botaurus_OL_0.1_SMD.zip) · [Assembly notes](assembly/Assembly-notes.txt)

## Breadboard placement

[Full pinout](docs/pinout.png) · [Vector diagram](docs/pinout.svg) · [Right-exit plug clearance](docs/clearance.png)

Use a 2.54 mm board with two banks of five contacts per row, a 7.62 mm centre gap and 63 numbered rows. View the **front with Ethernet pointing towards row 1**. Put the P4 connector labelled EXT1 on the left. Both right-hand strips use column J. J4 and J1 sit one column to the left of EXT1.

| Strip | First pin | Last pin | Pitch across board |
| --- | --- | --- | --- |
| EXT1 on U1 | B24 | B5 | 25.40 mm to EXT2 |
| EXT2 on U1 | J24 | J5 | 25.40 mm to EXT1 |
| J4 expander P2, P3 | A33 | A34 | 2.54 mm, single row |
| J1 radio supply and CE | A42 | A49 | 27.94 mm to J2 |
| J2 radio signals | J42 | J49 | 27.94 mm to J1 |

All 58 tails land on separate contact groups. J4.1 is P2 and J4.2 is P3. All 40 EXT pins pass straight through the sockets. A cross on U1 in the schematic marks a pin with no trace on the carrier. It still reaches the breadboard. Some pins are already used on the DevKit. Leave USB D−, D+, USB1 N and USB1 P at J5, J6, J8 and J9 unwired. Contact strips and header tails add capacitance. Check USB enumeration with the actual breadboard. Leave GPIO23 alone because it can carry the Ethernet reference clock.

The carrier covers the middle contacts. Install thin, flat jumpers first, clear of the solder joints. Use separate socket risers if you need taller jumpers and match the seating heights of all five strips. Remove mounting hardware underneath for breadboard use. Check insertion force and support both ends when removing the board.

### Mechanical build

- Use two 1×20 **long-tail** sockets at U1. Plain short-tail sockets cannot reach the breadboard. The model uses 8.50 mm plastic above and 10.14 mm tails from the socket seating face, including 1.60 mm of PCB. Match the final tip height of the rear 1×8 strips, nominally 8.54 mm below the PCB. Select solderable breadboard-compatible posts and check your parts before trimming. Solder the sockets square with a jig. Keep the contact length clean.
- Fit two 1×20 male strips pointing down on the DevKit if absent. The Olimex board file marks these positions NA. The model assumes 2.54 mm of male plastic above the sockets for 11.04 mm nominal clearance below the DevKit. Check microSD access before final assembly.
- J1, J2 and J4 face down. Match the tails on all three strips. Place U2 with VCC at the upper left and both coax sockets facing the far end, away from the USB cable. The PCB has six 3.3 mm unplated mounting holes for M3 screws. Four follow the 23 × 65 mm DevKit pattern. The radio-end pair is 33 mm apart and 8.20 mm from the dressed edge. The strip has its own 3.3 mm M3 hole.
- The attached PCB is 154.62 mm long. The modelled Ethernet nose adds 6.92 mm. On a centred 163 mm breadboard, row 5 at the top sockets puts the Ethernet nose about 4.87 mm beyond the end. The breakaway finishes about 6.33 mm inside the opposite end. The USB face is 72.75 mm from the PCB top and the radio begins at 94.75 mm. This leaves 22.00 mm from the port face and 22.75 mm from the DevKit PCB edge. A right-exit [StarTech RUSB31CCxxMBR CN.2](https://media.startech.com/downloads/image/RUSB31CCxxMBR_Diagram.pdf) envelope extends 19.5 mm from the shoulder at maximum depth. With its shoulder at the socket face the model has 2.50 mm of clearance to the radio. The modelled plug starts 14.92 mm from the left edge. The expander and its passives sit to its left. A deeper or wider plug may interfere. Qwiic exits left beside the DevKit I²C pins. Verify the actual cable, standoffs and pigtails.

### Radio header order

Count from the USB gap towards the antenna end. Both eight-pin strips use the XQ pin order. U2 pads 9 and 10 are isolated solder lands. Use the two coax sockets on the module and confirm they are selected for the fitted variant.

| Position | J1 left | Radio pad | J2 right | Radio pad |
| --- | --- | --- | --- | --- |
| 1 | RF 5V | 1 | IRQ | 18 |
| 2 | GND | 2 | RESET | 17 |
| 3 | GND | 3 | MISO | 16 |
| 4 | GND | 4 | MOSI | 15 |
| 5 | CE | 5 | BUSY | 14 |
| 6 | GND | 6 | NSS | 13 |
| 7 | GND | 7 | SCK | 12 |
| 8 | GND | 8 | GND | 11 |

## GPIO map

[Front logos and rear pin table](docs/legends.png)

Read the **MCU** column as ESP32-P4 GPIO numbers or TCA9537 ports marked EXP. The number at each header pad identifies that pad separately. The table follows XQ’s order. `-/-` marks the normally closed JP1 link. JP2 provides the optional host 3.3 V feed to the same radio rail. `-R-` identifies the NSS pull-up R1 to 3.3 V. The rear silkscreen marks SDA beside GPIO7 and SCL beside GPIO8 on the outside of the EXT1 header.

| Signal | Controller pin | EXT1 | Destination |
| --- | --- | --- | --- |
| SCK | GPIO9 | 10 | U2.12 |
| MOSI | GPIO14 | 15 | U2.15 |
| MISO | GPIO15 | 16 | U2.16 |
| NSS | GPIO11 | 12 | U2.13 |
| BUSY | GPIO12 | 13 | U2.14 |
| IRQ | GPIO18 | 19 | U2.18 |
| RESET | U3 P1 | — | U2.17 |
| CE | U3 P0 | — | U2.5 |
| P2 | U3 P2 | — | J4.1 |
| P3 | U3 P3 | — | J4.2 |
| SDA | GPIO7 | 8 | J3.3 and U3.9 |
| SCL | GPIO8 | 9 | J3.4 and U3.8 |

Configure the SPI bus explicitly through the GPIO matrix. Start at 1 MHz and check the edges at the module before increasing speed. Use software-controlled NSS. Do not attach competing drivers to any shared net. Reserve the six radio GPIOs and share GPIO7/8 only with other I²C devices. The [ESP32-P4 pin table](https://documentation.espressif.com/esp32-p4_datasheet_en.pdf) and Rev F PCB show the corresponding I/O supplies at 3.3 V. The carrier does not route any Ethernet or USB data pairs to peripherals.

### Expander control

The [TI TCA9537DGSR](https://www.ti.com/lit/ds/symlink/tca9537.pdf) at **0x49** uses the same port mapping as Botaurus-XQ. P0 and P1 power up as inputs. The [NiceRF module](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=6) pulls CE high internally, so the radio is enabled by default. R3 pulls radio RESET to 3.3 V. Keep the P0/P1 output latch bits low. Change direction to select output low or input to release the pin. The P ports accept up to 5.5 V as inputs. Never drive CE high from U3. U3 pin 7 (INT) is unused. R2 holds U3’s own reset input high. R1 holds NSS high at boot.

Use the [portable C/C++ header](firmware/botaurus_p4.h) with two I²C register callbacks. The address is seven-bit. Start at 100 kHz and reserve 0x49. Keep one owner for all register changes. Leave P2/P3 as inputs for external drivers. Bias unused inputs or configure them as outputs after checking the breadboard. A host reset alone may leave U3 powered in its previous state.

1. With both supplies present, set NSS high. Call `botaurus_enable(bus)` to assert RESET and release CE. Allow for the module’s regulator start-up and reset pulse.
2. Call `botaurus_reset(bus, false)` to release RESET. Wait for BUSY to fall with a timeout. Check the timing at J2.2 before starting SPI. For RadioLib, use a HAL reset callback as in the XQ example. A port mask is not a native GPIO number.
3. Stop SPI and hold NSS, MOSI and SCK low before `botaurus_disable(bus)`. Keep radio-driven inputs high impedance with internal pulls off. The helper asserts RESET before pulling CE low. U3 needs 3.3 V to keep CE low. Check leakage before relying on sleep current.
4. Stop on an I²C error and reinitialise after recovery. The [host test](verification/control_test.c) covers the control sequence, preservation of P2/P3 and bus failures during enable. It simulates registers only.

Ground stitching beside the J3 anchors and the two outer U2 ground lands keeps the via bores clear of the solder pads. The closest bore to any front SMD land is 0.33 mm away. See the [family fabrication review](../panel/fabrication.md).

J3 pins 1–4 are GND, 3V3, SDA and SCL. Rev F R22 and R23 are 2.2 kΩ pull-ups shared with pUEXT and the display/camera interfaces. Check any sensor pull-ups in parallel. Do not drive 5 V onto Qwiic.

[![Four aligned layers](docs/routing/Copper-preview.png)](docs/routing/Copper.png)

[Offline layer viewer](docs/routing/Copper.html) · [Inverted copper](docs/routing/Copper-Inverted.png) · [4 × 4 grid](docs/routing/4x4.png) · [Inverted grid](docs/routing/4x4-Inverted.png)

SCK stays on the front over L2 ground and measures 100.90 mm including the J2 tap. SCK runs beside the 15 × 15 mm ground opening. NSS changes to L4 for 23.38 mm to clear the radio contacts, returning to L1 at J2.6. RESET changes to L4 for 36.39 mm to J2.2. Each uses one signal via and follows the L3 radio supply on the rear. CE, SDA and SCL stay on L1 over L2 ground. Including the Qwiic branches, SDA and SCL measure 45.37 mm and 44.54 mm. Use short jumpers and check ringing at U2 before increasing clock speed.

The L3 radio supply runs from the radio side of JP1 to the U2 bypass capacitors through four shared vias beside JP1 and JP2 and four by the capacitor bank. On L1 the [1.15 mm trace](../tools/sma/Radio-supply.png) runs straight through the supply pads of C1 to C3. It branches at the vertical C4, passing left of the ground pad to reach J1.1. C4 has a ground via immediately to its right. The four vias form a 0.90 mm square above U2 pin 1. The top copper approaches the pad at 45°. J1.1 also meets this plane. L3 carries 3.3 V on the MCU side. Both internal planes have keepouts beneath the Ethernet area and JP1 cut path.

## Parts selection

The eight fitted surface-mount parts use **six distinct parts**, all shared with XQ. C4 and C5 are 100 nF. C3 is 47 µF. Leave the outlined C1 and C2 positions empty for optional hand soldering. Both connect in parallel with C3 and have no stencil openings. R1 and R3 are 100 kΩ. R2 is 4.7 kΩ. U3 is TI TCA9537DGSR in VSSOP-10. J3 is the side-entry JST connector. Rev F already has the I²C pull-ups. Cut J1, J2 and J4 from the same strip stock.

### Prototype assembly

The [review package](manufacturing/packages/RESOWares_Botaurus_OL_0.1_SMD.zip) includes the four copper layers, mask, silk, profile, drill files, schematic, paste, BOM and placement data. Run `python3 manufacturing/build.py` with KiCad 10 after the geometry checks. The package places eight parts on top. U3 pin 1 faces the triangle at the lower left, with Ethernet at the top. The 0.50 mm pitch leaves a 0.23 mm copper gap and a nominal 0.128 mm mask web. Ask CAM to preserve separate openings for black mask per [PCBWay guidance](https://www.pcbway.com/helpcenter/soldermask_issues/Soldermask_bridge.html).

Confirm [pre-tinning](assembly/Assembly-notes.txt) with the assembler. The stencil prints 28 apertures for the eight placements and 18 on U2 for subsequent hand soldering. U2 is absent from the SMT placement list. The ground square and both empty RF links have no stencil openings.

## Power and first tests

[Jumper copper](docs/routing/JP1-JP2.png) · [Rear markings](docs/routing/JP1-JP2-rear.png)

| Radio VCC | JP1 | JP2 |
| --- | --- | --- |
| Host 5 V, factory default | Intact | Open |
| Separate regulated supply at J1.1, ground at J1.2 | Cut | Open |
| Host 3.3 V, subject to available current and radio requirements | Cut | Bridged |

**Never close both links.** Disconnect all power, cut JP1 and check isolation with a meter before applying a separate supply or bridging JP2. Leave the radio VCC header undriven whenever either link is closed. Remove any JP2 solder and check the gap before restoring JP1. Grounds stay common. The expander and Qwiic always use host 3.3 V.

1. With power off, check orientation, insulation, shorts and both jumpers. **Use one source with JP1 closed.** The link connects the DevKit system supply on EXT2.1 to J1.1 and U2 VCC. Do not drive J1.1 while the DevKit supplies that rail.
2. For independent radio power, leave JP2 open, disconnect all power, cut the exposed JP1 neck on the rear, then check for isolation on the bare carrier. Ground stays common. Apply regulated 5 V directly to J1.1 and ground to J1.2 using a short connection rated for the load. Size the supply for transmit peaks with margin. NiceRF lists up to about 1.2 A in some modes. Keep high TX current out of solderless contacts. Confirm rail voltage at U2 under load. The 47 µF capacitor cannot supply a full transmission. JP1 provides no reverse-current or inrush protection.
3. Follow [Olimex's POEv3 warning](https://github.com/OLIMEX/ESP32-P4-DevKit/blob/main/DOCUMENTS/ESP32-P4-DevKit-user-manual.pdf). Never connect computer USB simultaneously with non-isolated POEv3 power. Cutting JP1 does not isolate the DevKit.
4. Use a current-limited supply for bring-up. Verify the 5 V and 3.3 V rails, idle CE, NSS, RESET and BUSY before SPI. Test receive mode first. Fit the correct antennas or adequately rated 50 Ω loads before any TX. Verify coax selection and underside cooling with NiceRF for the exact module. A 15 × 15 mm mask opening exposes GND beneath the two nominal underside regions. Verify the actual module underside and fit, then solder the 18 edge lands. Keep the square free of paste and solder.

## Verification and sources

Prototype only. [ERC](verification/erc.rpt), [refilled DRC](verification/drc.rpt), [saved-board DRC and schematic parity](verification/saved.rpt) and [geometry checks](verification/geometry.txt) cover the CAD data. The PCB is four layers, 1.60 mm nominal FR4, 1 oz copper on all four layers (35 µm nominal), 0.20 mm minimum design clearance and trace rule, with 0.30 mm drills on 0.65 mm vias. Project and custom libraries are local. Install the standard KiCad 10 3D models to see the ordinary parts. STEP models are illustrative envelopes. Physical fit, USB enumeration, signal integrity, RF performance and thermal behaviour remain untested.

Compare against the [Olimex DevKit Rev F hardware files](https://github.com/OLIMEX/ESP32-P4-DevKit/tree/faba2310b5d2b9627992398f36c2fa7e0fa3f50d/HARDWARE/ESP32-P4-DevKit-Rev.F). Run `python3 verification/verify_p4.py design/*.kicad_pcb /path/to/ESP32-P4-DevKit_Rev_F.kicad_pcb` with sexpdata and Shapely installed. The script regenerates the pinout CSV. KiCad 10 commands are in [verify.sh](verification/verify.sh).

Adapted from [RESOWares Botaurus v0.1](https://github.com/RESOAuth/resowares-botaurus/tree/v0.1) and [Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/tree/v0.1), © 2026 RESOAuth. Changes include DevKit sockets, a TCA9537 control circuit, routing, board outline, legends and project documentation. [CC BY-SA 4.0](LICENSE). The RESOAuth mark and crossed bin derive from Fulmar. The [open hardware gear](https://oshwa.org/resources/open-source-hardware-logo/) is by Macklin Chaffee. No certification is implied. Standard parts and their adaptations credit the [KiCad library contributors](https://www.kicad.org/libraries/license/) under CC BY-SA 4.0 with the library exception. Names and marks belong to their owners.

Run `make previews` from the repository root for the board views. The [breadboard and plug models](docs/fit/) illustrate fit. Run `python3 verification/draw_pinout.py .` from this project with PyMuPDF to regenerate the diagram from the checked CSV.

Run `python3 docs/fit/overview.py` with Pillow to assemble the three views and crop the two legends.
