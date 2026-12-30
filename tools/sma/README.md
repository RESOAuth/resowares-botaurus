# RESOWares Botaurus v0.1 - shared SMA strip

[Top-down view](Top-down.png) · [Rear view](Underside-upright-bare.png) · [Tab markings](Breakaway-labels.png) · [Three carrier ends](Breakaways.png) · [Dimensions](Strip-dimensions.png) · [Geometry checks](checks.txt)

Each options/SMA project contains the same 40 × 16.5 mm strip. Each strip has one centred M2.5 mounting hole with a 2.75 mm unplated drill, 20.00 mm from either short edge and 8.25 mm from either long edge. The 27.00 mm spacing puts the keyed holes 6.50 mm from the free edge and their respective ends. The R6.50 curves are concentric with those holes. The inner radii are 3.50 mm. Check the actual bulkhead drawing against the keyed opening before ordering.

| Option | Attached PCB | Trimmed carrier | GND row on carrier |
| --- | --- | --- | --- |
| XQ | 40 × 88.50 mm | 40 × 70 mm | 3.25 mm |
| OL | 40 × 154.62 mm | 40 × 136.12 mm | 3.25 mm |
| PI | 83.50 × 56 mm | 65 × 56 mm | 4.60 mm |

The routed slot is [PCBWay’s default 2.00 mm](https://www.pcbway.com/helpcenter/panel_issues/Route_Process_in_panel_file.html). Its [panel guide](https://www.pcbway.com/helpcenter/panel_issues/Instructions_and_methods_for_panel_PCB___FPC_flexible_PCB.html) describes five or six holes per tab as typical. Here each tab uses four 0.55 mm unplated holes at 0.35 mm minimum edge spacing to leave room for the cuttable ground link. Request a fabrication review of the two copper links and delivery with both tabs intact. The 1 mm separation in the comparison image is an idealised break through the drill centres, before dressing the edges.

Two white 0.50 mm lines flank each perforation row on both faces. The lines mark the break area. Cut only the exposed rear copper links before snapping through the holes. The front title identifies the loose strip. The GND labels sit between the pins on the rear of both pieces.

Both tabs are 4.50 mm wide at the waist. Four 0.55 mm unplated drills leave a central 0.85 mm web on each tab. The four copper pours stop before the tabs. Only the two 0.20 mm rear GND links cross them. Confirm this sacrificial copper and delivery with the strips attached with the fabricator before making a panel. The standard boards' manufacturing exports do not include these options.

For the flat option, leave both links intact. Support the strip against antenna loads. Before separation, disconnect power, cut each exposed rear link, support the boards, separate and dress the edges flush. To reattach upright, use two right-angle three-position 2.54 mm headers with the middle pins removed. The four remaining pin positions are 2.22, 7.30, 32.70 and 37.78 mm from one end. The strip holes are 2.54 mm from the trimmed edge. Set the stand-off for the destination board as described in its README. Keep the signal conductor separate from ground and use a coax cable for each RF path.

## Upright with straight pins

Both faces of the strip have four ground-only solder lands extending from the 1.05 mm holes towards the trimmed edge. The outer lands follow the corners. The land centres follow the 5.65 mm SMA feet. Align straight pins with the **holes** on 5.08 mm centres, 2.54 mm either side of the missing middle pin. All lands are for hand soldering, with no paste openings.

**Straight pins** - Trim the strip edge flush. Line up four 0.64 mm square posts with the strip holes and solder them lengthways against the face towards the radio. Pass the tails through the carrier and solder underneath. The model uses 11.1 mm of pin, with 3.5 mm on the strip, 5 mm of clear height, 1.6 mm through the board and 1 mm underneath. Use a jig to hold it square. The strip fouls the XQ and OL radio if seated directly on the carrier. Trial-fit the coax plugs and bends and support the antenna loads independently.

[Fit checks](straight.txt) · [Pad detail](XQ-tab-detail.png) · [XQ mounted](XQ-upright.png)

## Reproduce

The source of the shared profile is PI - Raspberry Pi/options/SMA/strip.py. In a copy of the v0.1 working tree with the three base design folders present, run the PI option's generate.py, then tools/sma/generate.py to replace the two other options. Both scripts replace editable PCB files. Run tools/sma/verify.py after refilling to compare all nine combinations.

Use KiCad CLI 10, Python with sexpdata, Shapely 2, Pillow and CadQuery. Point KICAD10_3DMODEL_DIR at the installed STEP library. From an empty working folder run tools/sma/views.py then tools/sma/compose.py for the KiCad review sheets. Set OUT for a custom image destination. Run the PI option's render.py to regenerate the trimmed STEP and PI illustrations. Run tools/sma/adjust.py and tall.py in sequence in the working folder for the additional nominal hardware checks.

Run `split.py` after `views.py` to reproduce the 1 mm separation study. Run `straight.py` and then `stand_view.py` in that same working directory for the upright XQ views and the optional STEP assembly relative to U2. The open ends of the modelled connector backs indicate where the flexible leads continue. The upright STEP omits silkscreen.
