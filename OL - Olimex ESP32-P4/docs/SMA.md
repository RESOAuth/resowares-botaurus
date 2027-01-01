# Botaurus-OL v0.1 - SMA breakaway

[KiCad project](../design/RESOWares-Botaurus-OL.kicad_pro) · [PCB](../design/RESOWares-Botaurus-OL.kicad_pcb) · [Geometry](../verification/sma.txt) · [DRC](../verification/drc.rpt) · [ERC](../verification/erc.rpt)

The complete PCB is 40 × 154.62 mm. The carrier measures 40 × 136.12 mm after dressing the edge. The two radio-end M3 hole centres sit 8.20 mm from the end, 3.50 mm from the sides and 4.95 mm inboard of the GND row. The 39 mm radio body ends 2.37 mm from the board edge. The closest gap from the added GND copper to either isolated antenna pad is 1.35 mm. The rear bin sits between the mounts. The radio courtyard follows the module body beyond its last pads. Its copper, mask and paste geometry is unchanged.

The two double-sided contacts per port are **ground only**. The centre lane is clear of front copper. There is no centre pad, centre hole or RF trace. Use separate coax to the module for each antenna. Keep the centre conductor insulated from GND.

## Breakaway

Each strip has one centred M3 mounting hole with a 3.3 mm unplated drill, 20.00 mm from either short edge and 8.25 mm from either long edge. The attached board uses a 2.00 mm routed slot.

Both faces of the strip have four ground-only solder lands extending from the 1.05 mm holes towards the trimmed edge. The outer lands follow the corners. The land centres follow the 5.65 mm SMA feet. Align straight pins with the **holes** on 5.08 mm centres, 2.54 mm either side of the missing middle pin. All lands are for hand soldering, with no paste openings.

The as-supplied PCB is 40 × 154.62 mm. The carrier dimensions above apply after trimming. The 40 × 16.5 mm strip interchanges with both other v0.1 carriers. Its 6.50 mm D-cut holes have a 6.00 mm flat-to-arc dimension and accept matching keyed SMA bulkheads. The centres are 27.00 mm apart, 6.50 mm from the free edge and the adjacent ends.

GND crosses each tab on all four layers through the central web. The 0.23 mm connections ground both washer seats and clear the nearest drill by 0.31 mm. Support the strip when tightening the bulkheads. A rear cut alone leaves the strip grounded. Disconnect power, support both pieces, trim through the two perforation rows and dress both edges flush. Check for torn copper and confirm shell-to-ground continuity after mounting.

## Choose one fitting

- **Flat strip** - Leave both tabs intact, support the strip and allow for coax clearance underneath.

- **Right-angle headers** - Use the trimmed 40 × 16.5 mm strip and two 1 × 3 right-angle headers with their middle pins removed. The outer holes are 5.08 mm apart on a 2.54 mm grid. The four 1.05 mm finished holes sit 3.25 mm from the carrier end. The two group centres are 30.48 mm apart.
- **Straight pins** - Trim the strip edge flush. Line up four 0.64 mm square posts with the strip holes and solder them lengthways against the face towards the radio. Pass the tails through the carrier and solder underneath. The model uses 11.1 mm of pin, with 3.5 mm on the strip, 5 mm of clear height, 1.6 mm through the board and 1 mm underneath. Use a jig to hold it square. The strip fouls the XQ and OL radio if seated directly on the carrier. Trial-fit the coax plugs and bends and support the antenna loads independently.
- **Edge jacks** - Use the outer lands for the ground legs of suitable 1.6 mm straddle jacks. Check the centre pin and provide a separate coax connection with strain relief. Nominal 4 mm jack feet span the plated ground holes. Trial-fit the actual jack and hand-solder a sample before committing to this connector.

## Mechanical check

The upright trial leaves a 2.60 mm gap from the carrier edge to the near face of the strip. With 1.50 mm from the header drill centre to the moulding, a 2.54 mm moulding and 1 mm pin protrusion, allow 4.41 mm of exposed horizontal pin beyond the moulding. Check the actual right-angle header before trimming. The nominal 17 mm straight backs of the bulkheads clear the standard downward-facing 1 × 8 breakout header models by 5.99 mm. With optional tall, upward-facing 1 × 8 headers, the 17 mm straight stems clash at this gap. A 4.15 mm gap gives 0.32 mm nominal clearance and requires 5.96 mm of pin beyond the moulding. Alternatively, use shorter backs. Flexible cable bends and manufacturing tolerances still need a physical fit check.

The [v0.1 review package](../manufacturing/packages/) includes the breakaway. Leave the strip attached during factory separation.

[Shared profile, assembly notes and checks](../../tools/sma/README.md)
