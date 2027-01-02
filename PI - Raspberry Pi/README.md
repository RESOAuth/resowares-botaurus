# RESOWares Botaurus-PI v0.1

Botaurus-PI is a four-layer Raspberry Pi 4 Model B and Pi 5 add-on prototype. The [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html) faces the microSD end. Both antenna cables leave away from Ethernet and USB. The Pi provides 5 V, SPI0 and control GPIOs. J2 sits on the right edge below the ID EEPROM, with the cable exiting towards the USB and Ethernet end. Qwiic carries 3.3 V and I²C1.

[![Botaurus-PI bare and fitted views](docs/SMA-Overview-preview.png)](docs/SMA-Overview.png)

[KiCad project](design/RESOWares-Botaurus-PI.kicad_pro) · [PCB](design/RESOWares-Botaurus-PI.kicad_pcb) · [Schematic](docs/RESOWares-Botaurus-PI.svg) · [BOM](assembly/bom.csv) · [Placements](assembly/front-pos.csv)

[Front](docs/front.png) · [Rear](docs/rear.png) · [Bare board](docs/bare.png) · [Mounted concept](docs/mounted.png) · [Assembly drawing](docs/placement.png) · [PCBWay review package](manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip)

[Angled assembly](docs/SMA-Assembly.png) · [Bare rear](docs/bare-rear.png)

[Four layers with I²C overlay](docs/routing/Four-layers.png) · [Return paths](docs/routing/Returns.png) · [ID and Qwiic](docs/id-detail.png) · [EEPROM detail](docs/routing/EEPROM.png)

[PoE stacking review](docs/PoE.md) · [Pi 4 with the official PoE+ HAT](docs/poe-pi4.png) · [Pi 5 with Waveshare G and H](docs/poe-pi5.png)

## SMA breakaway

**Supplied with the [SMA breakaway](docs/sma/) attached.** The PCB measures 83.50 × 56 mm overall and 65 × 56 mm after separation and edge dressing. The bracket contacts carry ground only. Fit a coax lead for each antenna.

[Flat, upright and edge-mounted hardware](docs/sma/Snap-assembly.png) · [Front and rear tab detail](docs/sma/Snap-detail.png)

Layout dimensions below use the 65 × 56 mm carrier as their reference. The fabrication and placement datum is the lower left of the full attached PCB, 18.50 mm further left.

## Layout

J2 opens to the right, 36.7 mm below the top edge. SDA and SCL leave pins 3 and 5 on L4, run diagonally below the radio via row, then turn towards J2. L3 provides continuous ground beneath both rear runs. Each uses one via and a 1.70 mm section on L1 beside J2. SDA measures 65.61 mm and SCL measures 62.61 mm.

L2 carries the power rails and ground under the radio. L3 provides the main ground plane. A 1.00 mm front trace connects pins 1 and 17 on the 3.3 V rail. Ground crosses both SMA tabs on all four layers. The [return path overlay](docs/routing/Returns.png) shows each signal against its nearest inner plane.

The right edge of U1 lines up with the centres of H2 and H3, 61.50 mm from the left carrier edge. Pin 1 is at the lower left. The two 3.9 kΩ pull-ups R4 and R5 sit on 2.10 mm centres with one 3.3 V via midway between their upper pads. R5 lines up with pin 6. ID_SD runs around the right of R4 and enters its lower pad from the upper right. ID_SC enters R5 from the upper left at 45°. ID_SD is 30.27 mm and ID_SC is 29.99 mm. Both traces stay on L1 over the L2 3.3 V region without vias.

C5 connects directly to U1 pin 8 with a 0.45 mm wide trace. The 3.9 kΩ write-protect pull-up R6 shares the supply via beside C5. The 9.83 mm write-protect trace passes through TP1 between R6 and pin 7. TP1 lines up with the lower pads of R4 and R5. Its vertical WP label sits above it.

The [nominal fit check](verification/fit.txt) gives 11.33 mm between the Qwiic socket and EEPROM including leads. A straight 25 × 8 × 4 mm cable exit allowance clears the simplified Pi 5 model by 1.70 mm with 16 mm spacers. Verify the physical plug, cable bend and case. To repeat the check with CadQuery and sexpdata, set `KICAD10_3DMODEL_DIR` to the standard KiCad model library and run `python3 verification/fit.py`.

