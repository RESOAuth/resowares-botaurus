# Assembly and first power

[Assembly guide with full-size template](native/Assembly.pdf) · [Circuit](native/Schematic.pdf) · [All parts](parts.csv) · [SMT BOM](native/BOM.csv) · [SMT placements](native/Placement.csv) · [Top drawing](native/Top.pdf)

[Read the rear pin map](../docs/renders/rear-map.png) with USB at the top. Use the XIAO name closest to each socket pad in the MCU column. The EXP P0 and EXP P1 rows show the expander ports. The `-/-` symbol marks the normally closed 5 V link. The `-R-` symbol marks the NSS pull-up. R1 connects NSS to 3.3 V and the signal goes straight to D1/A1. Long dashes mark the other direct connections.

## Assembly files

The [SMT review ZIP](native/RESOWares_Botaurus_XQ_0.1_PCBWay_SMD_REVIEW.zip) includes the ten front placements, their specifications, top paste and assembly drawings. Order U3 as TI TCA9537DGSR. U2 is excluded from the SMT BOM and placement CSV. Keep all 18 U2 edge openings in the top stencil. Follow the [assembly notes](Assembly-notes.txt) to pre-tin those pads during reflow for later hand soldering. The [full KiCad positions](native/Footprints.csv) include the radio, sockets and headers for reference. Use the [complete package](../manufacturing/packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) for both PCB and assembly review.

## MCU and outer headers

The first seven holes on each of J1 and J2 share exposed front copper with the corresponding U1 holes. Fit the intended pins and sockets before soldering either row so solder cannot block an empty hole. For a flush XIAO build, omit the U1 sockets and dry-fit the module with any outer headers in place. Keep solder clear of adjacent rows and the separate P2 and P3 pads.

## Radio mounting

Dry-fit U2 with VCC at the top left. If the pre-tinned pads make the module rock or lift, level excess solder with flux and wick before tacking it. Check the underside against the exposed ground square. Solder the 18 edge lands, leaving the 15 × 15 mm square free of solder and paste. If using an electrically insulating thermal interface, measure the assembled gap first. Verify that all edge lands sit flat. No interface material is specified in the BOM.

## Parts for one carrier

