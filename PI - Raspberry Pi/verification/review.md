# Botaurus-PI v0.1 design review

1 January 2027 · [Board and checksum](geometry.txt) · [Assembly instructions](../assembly/Assembly-notes.txt)

**Proceed with a small prototype run.** Use the [PI stack-up](../docs/routing/Four-layers.png) with L2 carrying power and local ground, and L3 providing the rear signal reference. Keep JP1 closed and JP2 open for 5 V. Confirm the assembly process before ordering. Standby behaviour, radio performance and physical fit remain untested.

## Raspberry Pi 4B and 5

The [current HAT+ specification, sections 2, 3, 5 to 7 and Appendix A](https://datasheets.raspberrypi.com/hat/hat_plus_specification.pdf) supports the Standard class at 0x50. The CAT24C32 is the recommended part. Only the EEPROM and its two 3.9 kΩ pull-ups use the ID bus. R6 pulls TP1 and U1 pin 7 high through 3.9 kΩ. Qwiic uses GPIO2 and GPIO3 separately.

Two [EEPROM test images](check_id.py) generated different UUIDs and round-tripped correctly. The [stock SPI overlay](https://github.com/raspberrypi/linux/blob/rpi-6.12.y/arch/arm/boot/dts/overlays/spi0-1cs-overlay.dts) selects GPIO8 for CE0. It leaves radio control to software. U1 ships blank under the present assembly instructions. Program and read back each unit, then test discovery on both hosts before claiming HAT+ compatibility. The white 3.7 mm [wordmark](https://pip-assets.raspberrypi.com/categories/1215-raspberry-pi-hat/documents/RP-008287-DS-1-hat-plus-wordmark-guidelines.pdf) is within the recommended size range.

The four holes match the 58 × 49 mm pattern on [Pi 4B](https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf) and [Pi 5](https://datasheets.raspberrypi.com/rpi5/raspberry-pi-5-mechanical-drawing.pdf). Keep the 16 mm spacers. The [simplified Pi 5 model](fit.txt) leaves 1.70 mm at the Qwiic cable exit. Dry-fit the actual socket, cooler, PoE pins, flex cables and plug.

## Power sequencing and TX

| Condition | First article check |
|---|---|
| Pi 5 V present, 3.3 V absent | Confirm U3 ON is at or below 0.35 V, RF supply discharges and no GPIO or accessory sustains 3.3 V. Repeat through cold boot, shutdown and restoration in either rail order. |
| Pi awake, radio off | Keep RF_EN high during normal operation until power cycling is proven. R1 still pulls NSS to 3.3 V. An actively driven SPI output can also feed U2 directly. Release SPI and drive NSS, RESET, SCK and MOSI low before removing radio power. Keep BUSY, IRQ and MISO as inputs without pulls. |
| Transmit | Test short bursts into an appropriate 50 Ω RF load. Scope U2 pin 1 and the Pi supply, monitor U3 temperature and check Pi undervoltage status. Repeat under host load with the intended supply and accessories. |

[NiceRF v1.3, pages 5 to 8](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=5) permits CE floating in operation. TP2 is probe access only. Switching VCC does not implement the vendor's CE-low sleep sequence. R1 alone can source up to 0.70 mA into a low NSS node. Actual injection into an unpowered module is unknown.

NiceRF lists under 0.8 A at 868/915 MHz, 0.9 A at 2.4 GHz and 1.2 A at 433 MHz under the specified 5 V tests. The [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf) has a 1.5 A continuous limit. At 1.2 A its typical 89 mΩ implies a 107 mV drop. Keep C3 fitted and C1/C2 empty until measured. C6 charges directly from the Pi. Avoid extended maximum-power transmission because NiceRF warns of PA damage.

## Radio alignment

The 18 pins, seven ground connections, 3.3 V interface and 3.929 mm pitch match [NiceRF pages 6 and 8](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=6) nominally. Confirm both coax outputs are active on the purchased variant. Pads 9 and 10 have no carrier traces.

![Module contacts projected over front copper](radio-contacts.png)

Each 3.30 × 1.60 mm carrier land extends 1.80 mm under the module, matching the nominal contact depth. The outer edge stays 1.50 mm beyond the module. For all 18 contacts the layout check allows 2.00 mm inboard, 0.50 mm beyond the original carrier lands. From this limit, the minimum distance is 0.597 mm to a different-net L1 track, 0.583 mm to a via ring and 0.758 mm to a drill. These figures describe a centred module and the chosen depth allowance. Verify actual alignment on the first board. Keep the ground via tented, inspect the solder mask and centre the module before tacking opposite corners. Confirm both exposed regions fit over the paste-free 15 mm ground opening. Contact and heat transfer depend on the actual gap. [Rebuild this overlay](radio_contacts.py) from the saved PCB.

## PCBWay

| Item | PI design | PCBWay guidance |
|---|---:|---:|
| Minimum routed track / clearance rule | 0.220 / 0.200 mm | 0.127 / 0.1524 mm at 35 µm |
| Via drill / annulus | 0.300 / 0.175 mm | 0.200 / 0.127 mm |
| U3 black mask bridge | 0.198 mm | 0.1143 mm |
| Text stroke / nominal height | 0.15 / 0.85 mm | 0.15 / 0.80 mm |

The [capability table](https://www.pcbway.com/capabilities.html) and [legend guidance](https://www.pcbway.com/helpcenter/design_instruction/How_to_make_my_silkscreen_clear_and_beautiful_on_PCB__.html) support a 6/6 mil order. Check small graphics at CAM review.

J2's anchor lands come within 0.425 mm of the edge. Use the [factory rails and tabs](../../panel/sma/) for the mixed panel. For an individual order, agree separate rails, fiducials and tooling with PCBWay. Retain both SMA tabs and the GND copper on all four layers. Keep J2 clear of tabs. The single PCB has no dedicated fiducials. See [machine assembly](https://www.pcbway.com/helpcenter/pcb_assembly_ordering/What_are_the_requests_on_pcb_for_assembly_by_machine_.html) and [panel guidance](https://www.pcbway.com/helpcenter/design_instruction/PCB_Panelization__Breakaway_Rails__Fiducial_Marks__Tooling_Holes.html).

The [package](../manufacturing/packages/RESOWares_Botaurus_PI_0.1_SMD.zip) includes the [required files](https://www.pcbway.com/assembly-file-requirements.html). Confirm 13 SMT placements and 58 paste apertures. Ask explicitly for the 18 unpopulated U2 lands to be reflowed for pre-tinning. Check level seating before soldering U2. Keep the large ground window and C1/C2 paste-free.

Rechecked KiCad ERC, refilled DRC with schematic parity, [routing geometry](geometry.txt), EEPROM, nominal fit and [packaged Gerbers](../../panel/dfm.py). All passed. No physical samples or supplier approvals were assessed.

## EEPROM write protection

R6 shares the 3.9 kΩ ±1% part fitted at R4 and R5. This departs from the 1 kΩ pull-up in the [HAT+ specification, sections 3.3 and 3.3.1](https://datasheets.raspberrypi.com/hat/hat_plus_specification.pdf#page=7). Review this difference before releasing a board with the HAT+ mark.

At 3.3 V the [CAT24C32 datasheet, tables 3 and 4](https://www.onsemi.com/pdf/datasheet/cat24c32-d.pdf#page=4) specifies a high threshold of 2.31 V and up to 120 µA of pull-down current below that threshold. With R6 at its upper tolerance of 3,939 Ω, the calculated voltage is at least 2.827 V under that load. The margin is 0.517 V at nominal supply. Above the threshold WP draws at most 2 µA. Grounding TP1 draws about 0.85 mA through R6.

Confirm on a prototype with a test image. Ground TP1 and verify a write. Release TP1, confirm WP rises and check that a further write leaves the stored data unchanged. Repeat the protection check after a cold start, before programming the final ID.
