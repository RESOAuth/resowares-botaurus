# RESOWares Botaurus-XQ v0.1 fabrication

[Complete PCBWay review package](packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) · [Fabrication drawing](native/Fabrication.pdf) · [Gerbers and Excellon](native/RESOWares_Botaurus_XQ_0.1_PCBWay_Fab_REVIEW.zip) · [Native plots](native/) · [Assembly drawing and 1:1 template](../assembly/native/Assembly.pdf) · [Checks](../verification/)

**Prototype review only.** No boards have been ordered, assembled or tested. Unpack the complete package. Use the inner eleven-file archive for bare-board review. It contains the profile, four copper layers, two masks, two legends and two drill files for plated and non-plated holes. The separate [front stencil plot](native/RESOWares-Botaurus-XQ-F_Paste.gtp) has **50 openings**. The ten placed parts use 32 openings. The remaining 18 match the U2 edge lands. Keep the 15 × 15 mm ground window, JP1 and the reverse free of paste.

Include [Assembly-notes.txt](../assembly/Assembly-notes.txt) with the assembly order. Confirm the assembler will retain, print and reflow all 18 U2 apertures with the radio absent. These are 1:1 rounded rectangles, 3.00 × 1.60 mm each. A bare ENIG PCB order alone will leave the pads untinned. [PCBWay’s assembly process](https://www.pcbway.com/assembly-process.html) describes stencil printing, placement and reflow.

For a later run with U2 populated, keep the same top paste artwork, add the exact radio variant to the assembly BOM and its verified position to the placement list, and replace the pre-tinning instruction. Verify module reflow limits, paste volume and panel registration with the assembler before reusing a physical stencil.

| Item | Specification |
| --- | --- |
| Board | 40 × 88.50 mm supplied, including the 40 × 16.50 mm SMA breakaway and 2.00 mm routed gap. Four layers. |
| Material | FR-4, 1.6 mm nominal, 1 oz (35 µm nominal) on all four layers |
| Finish | ENIG, black mask, white legends, tented vias |
| Order options | 6/6 mil, 1 oz outer and 1 oz inner, 0.30 mm minimum drill, routed edge |
| Routing rules | 0.20 mm minimum track and clearance, 0.35 mm minimum copper to edge |
| Plated holes | 46 × 1.05 mm for MCU sockets and outer strips, plus 8 × 1.05 mm for the SMA ground contacts |
| Mounting | 4 × 3.3 mm unplated for M3 on 33 × 58.30 mm centres. The strip has one 3.3 mm unplated M3 hole. |
| MCU pads | Keep all 14 paired U1 and J1/J2 pads open across their full length on the front mask. Each 4.06 × 1.70 mm copper extension reaches the centre of its outer hole. Keep the rear openings separate. No paste on U1, J1 or J2. |
| Battery access | Route the 5.50 × 5.50 mm window with 0.75 mm corner radii between the U1 rows. |
| Breakaway | Two tabs with four 0.55 mm NPTH each. Retain GND on all four layers across each tab. [Tab detail](../../tools/sma/XQ-tab-detail.png) |
| Small components | U3 VSSOP-10 DGS. R1–R5 in 0603. C4 and C5 in 0805. C3 in 1210. Leave C1 and C2 empty. |
| U3 lands | 0.50 mm pitch, 0.27 × 1.45 mm, 0.23 mm between adjacent copper pads |
| Vias | 57 × 0.30 mm drill, 0.65 mm pad. 40 ground, four VBUS, eight RF_VCC, three 3V3, one P3 and one RESET. |
| Plot coordinates | Millimetres from the lower left of the full attached board on F, USB at the top, Y positive upwards |

Mount centres are at X 3.50 and 36.50 mm, Y 26.70 and 85.00 mm. Keep the [non-plated](native/RESOWares-Botaurus-XQ-NPTH.drl) and [plated](native/RESOWares-Botaurus-XQ-PTH.drl) drill files together with the plots. Confirm finished hole tolerances against the actual pin and socket tails. The breadboard and carrier are expected to meet at the header spacers only, with both modules facing up and all lead ends trimmed short.

## PCBWay prototype review

**Use the 6/6 mil option.** The [export checks](../verification/) cover the complete attached XQ. These are nominal file measurements, pending PCBWay CAM review and a physical build.

| Feature | XQ v0.1 | PCBWay guidance |
| --- | --- | --- |
| Minimum track / clearance | 0.22 / 0.20 mm (8.66 / 7.87 mil). The Qwiic feed is 0.44 mm with 0.20 mm each side. | [35 µm copper](https://www.pcbway.com/capabilities.html) lists 5/6 mil outer and 4/5 mil inner. |
| Routed copper setback | 0.35 mm nominal or greater | [CNC milling](https://www.pcbway.com/capabilities.html) lists 0.25 mm. |
| Via / header annular ring | 0.175 / 0.325 mm minimum. Via drills are 0.60 mm apart edge to edge at the closest pair. | [35 µm outer copper](https://www.pcbway.com/capabilities.html) lists 5 / 10 mil rings and 11 mil via drill spacing. |
| U3 black mask | 0.230 mm land gap. The narrowest front mask web is 0.128 mm, leaving 0.014 mm nominal margin above 4.5 mil. | [IC pad spacing](https://www.pcbway.com/helpcenter/soldermask_issues/Soldermask_bridge.html) of 0.22 mm and [black mask web](https://www.pcbway.com/capabilities.html) of 4.5 mil. Confirm separate openings. |
| White legend | Minimum text height 0.80 mm and stroke 0.15 mm. The front and rear ink clear the mask openings by approximately 0.160 and 0.158 mm respectively. | [Positive text](https://www.pcbway.com/helpcenter/design_instruction/How_to_make_my_silkscreen_clear_and_beautiful_on_PCB__.html) meets the minimum. Check the smallest markings and the filled logos on the first article. |

### Assembly panel and retained strip

Ask PCBWay to panelise the complete 40 × 88.50 mm outline for SMT. The [assembly FAQ](https://www.pcbway.com/assembly-faq.html) calls for panelisation below 50 × 100 mm and breakaway rails along both long edges. Add fiducials and tooling holes to the temporary panel. Keep the left-hand Qwiic opening clear. Remove only the factory tabs and rails before delivery.

Keep both product tabs and all four ground connections per tab intact. The 2.00 mm routing gap follows the [tab-route standard](https://www.pcbway.com/helpcenter/design_instruction/What_is_your_factory_s_standard_of_panel_by_tab_route_.html). Each tab has four 0.55 mm NPTHs at 0.35 mm minimum edge spacing, with a 0.85 mm central web for the 0.23 mm ground connections. The [panel guide](https://www.pcbway.com/pcb_prototype/Panel_Requirements_for_Assembly.html) usually shows five or six holes per factory tab. Confirm these custom four-hole joins, the 0.31 mm ground-to-drill gap and the U2 pre-tinning instructions with CAM. Check snap force on a sample.

## Copper order

| Layer | Plot | Use |
| --- | --- | --- |
| L1 | [F.Cu](native/RESOWares-Botaurus-XQ-F_Cu.gtl) | Components, SPI, I²C, short MCU and radio feeds and ground fill |
| L2 | [In1.Cu](native/RESOWares-Botaurus-XQ-In1_Cu.g1) | Continuous GND reference with drill clearances and a local JP1 cut keepout |
| L3 | [In2.Cu](native/RESOWares-Botaurus-XQ-In2_Cu.g2) | Separate RF_VCC and 3V3 regions with clearance around U1.14 and the VBUS vias |
| L4 | [B.Cu](native/RESOWares-Botaurus-XQ-B_Cu.gbl) | SCK, NSS, BUSY, P3, RESET, rear jumper, MCU feed and ground fill |

Use both positive inner plots. The [KiCad job file](native/RESOWares-Botaurus-XQ-job.gbrjob) records nominal 0.18 / 1.08 / 0.18 mm dielectric spacing. These are CAD dimensions for a nominal 1.60 mm board. Use PCBWay’s standard four-layer construction. Keep VBUS isolated from the RF_VCC plane except at JP1. The 3.3 V region feeds Qwiic and the expander from U1.

## Silkscreen and placement

The [bare board](../docs/SMA-Overview.png) has no antenna band labels or radio outline. With USB at the top, the upper left radio pad is VCC. MCU and radio pin labels are on the rear only. U2 remains the radio reference in the assembly files. J1–J4 have square pin 1 pads and no rear outline or divider. Use the pin names and the assembly drawing for orientation.

[Read the rear](../docs/renders/headers.png) with USB up. The XIAO number sits closest to the socket on each side. The MCU and RADIO columns use `-/-` for the jumper feed, `-R-` for NSS and solid lines for the other eight links. The last two rows show the expander ports. Check the [PCBWay positive text guidance](https://www.pcbway.com/helpcenter/design_instruction/How_to_make_my_silkscreen_clear_and_beautiful_on_PCB__.html) against the final CAM process. The minimum text stroke is 0.15 mm. Measured header legend gaps are 0.153 to 0.246 mm from mask openings or the nominal spacer edge.

The [front OSHW gear](../docs/renders/bare-modules.png) sits above the lion. The [crossed-out bin](../docs/renders/headers.png) sits to the right of the rear title. Both are filled silkscreen polygons.

## U3 and black solder mask

[![Expander routing and mask openings](../docs/routing/U3.png)](../docs/routing/U3.svg)

Specify **6/6 mil** for this four-layer stack. A 6 mil feature is 0.1524 mm. The [Gerber checks](../verification/U3-mm.json) give a minimum L1 trace of 0.220 mm and a 0.230 mm clearance at the U3 lands. The board rules require at least 0.20 mm for both. [PCBWay’s process table](https://www.pcbway.com/capabilities.html) lists 5/6 mil for 35 µm outer copper. Its [assembly line](https://www.pcbway.com/assembly-capabilities.html) covers the 0.50 mm lead pitch.

The [TI DGS0010A example](https://www.ti.com/lit/ds/symlink/tca9537.pdf#page=34) uses 0.30 mm wide pads. XQ keeps the 1.45 mm length, 4.40 mm row spacing and 0.05 mm corner radius. The narrower 0.27 mm width matches the maximum lead width and allows a 0.23 mm copper gap. Each of the ten paste apertures matches its land. Have assembly engineering review this change and the stencil before the first run.

[PCBWay’s black mask guidance](https://www.pcbway.com/helpcenter/soldermask_issues/Soldermask_bridge.html) calls for at least 0.22 mm between copper pads. The exported openings are 0.372 mm wide, leaving a 0.128 mm (5.04 mil) web. PCBWay lists 4.5 mil for black mask under 2 oz. Ask CAM to preserve individual openings and confirm final dams before releasing the job. The 0.051 mm expansion on each edge is already in the plots.

U3 is centred at X 19.825, Y 63.70 mm in the plot. Pin 1 is at X 18.825, Y 61.500 mm beside the filled triangle. The silkscreen above U3 reads EXP. The rear table identifies the expander and its fixed I²C address, `EXP TCA9537 0x49`. The [placement CSV](../assembly/native/Placement.csv) uses a +90° rotation. Check the tape orientation before assembly. R1 sits at X 5.50, Y 80.00 mm with a +90° rotation and uses 100 kΩ. R2 through R4 use 4K7. R5 uses the same 100 kΩ as R1. Keep mask between U3 leads and over the traces between the rows. Keep J3.1 plated. Eight 0.30 mm vias stitch RF_VCC to L3. Four are beside JP1 and four are in a row on 0.90 mm centres between C4 and U2 pin 1. Tent both sides and retain the 0.051 mm solder mask expansion at the component pads.

Use the matching placement file and stencil. C3 is centred at X 4.555, Y 56.6856 mm and C4 at X 8.000, Y 59.5356 mm, rotated +90°. The 100 nF capacitor sits to the right of C2, with its 5 V pad facing the row of vias. C1 and C2 have exposed lands for optional hand soldering and no stencil openings.

## Factory markings

There is a 24 × 10 mm area free of silkscreen for factory or UL information on the rear below the table, X 8 to 32 and Y 20.50 to 30.50 mm from the full plot origin. Agree marking placement with the factory. Keep the perforations, links, exposed copper and logos clear. No certification is implied.

## Rear copper jumper

Retain the 1.10 mm JP1 copper bridge and its 1.30 mm mask window at X 20.00, Y 86.70 mm. Preserve the 0.74 mm open gap of JP2 at X 20.00, Y 82.08 mm. Both links are on the rear and require no paste or parts. Preserve the copper keepouts below the cut. The MCU feed uses matched L3 and L4 pours with four vias. Four more vias connect the radio side to L3.

The J1 and J2 strip centres are X 8.57 and 31.43 mm. Their first pin is at Y 85.96 mm. J3 and J4 are at X 6.03 and 33.97 mm, starting at Y 52.94 mm. All four count down in 2.54 mm steps. Check the top of each strip and access for soldering before final assembly.

## Radio footprint

U2 is the **39 × 21 mm LoRa2021F33-2G4**, rotated so pin 1 is upper left and the two antenna sockets are at the lower end when looking at F. The 18 rounded lands are 3.00 × 1.60 mm. Centres are 21.00 mm apart across the body and 3.9289 mm apart along each edge. The 3.93 mm nominal pitch, module dimensions and pin numbers come from the [NiceRF V1.3 drawing, pages 6 and 8](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf). Centre spacing was cross-checked against the binary PADS file in the [vendor package](https://www.nicerf.com/upload/20260615/39d79385f95830a548820f001a5b7406.zip).

Before fabrication, match the ordered module to the 1:1 print and confirm two points with the supplier.

- **RF ports.** The design uses the two sockets depicted on the [module](https://www.nicerf.com/lora-module/lora2021f33-2g4.html). Verify that both are fitted and electrically selected for the chosen SKU. Pads 9 and 10 are isolated solder lands. There are no carrier RF traces or antenna headers. An edge-feed-only module requires a different PCB.
- **Underside metal.** U2 has a 15 × 15 mm front mask opening centred at (19.85, 34.45) mm from the lower-left plot origin. Leave it free of paste and solder. Both nominal F.Fab areas fit inside it. Confirm the underside is ground on the exact module and check the physical gap before fitting any insulating thermal interface. The opening alone does not establish thermal contact.

[Placement.csv](../assembly/native/Placement.csv) contains KiCad footprint origins. The ten fitted SMT parts are U3, J5, C3–C5 and R1–R5. J5 is centred at X 3.20, Y 74.50 mm, rotated −90° and opens left. U2 is centred at X 20.00, Y 40.37 mm. Hand solder U2 with pin 1 at the upper left. The sockets and headers are through-hole parts.
