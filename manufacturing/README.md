# RESOWares Botaurus v0.1 fabrication

[Complete PCBWay review package](packages/RESOWares_Botaurus_0.1_SMD.zip) · [Fabrication drawing](native/Fabrication.pdf) · [Gerbers and Excellon](native/RESOWares_Botaurus_0.1_PCBWay_Fab_REVIEW.zip) · [Native plots](native/) · [Assembly drawing and 1:1 template](../assembly/native/Assembly.pdf) · [Checks](../verification/)

**Prototype review only.** No boards have been ordered, assembled or tested. Unpack the complete package. Use the inner nine-file archive for bare-board review. It contains the profile, two copper layers, two masks, two legends and two drill files for plated and non-plated holes. The separate [front stencil plot](native/RESOWares-Botaurus-F_Paste.gtp) has 44 openings for U2, U3, J5 with its retention tabs, C1–C3 and R1–R3. No paste is needed on the reverse.

| Item | Specification |
| --- | --- |
| Board | 40 × 69 mm, R3.50 corners, two layers |
| Material | FR-4, 1.6 mm nominal, 35 µm copper per side |
| Finish | ENIG, black mask, white legends, tented vias |
| Order options | 6/6 mil, 1 oz, 0.30 mm minimum drill, routed edge |
| Routing rules | 0.20 mm minimum track and clearance, 0.35 mm minimum copper to edge |
| Header holes | 46 × 1.05 mm for MCU sockets and outer strips |
| Mounting | 4 × 3.2 mm unplated for M3, 33 × 62 mm centres, 6.5 mm copper clearance diameter |
| Small components | U3 VSSOP-8 DGK. C1, C3 and R1–R3 in 0805. C2 in 1210. |
| U3 lands | 0.65 mm pitch, 0.40 × 1.625 mm, 0.25 mm between adjacent copper pads |
| Vias | 46 × 0.30 mm drill, 0.65 mm pad. 40 ground, two VBUS, two RF_5V, one P3 and one RESET. |
| Plot coordinates | Millimetres from the lower left on F, USB at the top, Y positive upwards |

Mount centres are at X 3.50 and 36.50 mm, Y 3.50 and 65.50 mm. Keep the [non-plated](native/RESOWares-Botaurus-NPTH.drl) and [plated](native/RESOWares-Botaurus-PTH.drl) drill files together with the plots. Confirm finished hole tolerances against the actual pin and socket tails. The breadboard and carrier are expected to meet at the header spacers only, with both modules facing up and all lead ends trimmed short.

## Silkscreen and placement

The [bare board](../docs/renders/bare-pcb.png) has no antenna band labels or radio outline. The horizontal VCC label marks the upper left radio pad. A ground via sits between the pad and the lettering. U2 remains the radio reference in the assembly files. J1–J4 have square pin 1 pads and no rear outline or divider. Use the pin names and the assembly drawing for orientation.