| Fit | Quantity | Notes |
| --- | ---: | --- |
| U1 | 1 | Seeed XIAO ESP32S3 or Adafruit QT Py ESP32-S3 with two 1×7 male strips, USB pointing out |
| U1 sockets | 2 | 1×7, 2.54 mm female, nominal 8.5 mm body, accepts 0.64 mm square posts |
| U2 | 1 | NiceRF LoRa2021F33-2G4, appropriate sub-GHz band, both onboard coax ports active |
| U3 | 1 | [TI TCA9537DGSR](https://www.ti.com/product/TCA9537), DGS VSSOP-10, 0.50 mm pitch, address 0x49 |
| J1 to J4 | 4 | Identical 1×8 male, 2.54 mm pitch, 0.64 mm square, long pins towards breadboard |
| J5 | 1 | JST SM04B-SRSS-TB, horizontal 4-pin JST-SH, 1 mm pitch |
| C4, C5 | 2 | 100 nF 0805 X7R ceramic rated for at least 16 V |
| C3 | 1 | 47 µF 1210 16 V X5R MLCC, Samsung CL32A476KOJNNNE |
| R1, R5 | 2 | 100 kΩ, 0603, 1%, NSS and radio RESET pull-ups |
| R2, R3, R4 | 3 | 4.7 kΩ, 0603, 1%, SDA, SCL and expander reset pull-ups to 3V3 |

C1 and C2 are outlined spare 1210 positions in parallel with C3. Leave them empty. They have no stencil openings. All capacitors are non-polar. Check C3's effective capacitance at 5 V and measure supply droop under transmit load. Fit the two U1 socket strips by hand after reflow. JP1 is etched rear copper and takes no purchased part. J3.1 carries 5 V between layers even if the outer pins are omitted.

## Component markings

The front legend uses compact value markings. Keep the schematic references when ordering or placing parts.

| Part | Function and location | Value | Front legend | Three-digit code |
| --- | --- | --- | --- | --- |
| R1 | NSS pull-up above Qwiic | 100 kΩ | `100K` | 104 |
| R2, R3 | SDA and SCL pull-ups between the modules | 4.7 kΩ each | `4K7` below each resistor | 472 |
| R4 | Expander reset pull-up, upper right of EXP | 4.7 kΩ | 4K7 | 472 |
| R5 | Radio RESET pull-up, lower right of EXP | 100 kΩ | 100K | 104 |
| C4 | Radio supply bypass to the right of C2, above the four vias | 100 nF | `0.1uF` | 104 |
| C5 | Expander bypass beside EXP | 100 nF | `0.1uF` | 104 |
| C3 | Fitted bulk capacitor nearest J3 | 47 µF | `C3` | 476 |

The [IEC 60062 marking standard](https://webstore.iec.ch/en/publication/65655) covers letter and numeric codes. In a three-digit code the first two digits give the significant figures and the last digit gives the power of ten. The base units are ohms for resistors and picofarads for capacitors. R1, R5 and the two bypass capacitors have the code 104. Use the locations above to distinguish them. Physical parts may carry other markings or none at all.

## Fitted SMD parts

[![R1, TCA9537 and the two spare GPIO pins](../docs/renders/pullups.png)](native/Assembly.pdf#page=3)

Looking at the front with USB up, R1 sits vertically between the upper left mounting hole and Qwiic. In the gap between the MCU and radio, the components from left to right are R2, R3, C5, U3 and a column with R4 above R5. The upper resistor reads 4K7, the lower one 100K. C4 and C5 both use a 100 nF 0805 marked on the board as 0.1uF. The vertical labels sit above C4 and beside C5. [See the close-up](../docs/renders/components.png). EXP identifies U3. **U3 pin 1 is the lower left lead indicated by the [white triangle](../docs/renders/detail.png).** Fit the 10-pin DGS part. See the [trace and mask detail](../docs/routing/U3.png). The passives and U3 remain accessible with either MCU plugged in.

## SMA mounting

Keep the breakaway attached for flat use. Choose suitable SMA bulkheads and route the two coax leads directly to U2. The strip has ground contacts only. For separation and upright mounting follow the [breakaway guide](../docs/SMA.md).

## Mounting hardware

Use H1 to H4 for M3 fasteners. The holes are unplated, 3.3 mm in diameter and on 33 × 58.30 mm centres. The lower pair sits 8.20 mm from the dressed radio edge. The fifth M3 hole is at the centre of the SMA strip. The corner radius is 3.5 mm. For an enclosure, choose standoffs that clear all leads and downward-facing pins, with screw heads and support faces no larger than 6 mm. Keep the antenna leads clear of the screws. The holes do not provide a chassis ground.

For a breadboard, leave the mounting hardware out. The board covers both banks of terminal holes. Prewire jumpers before insertion, or use stacking headers for access. Check for clearance at the power rails.

## Header identification

With USB at the top and the components facing you, J1 is the upper left strip and J2 is the upper right. J3 is the lower left strip and J4 is the lower right. Use the printed pin names to align the strips. The rear view reverses left and right.

## Assembly order

1. Compare the radio to the [footprint notes](../manufacturing/#radio-footprint) and print the [fit template](native/Assembly.pdf) at actual size. Check USB access, the three header spans and RF port locations.
2. Print all 50 top openings. Fit U3, C3–C5, R1–R5 and J5 on F. Leave U2 empty during reflow. J5 opens to the left. Verify J5 pin 1 to GND and pin 2 to U1.12.
3. On the **radio side (F)** with the USB end up, U2 pin 1 sits at the upper left. Check VCC against the rear pin map and the square J3 pin 1 pad. Align both castellated edges and the coax connectors at the bottom. Tack diagonally opposite corners. Inspect all 18 joints after soldering. Check CE continuity to J3 pin 5. Keep isolated antenna lands 9 and 10 separate from ground.
4. Use the unpowered MCU as an alignment jig for the two inner sockets. Remove U1 before finishing. Tack J1 to J4 on B with the long ends down. Check the [fit diagram](native/Assembly.pdf) before completing the joints. Trim other leads to clear the breadboard.
5. With U1 removed and power disconnected, check J1.1 to U1.1, J2.1 to U1.14, J3.1 to U2.1 and continuity between all grounds. Intact JP1 links J2.1 and J3.1. Check JP2 is open and neither supply is shorted to ground.
6. Choose a power configuration below. Before connecting power fit U1, secure suitable antennas or loads, and support the board. Start with transmit disabled. Measure U2 VCC under load.

## Power choices

**Shared supply, JP1 closed, XIAO.** The XIAO 5 V pin is USB VBUS. USB feeds both modules directly. Use a source and cable suitable for the combined load. The [700 mA rating](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/#power-pins) applies to 3V3. Confirm 5 V performance separately. Leave J2.1 and J3.1 undriven while USB is connected. There is no onboard reverse-current protection. If feeding the entire board from a header instead, unplug USB and provide the series diode Seeed specifies in the external positive lead, cathode towards the board.

**QT Py ESP32-S3.** The onboard USB diode has a [recommended load of about 500 mA and a 1 A peak limit](https://learn.adafruit.com/adafruit-qt-py-esp32-s3/pinouts). This includes MCU and accessory demand. Use separate regulated power for the radio for full-power transmission. Leave the QT Py protection diode intact. Only cut the carrier JP1.

**Separate supplies, both links open.** Disconnect all sources and remove U1. Cut the 1.10 mm wide copper neck of JP1 on the rear. Clear debris. J2.1 must remain connected to U1.14, J3.1 to U2.1. Verify there is no continuity from J3.1 to either J2.1 or J2.3. Leave JP2 open.

Power the host normally. Feed only J3.1 with the independent radio supply, using J3.2 as return. Keep transmit current out of breadboard contacts. Power both modules before driving signals. Control signals and pull-ups remain connected.

**Host 3.3 V.** After checking isolation, with all power removed and no independent supply, solder across JP2. Verify J3.1 connects to J2.3 and remains isolated from J2.1. Check the combined current budget under transmit load. Never close both links. Remove the JP2 bridge and verify isolation before restoring JP1.

**Battery operation.** [Seeed confirms](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/#battery-usage) that the XIAO supplies no 5 V from its battery pads alone. Use a suitable USB power bank with the XIAO and JP1 closed to power both modules from one battery source.

## First firmware checks

1. With power off, verify J1.8 to U3.3, J2.8 to U3.4, CE to U3.1 and RESET to U3.2. Check for bridges between adjacent 0.50 mm pitch leads. Use the [pin map](../README.md#pinout) for your specific host.
2. Set IRQ and BUSY as inputs. Keep NSS high on D1/A1 during startup. Probe it at J4.6 or U2.13 during a cold start and MCU-only reset. The [Semtech LR20xx digital specification](https://files.seeedstudio.com/products/100039980/v2/LR20xxDatasheet_V2_2.pdf#page=71) gives a high threshold of 0.7 times the chip supply. At 3.3 V a 100 kΩ pull-up has about 9.9 µA of total sinking leakage budget at that threshold. Verify adequate margin on the actual module and host. Reduce R1 if required and remeasure shutdown current.
3. Initialise the main Wire bus at 100 kHz. Check for an ACK at 7-bit address 0x49 with accessories removed. Recheck after adding accessories and verify rise times. The QT Py’s built-in STEMMA QT port is a separate bus.
4. Treat CE and RESET as **drive-low or release** controls. Use masked read-modify-write operations on U3. Preload bits 0 and 1 of output register `0x01` to zero. Then use direction register `0x03` as below. Preserve the other bits every time. U3 pin 6 has a dedicated 4.7 kΩ pull-up (R4). Pin 7 is unused. Check that R5 raises U2.17 to 3.3 V when P1 releases it. Measure the reset rise time and wait for BUSY to clear. [TI register map](https://www.ti.com/lit/ds/symlink/tca9537.pdf#page=20)
5. To start from shutdown, release P0 with P1 still low, let the internal regulator settle and drive NSS high. Maintain RESET low for at least 100 µs after the supply stabilises. Release P1 and wait for boot calibration and BUSY low with a timeout. [Semtech reset procedure, section 4.2](https://files.seeedstudio.com/products/100039980/v2/LR20xxDatasheet_V2_2.pdf#page=75)
6. Bind the driver reset operation to P1. Do not use D0 as a reset output. Begin at a low SPI clock such as 1 MHz. Verify a status read, BUSY and IRQ before enabling TX. Use the module-specific TCXO and RF front-end settings.

| U3 direction bits 1,0 | P1 / RESET | P0 / CE | Use |
| --- | --- | --- | --- |
| `11` | Released | Released | Normal operation and power-on default |
| `01` | Low | Released | Radio held in reset |
| `00` | Low | Low | Radio regulator off |

**Shutdown.** Stop SPI and RF activity. Assert RESET, set host-driven radio signals including NSS, MOSI and SCK low, then pull CE low. Keep RESET and the host outputs low through sleep. Disable MCU pull-ups on MISO, IRQ and BUSY and avoid driving against radio outputs. Verify the states on the unpowered module and during MCU sleep transitions. The expander needs a live 3.3 V rail to hold CE down. If U3 resets, the ports return to inputs and CE can rise. See [NiceRF’s CE guidance on page 6](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=6).

Measure **both supply currents** on the prototype. R1 and R5 together draw about 66 µA at 3.3 V with NSS and RESET low. Verify module leakage, CE bias, any enabled pull-ups and host standby demand separately. Do not drive a disconnected supply through the signal lines.

For the first RF test use a correctly rated load or antenna on the active port. Start with short, low-power bursts, observe U2 VCC and check module heating. Avoid continuous maximum-power transmission. Confirm band and transmit settings for the installation before any over-the-air operation.
