# Botaurus v0.1 prototype review

**Engineering review only.** No board has been fabricated, measured or qualified as a HAT+. Each single-board package includes the SMA breakaway. For a combined quote see the [routed panel and factory separation instructions](sma/). Confirm the stack, black mask, tab retention and stencil instructions with PCBWay before release.

[PI routing](../PI%20-%20Raspberry%20Pi/docs/routing/Copper.png) · [PI assembly](../PI%20-%20Raspberry%20Pi/docs/placement.png) · [Part numbers and designators](parts.csv) · [Family geometry](checks.md)

## Three PI passes

1. **Interface, power and fit.** Kept U1, a CAT24C32 at 0x50. ID_SD and ID_SC have dedicated 3.9 kΩ pull-ups. TP1 controls write protection with a 1 kΩ pull-up. Qwiic uses BCM2 and BCM3 with the Pi’s existing pulls. SPI0, IRQ, BUSY and RESET use Pi pins directly. GPIO5 on physical pin 29 controls U3, so PI needs no expander. CE stays on the radio’s internal bias with access at TP2. Four 2.75 mm holes match the 58 × 49 mm pattern. At nominal 16 mm spacing the simplified [fit check](../PI%20-%20Raspberry%20Pi/verification/fit.txt) gives the plug exit volume 1.64 mm clearance after staggering the Qwiic socket and ID EEPROM. Their modelled separation is 5.53 mm.
2. **Routing and return paths.** U2 and its thermal opening moved down 2 mm. SCK runs 56.80 mm over L2 ground. BUSY changes layers near J1 to avoid the L3 split. BUSY measures 44.33 mm and NSS measures 59.16 mm. Short rear SPI sections use the contiguous L3 3.3 V region. The 1.15 mm switched feed routes above C6 and through the bank to U2. The ground margin beyond the square increased from 0.343 to 0.684 mm. U1 faces the GPIO header. The two 3.9 kΩ pull-ups share a 3.3 V via midway between their supply pads. R6 sits beside C4 on the same local supply feed as the capacitor. Both ID traces stay on L1. Qwiic SDA and SCL run on L4 over 3.3 V copper, with one via each at the socket. The L3 5 V feed passes to the right of both GPIO pins. See the [signal checks](../PI%20-%20Raspberry%20Pi/verification/geometry.txt).
3. **Manufacturing and verification.** Moved drills away from lettering and thickened the IC markings. Checked full trace widths on PI against adjacent plane fills outside the corresponding pin or via clearances. Corrected a small overlap at BUSY. Checked paste, switch and EEPROM orientation, ID isolation, radio pin map and the [assembly package](../PI%20-%20Raspberry%20Pi/manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip). The 14-row design export includes the radio. The factory file has 13 rows.