[![Four aligned layers](docs/routing/Copper-preview.png)](docs/routing/Copper.png)

[Offline layer viewer](docs/routing/Copper.html) · [Inverted copper](docs/routing/Copper-Inverted.png) · [4 × 4 grid](docs/routing/4x4.png) · [Inverted grid](docs/routing/4x4-Inverted.png)

The 18 radio lands are 3.30 × 1.60 mm each. They extend 1.80 mm under the module and 1.50 mm outside. The [contact clearance check](verification/radio-contacts.png) allows 2.00 mm inboard for each contact and checks at least 0.50 mm beyond this for other L1 tracks and via rings. The 2.00 mm distance is a design allowance.

The L1 view numbers all 18 radio lands. Light outlines mark ground pads 2–4, 6–8 and 11. Grey pads 9 and 10 are unconnected. The dashed square marks the 15 × 15 mm exposed ground area. These markings appear only in the documentation.

The seven radio signals run from J1 on L4 over L3 ground. Each changes to L1 over L2 ground in a row 26.60 mm below the top edge. The spacing is 2.286 mm from BUSY through RESET and 2.54 mm from RESET to IRQ. Ground vias sit midway between MOSI and MISO and between NSS and SCK. SCK (67.65 mm) and NSS (63.97 mm excluding the pull-up branch) both pass between U2 pads 16 and 17. Check edge quality at U2 on a powered prototype.

**Radio supply** - Leave JP1 closed and JP2 open for the standard 5 V module. Before selecting 3.3 V, confirm the module voltage and Pi current budget, disconnect power, cut the 1.10 mm JP1 link and verify isolation with a meter. Only then bridge JP2. Never close both links. Leaving both open isolates the switch input from the supply rails. Signal pins can still feed an unpowered module.

Four vias feed JP1 from Pi 5 V and three feed JP2 from 3.3 V. The selected supply uses both L2 and L4. A via between the jumpers ties those layers together and four more feed U3 and C6. The switched output runs on L1 above C1 and through C2 and C3 to U2 pin 1. The 1.15 mm track leaves a checked 0.50 mm ground path above C1. C4 sits beside C3. C1 and C2 are unpasted spares. See the [isolated](verification/jumpers-isolated.rpt) and [3.3 V](verification/jumpers-3V3.rpt) test reports.

## Appearance

The RESOAuth lion above the radio and the HAT+ mark below it share a left edge. The name and version sit beside the lion. The NSS pull-up R1 sits by J1 pin 24. The open source hardware gear sits 1.50 mm to the right of HAT+ and matches its 3.70 mm height. The rear carries the jumper instructions, pin table, ground labels and crossed-out bin.

In the [rear table](docs/bare-rear.png), **PIN** gives the physical J1 pins, **GPIO** gives the supply voltage, BCM number or `ID ONLY`, and **FUNC** identifies the destination or signal. The first 12 rows follow the XQ and OL order, with `RF EN` in the `CE` position. **R** marks a carrier pull-up. GPIO8 connects directly to NSS with a 4.7 kΩ pull-up.

