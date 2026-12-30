# RESOWares Botaurus-PI v0.1

Botaurus-PI is a four-layer, 65 × 56 mm Raspberry Pi 4 Model B and Pi 5 add-on prototype. The [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html) faces the microSD end. Both antenna cables leave away from Ethernet and USB. The Pi provides 5 V, SPI0 and control GPIOs. J2 sits on the right edge below the ID EEPROM, with the cable exiting towards the USB and Ethernet end. Qwiic carries 3.3 V and I²C1.

[![Board on a simplified Pi 5 and the additional parts](docs/preview.png)](docs/overview.png)

[KiCad project](design/RESOWares-Botaurus-PI.kicad_pro) · [PCB](design/RESOWares-Botaurus-PI.kicad_pcb) · [Schematic](docs/RESOWares-Botaurus-PI.svg) · [BOM](assembly/bom.csv) · [Placements](assembly/front-pos.csv)

[Front](docs/front.png) · [Rear](docs/rear.png) · [Bare board](docs/bare.png) · [Mounted concept](docs/mounted.png) · [Assembly drawing](docs/placement.png) · [PCBWay review package](manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip)

[![Bare front and rear](docs/legends-preview.png)](docs/legends.png)

[Populated front and rear](docs/assembled.png) · [VCC pad detail](docs/routing/VCC.png) · [Fitted capacitors](docs/routing/VCC-fitted.png) · [Power routing](docs/routing/Power.png) · [RF EN detail](docs/routing/RF-EN.png) · [ID and Qwiic layout](docs/routing/ID.png) · [EEPROM pull-ups](docs/routing/EEPROM.png) · [EEPROM and Qwiic detail](docs/id-detail.png) · [Qwiic routing over L3](docs/routing/Qwiic.png) · [L1 with radio pads](docs/routing/L1.png) · [All four copper layers](docs/routing/Copper.png) · [Interactive copper viewer](docs/routing/Copper.html) · [Inverted copper](docs/routing/Copper-Inverted.png)

[PoE stacking review](docs/PoE.md) · [Pi 4 with the official PoE+ HAT](docs/poe-pi4.png) · [Pi 5 with Waveshare G and H](docs/poe-pi5.png)

## Antenna mounting option

[Optional snap-off SMA strip](options/SMA/README.md) · [Flat and upright assemblies](options/SMA/Snap-assembly.png) · [Breakaway ground links](options/SMA/Snap-detail.png)

The separate PI option tests a 40 mm strip for the Botaurus family. The standard design, panel and fabrication files retain the original outline.

## Layout

J2 opens to the right, 30.9 mm below the top edge. Its centre is 2.75 mm to the right of U1 and 11.525 mm lower. The Qwiic and 3V3 labels sit below the socket. SDA and SCL leave GPIO header pins 3 and 5 directly on L4. Both run over continuous L3 3.3 V copper and pass beneath the front RESET and IRQ traces. Each has one via beside J2 and a 1.70 mm connection on L1. The total lengths are 65.70 mm for SDA and 63.41 mm for SCL.

The L3 5 V feed turns down to the right of both Qwiic pins. The RESET and IRQ vias sit 27.06 mm from the top edge. Their positions leave a straight run across L4 to the socket above the two cable slots.

The right edge of U1 lines up with the centres of H2 and H3, 61.50 mm from the left board edge. Pin 1 is at the lower left. The two 3.9 kΩ pull-ups R4 and R5 sit on 2.10 mm centres with one 3.3 V via midway between their upper pads. R5 lines up with pin 6. ID_SD runs around the right of R4 and enters its lower pad from the upper right. ID_SC enters R5 from the upper left at 45°. ID_SD is 30.27 mm and ID_SC is 29.99 mm. Both traces stay on L1 over L2 ground without vias.

C4 connects directly to U1 pin 8 with a 0.45 mm wide trace. The 1 kΩ write-protect pull-up R6 shares the supply via beside C4. The 9.83 mm write-protect trace passes through TP1 between R6 and pin 7. TP1 lines up with the lower pads of R4 and R5. Its vertical WP label sits above it.

