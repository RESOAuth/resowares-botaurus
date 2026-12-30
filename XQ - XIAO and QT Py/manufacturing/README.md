# RESOWares Botaurus-XQ v0.1 fabrication

[Complete PCBWay review package](packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) · [Fabrication drawing](native/Fabrication.pdf) · [Gerbers and Excellon](native/RESOWares_Botaurus_XQ_0.1_PCBWay_Fab_REVIEW.zip) · [Native plots](native/) · [Assembly drawing and 1:1 template](../assembly/native/Assembly.pdf) · [Checks](../verification/)

**Prototype review only.** No boards have been ordered, assembled or tested. Unpack the complete package. Use the inner eleven-file archive for bare-board review. It contains the profile, four copper layers, two masks, two legends and two drill files for plated and non-plated holes. The separate [front stencil plot](native/RESOWares-Botaurus-XQ-F_Paste.gtp) has **50 openings**. The ten placed parts use 32 openings. The remaining 18 match the U2 edge lands. Keep the 13 × 13 mm ground window, JP1 and the reverse free of paste.

Include [Assembly-notes.txt](../assembly/Assembly-notes.txt) with the assembly order. Confirm the assembler will retain, print and reflow all 18 U2 apertures with the radio absent. These are 1:1 rounded rectangles, 3.00 × 1.60 mm each. A bare ENIG PCB order alone will leave the pads untinned. [PCBWay’s assembly process](https://www.pcbway.com/assembly-process.html) describes stencil printing, placement and reflow.

For a later run with U2 populated, keep the same top paste artwork, add the exact radio variant to the assembly BOM and its verified position to the placement list, and replace the pre-tinning instruction. Verify module reflow limits, paste volume and panel registration with the assembler before reusing a physical stencil.

| Item | Specification |
| --- | --- |
| Board | 40 × 88.50 mm supplied, including the 40 × 16.50 mm SMA breakaway and 2.00 mm routed gap. Four layers. |
| Material | FR-4, 1.6 mm nominal, 35 µm outer copper and 18 µm inner copper |
| Finish | ENIG, black mask, white legends, tented vias |
| Order options | 6/6 mil, 1 oz outer and 0.5 oz inner nominal, 0.30 mm minimum drill, routed edge |
| Routing rules | 0.20 mm minimum track and clearance, 0.35 mm minimum copper to edge |
| Plated holes | 46 × 1.05 mm for MCU sockets and outer strips, plus 8 × 1.05 mm for the SMA ground contacts |
| Mounting | 4 × 3.2 mm unplated for M3 on 33 × 58.30 mm centres. The strip has one 2.75 mm unplated M2.5 hole. |
| Breakaway | Two tabs with four 0.55 mm NPTH each. Keep both 0.20 mm rear ground links intact. [Tab detail](../../tools/sma/XQ-tab-detail.png) |
| Small components | U3 VSSOP-10 DGS. R1–R5 in 0603. C1 and C3 in 0805. C2 in 1210. |
| U3 lands | 0.50 mm pitch, 0.27 × 1.45 mm, 0.23 mm between adjacent copper pads |
| Vias | 51 × 0.30 mm drill, 0.65 mm pad. 40 ground, two VBUS, four RF_5V, three 3V3, one P3 and one RESET. |
| Plot coordinates | Millimetres from the lower left of the full attached board on F, USB at the top, Y positive upwards |

Mount centres are at X 3.50 and 36.50 mm, Y 26.70 and 85.00 mm. Keep the [non-plated](native/RESOWares-Botaurus-XQ-NPTH.drl) and [plated](native/RESOWares-Botaurus-XQ-PTH.drl) drill files together with the plots. Confirm finished hole tolerances against the actual pin and socket tails. The breadboard and carrier are expected to meet at the header spacers only, with both modules facing up and all lead ends trimmed short.

## Copper order

| Layer | Plot | Use |
| --- | --- | --- |
| L1 | [F.Cu](native/RESOWares-Botaurus-XQ-F_Cu.gtl) | Components, SPI, I²C and ground fill |
| L2 | [In1.Cu](native/RESOWares-Botaurus-XQ-In1_Cu.g1) | Continuous GND reference with drill clearances and a local JP1 cut keepout |
| L3 | [In2.Cu](native/RESOWares-Botaurus-XQ-In2_Cu.g2) | Isolated RF_5V and 3V3 regions |
| L4 | [B.Cu](native/RESOWares-Botaurus-XQ-B_Cu.gbl) | Rear jumper, parallel 5 V feed, control signals and ground fill |

Use both positive inner plots. The [KiCad job file](native/RESOWares-Botaurus-XQ-job.gbrjob) records nominal 0.18 / 1.114 / 0.18 mm dielectric spacing. Confirm the final build with the fabricator. Keep VBUS isolated from the RF_5V plane except at JP1. The 3.3 V region feeds Qwiic and the expander from U1.

## Silkscreen and placement

The [bare board](../docs/SMA-Overview.png) has no antenna band labels or radio outline. The horizontal VCC label marks the upper left radio pad. A ground via sits between the pad and the lettering. U2 remains the radio reference in the assembly files. J1–J4 have square pin 1 pads and no rear outline or divider. Use the pin names and the assembly drawing for orientation.

[Read the rear](../docs/renders/headers.png) with USB up. The XIAO number sits closest to the socket on each side. The MCU and RADIO columns use `-/-` for JP1, `-R-` for NSS and solid lines for the other eight links. The last two rows show the expander ports. Check the [PCBWay positive text guidance](https://www.pcbway.com/helpcenter/design_instruction/How_to_make_my_silkscreen_clear_and_beautiful_on_PCB__.html) against the final CAM process. The minimum text stroke is 0.15 mm. Measured header legend gaps are 0.153 to 0.246 mm from mask openings or the nominal spacer edge.

The [rear logos](../docs/renders/headers.png) are filled silkscreen polygons. The crossed-out bin sits between the lower M3 holes, above the breakaway.

## U3 and black solder mask

[![Expander routing and mask openings](../docs/routing/U3.png)](../docs/routing/U3.svg)

Specify **6/6 mil** for this four-layer stack. A 6 mil feature is 0.1524 mm. The [Gerber checks](../verification/U3-mm.json) give a minimum L1 trace of 0.220 mm and a minimum copper gap of 0.230 mm around U3. The board rules require at least 0.20 mm for both. [PCBWay’s process table](https://www.pcbway.com/capabilities.html) lists 5/6 mil for 35 µm outer copper. Its [assembly line](https://www.pcbway.com/assembly-capabilities.html) covers the 0.50 mm lead pitch.

The [TI DGS0010A example](https://www.ti.com/lit/ds/symlink/tca9537.pdf#page=34) uses 0.30 mm wide pads. XQ keeps the 1.45 mm length, 4.40 mm row spacing and 0.05 mm corner radius. The narrower 0.27 mm width matches the maximum lead width and allows a 0.23 mm copper gap. Each of the ten paste apertures matches its land. Have assembly engineering review this change and the stencil before the first run.

[PCBWay’s black mask guidance](https://www.pcbway.com/helpcenter/soldermask_issues/Soldermask_bridge.html) calls for at least 0.22 mm between copper pads. The exported openings are 0.372 mm wide, leaving a 0.128 mm (5.04 mil) web. PCBWay lists 4.5 mil for black mask under 2 oz. Ask CAM to preserve individual openings and confirm final dams before releasing the job. The 0.051 mm expansion on each edge is already in the plots.

U3 is centred at X 19.825, Y 63.70 mm in the plot. Pin 1 is at X 18.825, Y 61.500 mm beside the filled triangle. The silkscreen above U3 reads EXP. The line below Qwiic identifies the expander and its fixed I²C address, `TCA9537 0x49`. The [placement CSV](../assembly/native/Placement.csv) uses a +90° rotation. Check the tape orientation before assembly. R1 sits at X 5.50, Y 60.50 mm with a +90° rotation and uses 100 kΩ. R2 through R4 use 4K7. R5 uses the same 100 kΩ as R1. Keep mask between U3 leads and over the traces between the rows. Keep J3.1 plated. Four 0.30 mm vias stitch RF_5V to L3, two beside JP1 and two near C1. Tent both sides and retain the 0.051 mm solder mask expansion at the component pads.

Use the matching placement file and stencil. C1 is centred at X 5.800, Y 56.0856 mm and C2 at X 5.275, Y 59.420 mm. Their positive supply lands align at X 6.750 mm. Both capacitors are non-polar.

## Factory markings

There is a 22 × 4 mm clear legend area on the rear below the table, X 9 to 31 and Y 28.50 to 32.50 mm from the full plot origin. Agree marking placement with the factory. Keep the perforations, links, exposed copper and logos clear. No certification is implied.

## Rear copper jumper

Retain the 0.62 mm copper bridge and common mask opening on B at JP1. Its centre is X 20.00, Y 87.15 mm from the lower left plot origin, 1.35 mm in from the USB edge. It has no drill, paste or purchased component. Avoid CAM edits that separate this intentional connection. Preserve fill keepouts on all four layers. The inner keepouts extend 4.00 mm from the USB edge. The inner edge of the neck has [2.34 mm clearance](../docs/routing/Copper.png) to the continuous 5 V rail. The two adjacent tented VBUS vias are on the MCU side.

The J1 and J2 strip centres are X 8.57 and 31.43 mm. Their first pin is at Y 85.96 mm. J3 and J4 are at X 6.03 and 33.97 mm, starting at Y 52.94 mm. All four count down in 2.54 mm steps. Check the top of each strip and access for soldering before final assembly.

## Radio footprint

U2 is the **39 × 21 mm LoRa2021F33-2G4**, rotated so pin 1 is upper left and the two antenna sockets are at the lower end when looking at F. The 18 rounded lands are 3.00 × 1.60 mm. Centres are 21.00 mm apart across the body and 3.9289 mm apart along each edge. The 3.93 mm nominal pitch, module dimensions and pin numbers come from the [NiceRF V1.3 drawing, pages 6 and 8](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf). Centre spacing was cross-checked against the binary PADS file in the [vendor package](https://www.nicerf.com/upload/20260615/39d79385f95830a548820f001a5b7406.zip).

Before fabrication, match the ordered module to the 1:1 print and confirm two points with the supplier.

- **RF ports.** The design uses the two sockets depicted on the [module](https://www.nicerf.com/lora-module/lora2021f33-2g4.html). Verify that both are fitted and electrically selected for the chosen SKU. Pads 9 and 10 are isolated solder lands. There are no carrier RF traces or antenna headers. An edge-feed-only module requires a different PCB.
- **Underside metal.** U2 has a 13 × 13 mm front mask opening centred at (20, 35.50) mm from the lower-left plot origin. Leave it free of paste and solder. Both nominal F.Fab areas fit inside it. Confirm the underside is ground on the exact module and check the physical gap before fitting any insulating thermal interface. The opening alone does not establish thermal contact.

[Placement.csv](../assembly/native/Placement.csv) contains KiCad footprint origins. The ten fitted SMT parts are U3, J5, C1–C3 and R1–R5. J5 is centred at X 3.20, Y 74.50 mm, rotated −90° and opens left. U2 is centred at X 20.00, Y 40.37 mm. Hand solder U2 with pin 1 at the upper left. The sockets and headers are through-hole parts.