- **Qwiic SDA / Qwiic SCL** use pins 3 and 5 (GPIO2 and GPIO3). The Pi provides approximately 2 kΩ pull-ups. The carrier adds none on these lines.
- **EEPROM SDA / EEPROM SCL** use pins 27 and 28 (ID_SD and ID_SC). These pins are reserved for HAT identification. R4 and R5 pull the two lines up to 3.3 V through 3.9 kΩ each. See the [Raspberry Pi HAT+ specification](https://pip-assets.raspberrypi.com/categories/1215-raspberry-pi-hat/documents/RP-008281-DS-2-hat-plus-specification.pdf#page=5).

The tee shows where **JP1** (5 V from pins 2/4) and **JP2** (3.3 V from pins 1/17) feed the input of the load switch **SW**. Only one jumper may be closed. Cut JP1 before bridging JP2. The switch output supplies radio **VCC**. GPIO5 drives the RF EN control, with R2 and R3 setting the default bias.

The attached PCB extends 18.50 mm beyond the carrier on the microSD side. The HAT+ artwork is for layout review. Confirm mechanical fit, EEPROM behaviour and electrical compliance before releasing a marked board under the [Raspberry Pi wordmark guidelines](https://pip-assets.raspberrypi.com/categories/1215-raspberry-pi-hat/documents/RP-008287-DS-1-hat-plus-wordmark-guidelines.pdf).

## Stock and assembly

The [shared parts list](../panel/parts.csv) covers all 13 factory placements. Eight placements use the same five parts as XQ and OL. Three PI-specific SMT parts account for the other five placements. Fit J1 separately.

| Ref | Qty | Pi-specific item | Purpose |
| --- | ---: | --- | --- |
| U1 | 1 | [CAT24C32WI-GT3](https://www.onsemi.com/pdf/datasheet/cat24c32-d.pdf) | 32 Kbit ID EEPROM at 0x50 on the dedicated ID bus |
| U3 | 1 | [TPS22919DCKR](https://www.ti.com/lit/ds/symlink/tps22919.pdf) | 1.5 A rated load switch for the 5 V radio supply |
| R4, R5, R6 | 3 | 3.9 kΩ 0603 | ID_SD, ID_SC and write-protect pull-ups |
| J1 | 1 | Tall female 2 × 20 through-hole socket | Fitted underneath, matched to 16 mm standoffs |

C6 at the switch input and C3 at the radio both use the same 47 µF 16 V 1210 capacitor. C1 and C2 are optional 1210 positions in parallel with C3. Leave them empty for v0.1 assembly. Their copper lands are exposed for hand soldering and have no paste apertures. Recheck inrush and Pi supply droop before using additional capacitance.

The [native front export](assembly/front-pos.csv) includes U2 for reference. Use the 13-row Placement.csv in the review package for assembly. Reflow the 18 radio lands empty for pre-tinning and hand solder U2 later. TP1 and TP2 are bare probe pads. Leave the 15 mm ground opening free of paste. See [assembly notes](assembly/Assembly-notes.txt).

The carrier has four 2.75 mm unplated holes on 58 × 49 mm centres with 6.24 mm mask openings, following the [HAT mechanical drawing](https://github.com/raspberrypi/hats/blob/master/hat-board-mechanical.pdf). The SMA strip has one 3.3 mm M3 hole. Use a socket, four M2.5 spacers and screws as a matched set. [SparkFun PRT-29327](https://www.sparkfun.com/raspberry-pi-hat-hardware-kit.html) is a candidate. Verify the socket tails against 1.05 mm finished holes, total mating height and case clearance before ordering. The Pi 5 and socket STEP models show the intended envelopes. The Pi model omits some circuitry and the cooler. Check cable bends, cooling, and access to the flex connectors, microSD, power switch and PoE pins on the specific Pi. The left notch and an 8 × 23 mm opening at the lower edge allow cable routing. The new opening has an 11.5 mm mouth and four 1.75 mm corner radii. Fit cables before the carrier. The mount pattern is 58 × 49 mm with four 2.75 mm holes. See the official [Pi 5](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf) and [Pi 4](https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf) drawings.

## Control

The normal Pi GPIOs handle all radio signals. There is no TCA9537, no expander driver and no Qwiic address reservation. Keep the GPIO logic at 3.3 V. Numbers are BCM unless marked physical. [Pi GPIO documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio)

| Function | BCM | Physical | Destination |
| --- | ---: | ---: | --- |
| 5 V | NA | 2, 4 | JP1 feeds U3 by default, then U2.1 |
| 3.3 V | NA | 1, 17 | Qwiic, ID EEPROM and pull-ups, optional JP2 input |
| GND | NA | 6, 9, 14, 20, 25, 30, 34, 39 | Common ground |
| IRQ | 13 | 33 | U2.18 |
| SPI0 CE0 / NSS | 8 | 24 | U2.13 |
| BUSY | 27 | 13 | U2.14 |
| SCK | 11 | 23 | U2.12 |
| MISO | 9 | 21 | U2.16 |
| MOSI | 10 | 19 | U2.15 |
| Qwiic SDA | 2 | 3 | J2.3 |
| Qwiic SCL | 3 | 5 | J2.4 |
| RF_EN | 5 | 29 | U3.3, high enables the selected radio supply |
| RESET | 6 | 31 | U2.17 |
| EEPROM SDA | 0 | 27 | ID_SD to U1.5, R4 3.9 kΩ pull-up |
| EEPROM SCL | 1 | 28 | ID_SC to U1.6, R5 3.9 kΩ pull-up |

The Pi’s SPI0 CE0 selects the radio on NSS. NiceRF CE is a separate internal regulator enable. TP2 exposes CE for measurement. Its CE label sits between the round test point and radio pad 5. The module pulls it high internally. Avoid connecting that pad to Pi GPIO because the pull-up voltage is unspecified. [NiceRF pin definitions, page 6](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=6)

R2 biases RF_EN high from 3.3 V during normal operation. R3 provides a discharge path to ground when 3.3 V disappears. GPIO5 (physical pin 29) can drive RF_EN low to cut the module supply. GPIO17 is available for other uses. The switch discharges the output through QOD.

RF_EN leaves J1 on L4, then changes to L1 and crosses the L2 boundary between 3.3 V and ground once. The [white ring](docs/routing/Returns.png) marks the crossing. GPIO5 controls power separately from SPI. Check the enable transition and supply ramp on the prototype. A ground via between pads 1 and 2 connects the C3 and U2 ground pour to the inner ground copper.

R1 uses the shared 4.7 kΩ value to hold NSS high against a possible weak pull-down at boot. The Pi provides pull-ups for the Qwiic bus. Check the combined resistance with accessories connected. R1 stays on 3.3 V when U3 is off, so check for injection into the unpowered module before using GPIO5 for power cycling.

## Radio current

The [TPS22919 data sheet, sections 6.1, 6.5 and 8.3.2](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=4) specifies 1.5 A maximum continuous current. Short-circuit protection has separate thresholds. At 5 V input, the typical on-resistance at 25 °C is 89 mΩ. A 1.2 A load would therefore drop about 107 mV in U3 and dissipate 128 mW there. Higher junction temperature increases the drop. The socket, Pi supply, and carrier copper contribute additional voltage loss.

[NiceRF specifies](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=5) less than 1.2 A at 433 MHz / 2 W, 0.8 A at 868 or 915 MHz / 1 W, and 0.9 A at 2.4 GHz / 1 W under its stated 5 V test conditions. The Pi and other peripherals have their own current requirements. Verify peak demand and temperature under the intended load.

### Setting transmit power

GPIO5 switches the supply. Firmware selects the sub-GHz PA configuration and sets drive over SPI. [NiceRF’s 868/915 MHz measurements](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=7) give 28.3 dBm at 540 mA for raw `TxPower` 31 and 29.3 dBm at 637 mA for 37 with SF12 and 125 kHz bandwidth. These values refer to `SetTxParams` (0x0203). [RadioLib’s LR2021 driver](https://github.com/jgromes/RadioLib/blob/master/src/modules/LR2021/LR2021_config.cpp) maps its dBm argument through a PA table.

Calibrate the fitted module into a rated 50 Ω load. Account for antenna gain, feed loss and the applicable sub-band limits before radiating.

## Prototype checks

1. Inspect J1 orientation from the top, with Ethernet to the right. Pin 1 is on the inner row at the left. Confirm power and ground continuity and that the 5 V and 3.3 V rails are separate. Use a single supply via the Pi. This board has no independent power input.
2. Verify the RF_EN and RF_VCC waveforms through power-up, standby and shutdown. Specifically test with 5 V present and Pi 3.3 V absent. Check for any current into unpowered GPIOs in both directions. The bias network is intended to switch off in standby. This requires measurement.
3. With power stable, verify SPI0 is enabled and use chip select 0. Start at 1 MHz, reset the module and observe BUSY. Use I²C1 for Qwiic only if needed. No radio driver is bundled. Before switching RF_EN off, quiesce the radio and SPI, drive SCK, MOSI, NSS and RESET low and keep MISO, BUSY and IRQ as inputs without pulls. Ensure the kernel has released the SPI pins first. If unable to control the pins reliably, leave RF_EN enabled while the Pi is running. Reinitialise the radio after a power cycle.
4. Verify both coax outputs with NiceRF for the ordered band. U2.9 and U2.10 have isolated lands. Use the module’s fitted sockets with suitable antennas or correctly rated loads before transmitting. Check thermal contact requirements for the underside of U2. The 15 × 15 mm exposed ground square covers both nominal underside regions. Check the actual module and gap before assembly. Solder only the 18 edge lands. Leave the square free of solder and paste.
5. Budget the Pi, accessories and radio together. NiceRF specifies up to the 1.2 A class at 5 V for the highest-power 433 MHz mode. The switch rating alone cannot establish available TX power. Check voltage at U2.1 during long bursts, switch temperature and Pi undervoltage status. C6 (47 µF) charges directly from 5 V. The switch controls the ramp for C3 (47 µF), C4 and any additions at C1 and C2. Check effective capacitance at 5 V and startup current.

## ID and validation

This prototype uses the ID interface for the standard, non-stacking class in the [Raspberry Pi HAT+ specification](https://datasheets.raspberrypi.com/hat/hat_plus_specification.pdf). Compliance depends on physical testing. The board identifies Raspberry Pi 4 Model B and Raspberry Pi 5 as the intended hosts. It draws power via J1 and declares zero supplied current.

- Sections 2 and 3 reserve GPIO0 and GPIO1 for U1 with 3.9 kΩ pull-ups. R6 uses 3.9 kΩ for write protection. This differs from the 1 kΩ specified in section 3.3. See the [WP voltage check](verification/review.md#eeprom-write-protection). The CAT24C32 is at 0x50. The [v2 template](firmware/id.txt) uses product version 0x0001 for v0.1.
- Section 3 recommends an overlay name and Appendix A lists the overlay record as required. The template requests the stock [spi0-1cs overlay](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/spi0-1cs-overlay.dts) to select GPIO8 and disable the second SPI0 device. Check that the target OS provides it and verify discovery on both hosts. Avoid conflicting SPI overlays. Configure the remaining radio GPIOs in the application and enable I²C1 separately for Qwiic.
- Sections 5–7 cover host markings, the GPIO header, mounting and standby. Use the four mounts and nominal 16 mm spacing. Confirm the Pi 4 and 5 PoE headers, cooling and cable access on actual hardware. Test arbitrary rail order, including 5 V present without 3.3 V. Check loss and restoration of each rail as well as shutdown.

Use [Raspberry Pi eeptools](https://github.com/raspberrypi/utils/tree/master/eeptools) to generate an individual binary for each unit. Archive the assigned UUID per unit. Ground TP1 only while programming the EEPROM, then release it and verify the contents. On the first prototype, confirm that writes are blocked with TP1 released, including after a power cycle. Do not reuse one generated image for multiple units.

```sh
eepmake firmware/id.txt unit.eep
eepdump unit.eep unit.txt
eepmake unit.txt check.eep
cmp unit.eep check.eep
```

The template was round-tripped with eeptools revision c766eb31efe79da8ad9043ca058351f3811f0382. With eepmake and eepdump on PATH, run `python3 verification/check_id.py`. Two independent 91-byte v2 images had distinct UUIDs. Both decoded and rebuilt byte-for-byte with the expected vendor and overlay records. No physical EEPROM has been programmed.

The PCB has front signal and ground copper, split power and ground on In1, a ground plane on In2 and rear routing with ground fill. Confirm the nominal 1.6 mm stack-up with the fabricator. KiCad 10 checks cover [ERC](verification/erc.rpt), [refilled DRC](verification/drc.rpt) and [saved copper with schematic parity](verification/saved.rpt). [Geometry checks](verification/geometry.txt) check the full trace width against adjacent reference copper outside each signal’s own launch clearances. Run `python3 verification/check.py` with sexpdata and Shapely to repeat them. Mechanical fit, standby sequencing, high-power operation and RF remain untested.

Run `make previews` at the repository root to render the PCB and the illustrative [Pi 5 envelope](docs/fit/Pi-5-envelope.step). See the [PoE notes](docs/PoE.md) for separate stacking checks.

Adapted from [RESOWares Botaurus v0.1](https://github.com/RESOAuth/resowares-botaurus/tree/v0.1) and [Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/tree/v0.1). Changes include the Pi interface, identification, supply switch, outline, copper, models and documentation. © 2026 RESOAuth. [CC BY-SA 4.0](LICENSE). Standard footprints adapted from the [KiCad libraries](https://www.kicad.org/libraries/license/). The [open hardware gear](https://oshwa.org/resources/open-source-hardware-logo/) is by Macklin Chaffee. The RESOAuth mark and crossed bin derive from Fulmar.