The [nominal fit check](verification/fit.txt) gives 5.53 mm between the Qwiic socket and EEPROM including leads. A straight 25 × 8 × 4 mm cable exit allowance clears the simplified Pi 5 USB housing by 1.64 mm with 16 mm spacers. Verify the physical plug, cable bend and case. To repeat the check with CadQuery and sexpdata, set `KICAD10_3DMODEL_DIR` to the standard KiCad model library and run `python3 verification/fit.py`.

[![Front and back traces aligned in front view](docs/tracks-preview.png)](docs/tracks.png)

The 18 radio lands are 3.30 × 1.60 mm each. They extend 1.80 mm under the module and 1.50 mm outside. The [contact clearance check](verification/radio-contacts.png) allows 2.00 mm inboard for each contact and checks at least 0.50 mm beyond this for other L1 tracks and via rings. The 2.00 mm distance is a design allowance.

The L1 view numbers all 18 radio lands. Light outlines mark ground pads 2–4, 6–8 and 11. Grey pads 9 and 10 are unconnected. The dashed square marks the 13 mm exposed ground area. These markings appear only in the documentation.

SCK (56.80 mm) and NSS (59.16 mm) pass either side of the radio ground square. Both stay on L1 over L2 ground with no vias. BUSY changes layers at the GPIO end to keep its rear trace over a single 3.3 V region. MOSI and MISO each change layers once near the GPIO header. They pass between U2 ground pads 4 and 3 on L1 with a 0.55 mm edge gap, then run straight into the inner edges of pads 15 and 16. Three ground vias at 5.25 mm pitch sit midway between the lower runs. Vias below pad 4 and above pad 15 tie the ground strip between BUSY and MOSI to L2. L4 signals use a power plane as their nearest reference. Plane continuity alone cannot establish high-frequency return impedance at a layer change. Check edges and ringing at U2 on a powered prototype.

Four 0.30 mm vias form an L with 0.85 mm spacing within each pair. They bring 5 V from L3 to a [flat-topped copper fill](docs/routing/Switch.png) on L1. The fill aligns with the top edge of U3 pin 1 and meets the full 1.15 mm width of the C3 supply pad. Other vias clear the entire 5 V region. U3 pins 5 and 6 share a 1.00 mm copper connection that widens to 1.15 mm above the pads. A short 0.22 mm ground trace connects pin 2 to the front pour between the pin rows. The switched rail stays on L1. The centres of the right-hand pads on C6, C5 and C2 line up with the radio VCC pad, 41.7156 mm from the left edge. The 1.15 mm switched feed runs above C6 and straight down the bank to VCC. The bend leaves a continuous strip of front ground connected to J1 pin 25, about 0.55 mm wide where it passes NSS and ID_SC. C1 connects to the top of the VCC land through a 1.00 mm wide branch. C3, C2, C1 and C4 form a row 17.85 mm from the top edge. The vertical SW and 47uF labels sit to the left of U3 and C3 respectively. The two 0.1 µF values sit vertically above C1 and C4. The C6, C5 and C2 references form one vertical column. C5, C6 and SW have a 0.16 mm gap to their outline strokes in the front silkscreen plot. The rectangles mark the two spare positions, C6 and C5. RF_EN runs below the 5 V region on L4 over continuous 3.3 V copper. U2 is centred 26.0 mm from the left edge and 32.5 mm from the top. The copper around the 13 mm exposed square extends at least 0.68 mm beyond the opening. See the [family review](../panel/fabrication.md) for measured clearances and fabrication advice.

## Appearance

The right-aligned name and version sit to the left of the RESOAuth mark. The rear carries the host designation, a table from physical pin to BCM GPIO to radio function and the two 5.6 mm marks, aligned on the same centreline. RF EN controls the supply switch.

