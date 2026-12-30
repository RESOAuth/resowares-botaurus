# Botaurus-PI v0.1 - SMA mounting options

[Editable PCB](RESOWares-Botaurus-PI.kicad_pcb) · [Board views](PI-SMA-board.png) · [Trimmed strip STEP](SMA-strip-trimmed.step) · [Fit and copper checks](checks.txt) · [DRC](drc.rpt) · [ERC](erc.rpt)

![Three mounting options, each without and with antennas](Snap-assembly.png)

The four carrier holes and all connector lands are ground only. There is **no centre signal pad, centre hole or on-board antenna feed** at either position. Keep the RF centre conductor insulated from the shell and board ground. Both ports require separate, correctly terminated coax to the NiceRF module before use. The renders show mechanical placement and omit the flexible coax.

## Assembly choices

- **Edge mount** - Remove the strip and dress the cut edge flush. Solder a suitable 1.6 mm straddle jack by its outer legs on both faces. Its centre pin sits over a 5.70 × 2.40 mm clearance in the front copper. Plan a separate microcoax connection to the centre pin and shell. Check for shorts and strain relief before connecting the radio.
- **Flat strip** - Leave both ground links intact. Fit the bulkheads with the SMA sockets facing up. Support the perforated strip when tightening and brace it before applying antenna loads. Allow for the cable bend under the assembly.
- **Upright strip** - Separate and trim the two parts. Use two right-angle 1 × 3 headers with the middle pins removed. Put the short legs through the carrier. Align the strip on the long legs, leaving about 0.6 mm between the dressed carrier edge and strip. Square it, solder all four pins at both ends and trim. Fit the bulkheads with the sockets facing outwards.
- **Straight pins** - Trim the strip edge flush. Line up four 0.64 mm square posts with the strip holes and solder them lengthways against the face towards the radio. Pass the tails through the carrier and solder underneath. The model uses 11.1 mm of pin, with 3.5 mm on the strip, 5 mm of clear height, 1.6 mm through the board and 1 mm underneath. Use a jig to hold it square. The strip fouls the XQ and OL radio if seated directly on the carrier. Trial-fit the coax plugs and bends and support the antenna loads independently.
- **Omitted** - Remove the strip and leave the lands empty for enclosure-mounted antennas.

To separate, disconnect power and remove the carrier from the Pi. Cut the small gold link on the **rear** of each tab before breaking the perforations. Support both pieces and trim each remnant flush without cutting into the plated lands. Inspect for loose copper. Verify continuity from the fitted SMA shells to GND.

![Mirrored end holes and the rear ground link](Snap-detail.png)

## Prototype dimensions

Each strip has one centred M2.5 mounting hole with a 2.75 mm unplated drill, 20.00 mm from either short edge and 8.25 mm from either long edge. The attached board uses a 2.00 mm routed slot.

Both faces of the strip have four ground-only solder lands extending from the 1.05 mm holes towards the trimmed edge. The outer lands follow the corners. The land centres follow the 5.65 mm SMA feet. Align straight pins with the **holes** on 5.08 mm centres, 2.54 mm either side of the missing middle pin. All lands are for hand soldering, with no paste openings.

The 40 × 16.5 mm strip also fits the Botaurus-XQ and Botaurus-OL SMA variants. The extended 83.50 × 56 mm option needs its own panel and enclosure checks. The 65 × 56 mm standard PI, XQ and OL designs and their manufacturing files remain separate. The extended option omits the HAT+ mark.

Each pair of finished 1.05 mm holes is on 5.08 mm centres. The carrier holes sit 4.60 mm inboard. They shift inwards by 0.285 mm each relative to the 5.65 mm ground land pitch, which leaves the two rounded ends mirrored. The strip holes remain 2.54 mm from its trimmed edge. The 1.35 × 4.20 mm ground lands on both carrier faces start 0.40 mm from the dressed edge. The exposed surfaces are for hand soldering and have no paste apertures.

The [MLD 1.6 mm jack drawing](https://atta.szlcsc.com/upload/public/pdf/source/20251114/903D1A6C853BA569AEB133F4D97C170B.pdf) informs the illustrative jack geometry. Its nominal 4 mm legs end 0.075 mm before the nearest drill edge. Allow for manufacturing tolerances and try a sample before buying in quantity. The alternative Samtec SMA-J-P-H-ST-EM1 STEP model in KiCad puts its centre contact 0.135 mm below the nominal front surface at the library datum. Do not assume it fits this board.

The strip has D-shaped holes on 27.00 mm centres with a 6.50 mm diameter and 6.00 mm across the flat, based on the [Linx CSI-SGFB drawing](https://media.digikey.com/pdf/Data%20Sheets/Linx%20Technologies%20PDFs/CSI-SGFB-ccc-UFFR-p_RevB_18-Aug-17.pdf). The front and rear 10.44 mm exposed ground rings take a nominal 10.2 mm washer.

The two hole centres are 6.50 mm from the free edge and their respective short edges. Their flats prevent matching keyed barrels from turning. The outer radii are concentric with the holes. The two inner radii are 3.50 mm.

Each tab has four unplated 0.55 mm drills with a 0.35 mm minimum gap and a central 0.85 mm web. The 0.20 mm rear link clears the closest drill by 0.325 mm. All pours stop before the tab. Confirm the [tab process with PCBWay](https://www.pcbway.com/helpcenter/panel_issues/There_is_no_stamp_holes_on_tab_routing.html), particularly the sacrificial copper, exposed cut points and requirement to supply both tabs intact.

## Render and test scope

The three views use the same generic black SMA whips, 108 mm for 868 MHz and 70 mm for 2.4 GHz when extended. They show a simplified Pi 5, nominal 16 mm spacing, illustrative jack and header geometry and straight rear stems of 17 mm on the bulkheads. No RF performance is implied. Check actual cables, contacts, strength, case clearance, Pi wireless performance and antenna loading on hardware.

[Edge mount](edge-antennas.png) · [Flat strip](flat-antennas.png) · [Upright strip](up-antennas.png)

## Rebuild

Open the KiCad 10 project here with the stock PI design folder in place. The optional contacts are board-only mechanical features, excluded from the BOM and placement files.

- Run `python3 generate.py` with sexpdata to replace the option with a fresh derivative of the stock board. This overwrites manual changes in the option. It refills copper and runs KiCad DRC with schematic parity.
- Run `python3 verify.py` with sexpdata and Shapely 2 to check the saved copper, drill clearances and link windows.
- Run `python3 render.py` with CadQuery, sexpdata, Shapely, Pillow, Arial or DejaVu Sans and the KiCad CLI and 3D library to rebuild the review images, STEP and measurements.

[Shared profile, assembly notes and checks](../../../tools/sma/README.md)