The [HAT+ specification](https://datasheets.raspberrypi.com/hat/hat_plus_specification.pdf) requires compatibility with 5 V present and 3.3 V absent and specifies the ID bus. Appendix A lists a Device Tree record. The [template](../PI%20-%20Raspberry%20Pi/firmware/id.txt) requests the [stock spi0-1cs overlay](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/spi0-1cs-overlay.dts) for CE0 on GPIO8. It disables the second SPI0 device. Check the target OS before programming. Two 91-byte test images decoded and rebuilt identically with distinct UUIDs. Program each assembled board separately. Application software handles the radio controls and Qwiic needs I²C1 enabled.

Why keep the switch and bias parts? The [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf) disconnects the radio supply on loss of enable and discharges its output. R2 and R3 give ON a defined state. R1 holds NSS high at boot. Four vias in an L feed U3 pin 1 and the 47 µF input capacitor C3 through a shared copper fill. All other vias clear the L3 5 V region. The switch controls the ramp to C2 (100 µF). C5 and C6 are optional parallel pads with no paste or placements. The 1.5 A continuous switch rating does not guarantee the host supply can sustain TX. See [PI bring-up](../PI%20-%20Raspberry%20Pi/README.md) for the power sequence and checks.

The [PI prototype](../PI%20-%20Raspberry%20Pi/README.md#appearance) omits the HAT+ mark. Check the full 83.50 × 56 mm envelope, power sequencing, EEPROM and mechanical clearances before making any compliance claim. Inspect the [four aligned copper layers](../PI%20-%20Raspberry%20Pi/docs/routing/Copper.html) locally.

## Three family passes

1. **Assembly and sourcing.** Compared all three placement lists, shared footprints and parts. On OL four ground via bores overlapped same-net solder lands, two at J3 and two at U2. Moved those vias outside the pads to reduce solder wicking. Two more ground vias moved away from printing. No signal pin assignments changed.
2. **Electrical and mechanical checks.** Ran ERC, both saved and refilled DRC, parity, stack, Qwiic, clock and thermal-window checks. All three clocks stay over L2 ground without a via. All three ground openings are solid and paste-free. The [nine-carrier layout](sma/) fits three of each model with all nine strips attached on a 274.5 × 210 mm panel.
3. **Release files.** Re-exported 10 Gerber layers and two drill files per model with KiCad 10.0.9. All 36 matched the packages after removing creation timestamps. Matched the BOM, part numbers, KiCad positions, front rotations and stencil centres to each board. A correct data export cannot verify a physical pick-and-place machine’s zero angle. Confirm pin 1 with the assembler.

## PCBWay review

Dimensions in mm. The two rear 0.20 mm ground links on each breakaway are the narrowest tracks. Clearance is the configured minimum, checked by DRC. Pad gap is the smallest different-net pad spacing within an SMD footprint. U3 web is the actual strip of mask between adjacent plotted openings. Bore distance is from the via drill edge to the closest front SMD land. SMT and paste columns count placements and apertures.

| Model | Track | Clearance rule | IC pad gap | U3 mask web | Via bore to SMD | Vias | SMT | Paste |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| XQ | 0.200 | 0.200 | 0.230 | 0.128 | 0.295 | 51 | 10 | 50 |
| OL | 0.200 | 0.200 | 0.230 | 0.128 | 0.330 | 60 | 8 | 46 |
| PI | 0.200 | 0.200 | 0.300 | 0.198 | 0.370 | 82 | 13 | 58 |

- **Copper.** The 6/6 mil target is 0.1524 mm. All three use a 0.20 mm minimum track and clearance rule, including the two sacrificial ground links. The 0.65/0.30 mm vias give a nominal 0.175 mm annulus. Ask for both sides tented. Confirm 1.60 mm FR-4, 35/18/18/35 µm copper, ENIG, black mask and white legend against the [PCBWay process table](https://www.pcbway.com/capabilities.html).
- **Mask and print.** PCBWay lists a 4.5 mil (0.1143 mm) black mask bridge for this copper class. U3 on XQ and OL has only about 0.014 mm margin. Confirm separate openings with no automatic enlargement that eliminates the web. Board text meets the [0.15 mm stroke and 0.8 mm height guidance](https://www.pcbway.com/helpcenter/design_instruction/How_to_make_my_silkscreen_clear_and_beautiful_on_PCB__.html). Check small graphics in the CAM proof. Four XQ via locations intended for tenting overlap the rear title and instruction lettering. Check that the text remains legible after CAM processing.
- **Assembly.** Use the board-specific BOM and Placement.csv in each package per [PCBWay’s assembly requirements](https://www.pcbway.com/assembly-file-requirements.html). Confirm the 18 U2 edge pads are printed and reflowed empty for later hand soldering, including the two isolated antenna lands. Keep the 13 × 13 mm ground square free of paste, solder and adhesive. Check the real module’s underside and gap before selecting a thermal interface. Leave hosts, radio, headers and fasteners off the SMT order.

## Procurement

The eleven candidates below had distributor listings at review. These are sourcing references. Request a [PCBWay sourcing quote](https://www.pcbway.com/pcb_prototype/Electronic_Components.html) to confirm current stock, lead time, packaging, attrition and allowed substitutions. The counts exclude spares, host boards, radio, sockets, headers and mounting hardware. For PI the five extra SMT types are U1, U3, C2, the 3.9 kΩ pair and the 1 kΩ resistor. Check effective bulk capacitance at 5 V and the connector’s side-entry orientation.

| Part | Manufacturer part number | China distributor | XQ | OL | PI | Three of each |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 100 nF 50 V X7R 0805 | Samsung Electro-Mechanics CL21B104KBCNNNC | [C1711](https://www.lcsc.com/product-detail/C1711.html) | 2 | 2 | 2 | 18 |
| 47 uF 16 V X5R 1210 | Samsung Electro-Mechanics CL32A476KOJNNNE | [C2932477](https://www.lcsc.com/product-detail/C2932477.html) | 1 | 1 | 1 | 9 |
| 100 uF 10 V X5R 1210 | Samsung Electro-Mechanics CL32A107MPVNNNE | [C23742](https://www.lcsc.com/product-detail/C23742.html) | 0 | 0 | 1 | 3 |
| SH four-pin side entry | JST SM04B-SRSS-TB(LF)(SN) | [C160404](https://www.lcsc.com/product-detail/C160404.html) | 1 | 1 | 1 | 9 |
| 4.7 kOhm 1% 0603 | Yageo RC0603FR-074K7L | [C99782](https://www.lcsc.com/product-detail/C99782.html) | 3 | 1 | 2 | 18 |
| 100 kOhm 1% 0603 | Yageo RC0603FR-07100KL | [C14675](https://www.lcsc.com/product-detail/C14675.html) | 2 | 2 | 1 | 15 |
| VSSOP-10 DGS | TI TCA9537DGSR | [C3194597](https://www.lcsc.com/product-detail/C3194597.html) | 1 | 1 | 0 | 6 |
| 3.9 kOhm 1% 0603 | Yageo RC0603FR-073K9L | [C114616](https://www.lcsc.com/product-detail/C114616.html) | 0 | 0 | 2 | 6 |
| 1 kOhm 1% 0603 | Yageo RC0603FR-071KL | [C22548](https://www.lcsc.com/product-detail/C22548.html) | 0 | 0 | 1 | 3 |
| 32 Kbit SOIC-8 | onsemi CAT24C32WI-GT3 | [C81193](https://www.lcsc.com/product-detail/C81193.html) | 0 | 0 | 1 | 3 |
| SC70-6 DCK | TI TPS22919DCKR | [C2149796](https://www.lcsc.com/product-detail/C2149796.html) | 0 | 0 | 1 | 3 |
| **Total** | **11 types** | | **10** | **8** | **13** | **93** |

## Before committing to a run

1. Confirm the exact [NiceRF radio](https://www.nicerf.com/lora-module/lora2021f33-2g4.html) variant, both connector options, mounting gap and thermal arrangement. Check the actual PI socket and standoffs together. Verify cooler, PoE header, flex cable and Qwiic access on both Pi models.
2. Verify EEPROM detection, SPI0 and CE0, and the unused chip-select state. Exercise 5 V alone, 3.3 V alone, warm restart and shutdown. Measure current into unpowered GPIOs and the radio, especially via the NSS pull-up with RF_EN low.
3. Probe SCK and the supply at U2 with the real host. Inspect ringing, inrush, brownout and temperature during sustained TX into a suitable rated load. Plane coverage checks do not model via return inductance or power integrity.

Run `make family-check` from the repository root with KiCad 10, Python, sexpdata and Shapely. Run `python3 panel/dfm.py --replot` with the same KiCad version as the packages for strict file comparison. The [PI ID test](../PI%20-%20Raspberry%20Pi/verification/check_id.py) uses Raspberry Pi’s [eeptools](https://github.com/raspberrypi/utils/tree/master/eeptools) and writes only temporary files.