The prototype artwork uses Raspberry Pi’s [white HAT+ symbol](https://pip-assets.raspberrypi.com/categories/1215-raspberry-pi-hat/documents/RP-008285-DS-1-hat-plus-symbol-white.svg) on the black mask. The printed outline is 3.70 mm high and 9.38 mm wide with the supplied proportions. Raspberry Pi’s [wordmark guidelines](https://pip-assets.raspberrypi.com/categories/1215-raspberry-pi-hat/documents/RP-008287-DS-1-hat-plus-wordmark-guidelines.pdf) recommend 2.25–5 mm height and restrict the mark to compliant products. The artwork is included for review. Confirm the electrical, EEPROM and mechanical requirements below before releasing a marked product. The HAT+ artwork belongs to Raspberry Pi and is outside the project’s general artwork licence.

## Stock and assembly

The [shared parts list](../panel/parts.csv) covers all 13 factory placements. Seven placements use the same five parts as XQ and OL. Five PI-specific SMT parts account for the other six placements. Fit J1 separately.

| Ref | Qty | Pi-specific item | Purpose |
| --- | ---: | --- | --- |
| U1 | 1 | [CAT24C32WI-GT3](https://www.onsemi.com/pdf/datasheet/cat24c32-d.pdf) | 32 Kbit ID EEPROM at 0x50 on the dedicated ID bus |
| U3 | 1 | [TPS22919DCKR](https://www.ti.com/lit/ds/symlink/tps22919.pdf) | 1.5 A rated load switch for the 5 V radio supply |
| C2 | 1 | [Samsung CL32A107MPVNNNE](https://product.samsungsem.com/mlcc/CL32A107MPVNNN.do), 100 µF 10 V X5R 1210 | Switched radio supply, nearest U2 |
| R4, R5 | 2 | 3.9 kΩ 0603 | ID_SD and ID_SC pull-ups |
| R6 | 1 | 1 kΩ 0603 | Write-protect pull-up |
| J1 | 1 | Tall female 2 × 20 through-hole socket | Fitted underneath, matched to 16 mm standoffs |

C5 and C6 are optional 1210 positions in parallel with C2. Leave them empty for v0.1 assembly. Their copper lands are exposed for hand soldering and have no paste apertures. Recheck inrush and Pi supply droop before using additional capacitance.

The [native front export](assembly/front-pos.csv) includes U2 for reference. Use the 13-row Placement.csv in the review package for assembly. Reflow the 18 radio lands empty for pre-tinning and hand solder U2 later. TP1 and TP2 are bare probe pads. Leave the 13 mm ground opening free of paste. See [assembly notes](assembly/Assembly-notes.txt).

Use a socket, four M2.5 spacers and screws as a matched set. [SparkFun PRT-29327](https://www.sparkfun.com/raspberry-pi-hat-hardware-kit.html) is a candidate. Verify the socket tails against 1.05 mm finished holes, total mating height and case clearance before ordering. The Pi 5 and socket STEP models show the intended envelopes. The Pi model omits some circuitry and the cooler. Check cable bends, cooling, and access to the flex connectors, microSD, power switch and PoE pins on the specific Pi. The left notch and two slots allow cable routing. Fit cables before the carrier. The mount pattern is 58 × 49 mm with four 2.75 mm holes. See the official [Pi 5](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf) and [Pi 4](https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf) drawings.

## Control

The normal Pi GPIOs handle all radio signals. There is no TCA9537, no expander driver and no Qwiic address reservation. Keep the GPIO logic at 3.3 V. Numbers are BCM unless marked physical. [Pi GPIO documentation](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio)

| Function | BCM | Physical | Destination |
| --- | ---: | ---: | --- |
| SCK | 11 | 23 | U2.12 |
| MOSI | 10 | 19 | U2.15 |
| MISO | 9 | 21 | U2.16 |
| SPI0 CE0 / NSS | 8 | 24 | U2.13 |
| BUSY | 27 | 13 | U2.14 |
| IRQ | 13 | 33 | U2.18 |
| RESET | 6 | 31 | U2.17 |
| RF_EN | 5 | 29 | U3.3, high enables the 5 V supply |
| SDA, SCL | 2, 3 | 3, 5 | J2.3, J2.4 |
| ID_SD, ID_SC | 0, 1 | 27, 28 | U1.5, U1.6 only, with 3.9 kΩ pull-ups |

The Pi’s SPI0 CE0 selects the radio on NSS. NiceRF CE is a separate internal regulator enable. TP2 exposes CE for measurement. Its CE label sits between the round test point and radio pad 5. The module pulls it high internally. Avoid connecting that pad to Pi GPIO because the pull-up voltage is unspecified. [NiceRF pin definitions, page 6](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=6)

R2 biases RF_EN high from 3.3 V during normal operation. R3 provides a discharge path to ground when 3.3 V disappears. GPIO5 (physical pin 29) can drive RF_EN low to cut the module supply. GPIO17 is available for other uses. The switch discharges the output through QOD.

The enable trace runs from J1 on L4, changes layers once, then runs down the left of the capacitor bank between U2 pads 3 and 2 and below pads 2 and 1 on L1. It avoids both 5 V rails. A ground via midway between pads 2 and 1 connects the shared C2 and U2 ground pour to L2. R2, R3 and R6 line up between the radio and EEPROM bypass capacitors.

R1 uses the shared 4.7 kΩ value to hold NSS high against a possible weak pull-down at boot. The Pi provides pull-ups for the Qwiic bus. Check the combined resistance with accessories connected. R1 stays on 3.3 V when U3 is off, so check for injection into the unpowered module before using GPIO5 for power cycling.

## Radio current

The [TPS22919 data sheet, sections 6.1, 6.5 and 8.3.2](https://www.ti.com/lit/ds/symlink/tps22919.pdf#page=4) specifies 1.5 A maximum continuous current. Short-circuit protection has separate thresholds. At 5 V input, the typical on-resistance at 25 °C is 89 mΩ. A 1.2 A load would therefore drop about 107 mV in U3 and dissipate 128 mW there. Higher junction temperature increases the drop. The socket, Pi supply, and carrier copper contribute additional voltage loss.

[NiceRF specifies](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=5) less than 1.2 A at 433 MHz / 2 W, 0.8 A at 868 or 915 MHz / 1 W, and 0.9 A at 2.4 GHz / 1 W under its stated 5 V test conditions. The Pi and other peripherals have their own current requirements. Verify peak demand and temperature under the intended load.

### Setting transmit power

GPIO5 switches the supply. Firmware selects the sub-GHz PA configuration and sets drive over SPI. [NiceRF’s 868/915 MHz measurements](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=7) give 28.3 dBm at 540 mA for raw `TxPower` 31 and 29.3 dBm at 637 mA for 37 with SF12 and 125 kHz bandwidth. These values refer to `SetTxParams` (0x0203). [RadioLib’s LR2021 driver](https://github.com/jgromes/RadioLib/blob/master/src/modules/LR2021/LR2021_config.cpp) maps its dBm argument through a PA table.

Calibrate the fitted module into a rated 50 Ω load. Account for antenna gain, feed loss and the applicable sub-band limits before radiating.

## Prototype checks

1. Inspect J1 orientation from the top, with Ethernet to the right. Pin 1 is on the inner row at the left. Confirm power and ground continuity and that the 5 V and 3.3 V rails are separate. Use a single supply via the Pi. This board has no independent power input.
2. Verify the RF_EN and RF_5V waveforms through power-up, standby and shutdown. Specifically test with 5 V present and Pi 3.3 V absent. Check for any current into unpowered GPIOs in both directions. The bias network is intended to switch off in standby. This requires measurement.
3. With power stable, verify SPI0 is enabled and use chip select 0. Start at 1 MHz, reset the module and observe BUSY. Use I²C1 for Qwiic only if needed. No radio driver is bundled. Before switching RF_EN off, quiesce the radio and SPI, drive SCK, MOSI, NSS and RESET low and keep MISO, BUSY and IRQ as inputs without pulls. Ensure the kernel has released the SPI pins first. If unable to control the pins reliably, leave RF_EN enabled while the Pi is running. Reinitialise the radio after a power cycle.
4. Verify both coax outputs with NiceRF for the ordered band. U2.9 and U2.10 have isolated lands. Use the module’s fitted sockets with suitable antennas or correctly rated loads before transmitting. Check thermal contact requirements for the underside of U2. The 13 × 13 mm exposed ground square covers both nominal underside regions. Check the actual module and gap before assembly. Solder only the 18 edge lands. Leave the square free of solder and paste.
5. Budget the Pi, accessories and radio together. NiceRF specifies up to the 1.2 A class at 5 V for the highest-power 433 MHz mode. The switch rating alone cannot establish available TX power. Check voltage at U2.1 during long bursts, switch temperature and Pi undervoltage status. C3 (47 µF) charges directly from 5 V. The switch controls the ramp for C2 (100 µF), C1 and any additions at C5 and C6. Check effective capacitance at 5 V and startup current.

## ID and validation

This prototype targets the standard, non-stacking class in the [Raspberry Pi HAT+ specification](https://pip-assets.raspberrypi.com/categories/1215-raspberry-pi-hat/documents/RP-008281-DS-1-hat-plus-specification.pdf). Compliance depends on physical testing. The board identifies Raspberry Pi 4 Model B and Raspberry Pi 5 as the intended hosts. Section 5 recommends including HAT+ in the product name. The prototype retains the family identifier Botaurus-PI and places the wordmark separately. It draws power via J1 and declares zero supplied current.

- Sections 2 and 3 reserve GPIO0 and GPIO1 for U1 with 3.9 kΩ pull-ups. The 1 kΩ pull-up holds write protection high. The CAT24C32 is at 0x50. The [v2 template](firmware/id.txt) uses product version 0x0001 for v0.1.
- Section 3 recommends an overlay name and Appendix A lists the overlay record as required. The template requests the stock [spi0-1cs overlay](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/spi0-1cs-overlay.dts) to select GPIO8 and disable the second SPI0 device. Check that the target OS provides it and verify discovery on both hosts. Avoid conflicting SPI overlays. Configure the remaining radio GPIOs in the application and enable I²C1 separately for Qwiic.
- Sections 5–7 cover host markings, the GPIO header, mounting and standby. Use the four mounts and nominal 16 mm spacing. Confirm the Pi 4 and 5 PoE headers, cooling and cable access on actual hardware. Test arbitrary rail order, including 5 V present without 3.3 V. Check loss and restoration of each rail as well as shutdown.

Use [Raspberry Pi eeptools](https://github.com/raspberrypi/utils/tree/master/eeptools) to generate an individual binary for each unit. Archive the assigned UUID per unit. Ground TP1 only while programming the EEPROM, then release it and verify the contents. Do not reuse one generated image for multiple units.

```sh
eepmake firmware/id.txt unit.eep
eepdump unit.eep unit.txt
eepmake unit.txt check.eep
cmp unit.eep check.eep
```

The template was round-tripped with eeptools revision c766eb31efe79da8ad9043ca058351f3811f0382. With eepmake and eepdump on PATH, run `python3 verification/check_id.py`. Two independent 91-byte v2 images had distinct UUIDs. Both decoded and rebuilt byte-for-byte with the expected vendor and overlay records. No physical EEPROM has been programmed.

The PCB has front signal and ground copper, an In1 ground plane, an In2 power plane and rear routing with ground fill. Confirm the nominal 1.6 mm stack-up with the fabricator. KiCad 10 checks cover [ERC](verification/erc.rpt), [refilled DRC](verification/drc.rpt) and [saved copper with schematic parity](verification/saved.rpt). [Geometry checks](verification/geometry.txt) check the full trace width against adjacent reference copper outside each signal’s own launch clearances. Run `python3 verification/check.py` with sexpdata and Shapely to repeat them. Mechanical fit, standby sequencing, high-power operation and RF remain untested.

To regenerate the images, install the KiCad 10 standard STEP libraries, sexpdata and Pillow. Run `python3 docs/fit/render.py` followed by `python3 docs/fit/overview.py`, `python3 docs/fit/plots.py` and `python3 docs/fit/silk.py`. Run `python3 manufacturing/build.py` from this folder in the complete repository to refresh the PCBWay package. After building the package, run `python3 docs/fit/layers.py` with Playwright and its Chromium browser to regenerate the aligned Gerber views. Run `python3 docs/fit/power.py` for the assembly, EEPROM and VCC pad details and `python3 docs/fit/qwiic.py` for the Qwiic overlay. Run `python3 docs/fit/rf_en.py` to overlay the two RF_EN trace layers on L3. Open the HTML file locally to select a net, isolate layers, hide copper fills, invert colours or flip the rear. The mounting scene uses the simplified [Pi 5 envelope](docs/fit/Pi-5-envelope.step) only during rendering.

Adapted from [RESOWares Botaurus v0.1](https://github.com/RESOAuth/resowares-botaurus/tree/v0.1) and [Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/tree/v0.1). Changes include the Pi interface, identification, supply switch, outline, copper, models and documentation. © 2026 RESOAuth. [CC BY-SA 4.0](LICENSE). Standard footprints adapted from the [KiCad libraries](https://www.kicad.org/libraries/license/). The [open hardware gear](https://oshwa.org/resources/open-source-hardware-logo/) is by Macklin Chaffee. The RESOAuth mark and crossed bin derive from Fulmar.