[Read the rear](../docs/renders/headers.png) with USB up. The XIAO number sits closest to the socket on each side. The MCU and RADIO columns use `-/-` for JP1, `-R-` for NSS and solid lines for the other eight links. The last two rows show the expander ports. Check the [PCBWay positive text guidance](https://www.pcbway.com/helpcenter/design_instruction/How_to_make_my_silkscreen_clear_and_beautiful_on_PCB__.html) against the final CAM process. The minimum text stroke is 0.15 mm. Measured header legend gaps are 0.153 to 0.246 mm from mask openings or the nominal spacer edge.

The [rear logos](../docs/renders/headers.png) are filled silkscreen polygons. The RESOAuth mark measures 5.47 × 7.02 mm and the open hardware gear measures 7.85 × 7.02 mm. The 5.24 × 6.50 mm WEEE mark is centred above the rear lower-right M3 hole. Its base sits 3.90 mm from the hole centre, outside the 24 × 12 mm factory marking area. The fine tips and openings in the lion are smaller than some text strokes. Inspect the rear legend proof at actual size for merging or missing detail.

U3 is centred at X 20.575, Y 44.20 mm in the plot. Pin 1 is at X 19.60, Y 42.0875 mm beside the filled triangle. The silkscreen above U3 reads EXP. The [placement CSV](../assembly/native/Placement.csv) uses a +90° rotation. Check the tape orientation before assembly. R1 sits at X 5.50, Y 60.50 mm with a +90° rotation and uses 100 kΩ. R2 and R3 are the two front 4K7 positions. Keep mask between U3 leads and over the traces between the rows. Keep J3.1 plated. Two additional 0.30 mm vias connect RF_5V between the layers, above and below C1. Tent both sides and retain the 0.051 mm solder mask expansion at the component pads. The nominal mask web at U3 is 0.148 mm.

Use the matching placement file and stencil. C1 is centred at X 5.800, Y 36.5856 mm and C2 at X 5.275, Y 39.920 mm. Their positive supply lands align at X 6.750 mm. Both capacitors are non-polar.

## Factory markings

Use the blank 24 × 12 mm area on B below the table. In Gerber coordinates from the lower left this spans X 8–32 mm and Y 1–13 mm. The area is free of silkscreen and includes tented ground vias. Check the marking position against drill and mask data with the fabricator. The artwork includes no UL mark or certification number.

## Rear copper jumper

Retain the 0.62 mm copper bridge and common mask opening on B at JP1. Its centre is X 20.00, Y 67.65 mm from the lower left plot origin, 1.35 mm in from the USB edge. It has no drill, paste or purchased component. Avoid CAM edits that separate this intentional connection. Preserve the fill keepout on both faces. The inner edge of the neck has [2.34 mm clearance](../docs/routing/Botaurus-Layout.png) to the continuous 5 V rail. The two adjacent tented VBUS vias are on the MCU side.

The J1 and J2 strip centres are X 8.57 and 31.43 mm. Their first pin is at Y 66.46 mm. J3 and J4 are at X 6.03 and 33.97 mm, starting at Y 33.44 mm. All four count down in 2.54 mm steps. Check the top of each strip and access for soldering before final assembly.

## Radio footprint

U2 is the **39 × 21 mm LoRa2021F33-2G4**, rotated so pin 1 is upper left and the two antenna sockets are at the lower end when looking at F. The 18 rounded lands are 3.00 × 1.60 mm. Centres are 21.00 mm apart across the body and 3.9289 mm apart along each edge. The 3.93 mm nominal pitch, module dimensions and pin numbers come from the [NiceRF V1.3 drawing, pages 6 and 8](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf). Centre spacing was cross-checked against the binary PADS file in the [vendor package](https://www.nicerf.com/upload/20260615/39d79385f95830a548820f001a5b7406.zip).

Before fabrication, match the ordered module to the 1:1 print and confirm two points with the supplier.

- **RF ports.** The design uses the two sockets depicted on the [module](https://www.nicerf.com/lora-module/lora2021f33-2g4.html). Verify that both are fitted and electrically selected for the chosen SKU. Pads 9 and 10 are isolated solder lands. There are no carrier RF traces or antenna headers. An edge-feed-only module requires a different PCB.
- **Underside metal.** The two exposed regions in the underside drawing are shown on F.Fab. They have no pin numbers in the pin table and are left over intact solder mask without paste openings. Confirm whether this mounting and heat dissipation are acceptable for the selected power and duty cycle. If the supplier requires soldered thermal lands, revise the footprint before ordering.

[Placement.csv](../assembly/native/Placement.csv) contains KiCad footprint origins. The nine fitted SMT parts are U2, U3, J5, C1–C3 and R1–R3. J5 is centred at X 3.20, Y 55.00 mm, rotated −90° and opens left. U2 is centred at X 20.00, Y 20.87 mm. The orientation of the local footprint defines zero degrees. Check pin 1 against the assembly drawing before choosing feeder rotation. The remaining parts are hand-fitted.
