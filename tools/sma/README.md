# RESOWares Botaurus v0.1 - shared SMA strip

[Four-layer comparison](Copper-family.png) · [Zoomable SVG](Copper-family.svg) · [Top-down view](Top-down.png) · [Rear view](Underside-upright-bare.png) · [Tab markings](Breakaway-labels.png) · [Three carrier ends](Breakaways.png) · [Dimensions](Strip-dimensions.png) · [Geometry checks](checks.txt)

XQ and OL use 3.3 mm unplated M3 holes with 1.85 mm copper clearance. XQ has four. OL has six, including four on the [Olimex DevKit pattern](https://github.com/OLIMEX/ESP32-P4-DevKit/tree/master/HARDWARE). PI follows the [HAT drawing](https://github.com/raspberrypi/hats/blob/master/hat-board-mechanical.pdf) with four 2.75 mm unplated M2.5 holes on 58 × 49 mm centres and a 6.24 mm solder mask opening on each face.

Every Botaurus v0.1 board includes the same 40 × 16.5 mm strip. Each strip has one centred M3 mounting hole with a 3.3 mm unplated drill, 20.00 mm from either short edge and 8.25 mm from either long edge. The 27.00 mm spacing puts the keyed holes 6.50 mm from the free edge and their respective ends. The R6.50 curves are concentric with those holes. The inner radii are 3.50 mm. Check the actual bulkhead drawing against the keyed opening before ordering.

| Model | Attached PCB | Trimmed carrier | GND row on carrier |
| --- | --- | --- | --- |
| XQ | 40 × 88.50 mm | 40 × 70 mm | 3.25 mm |
| OL | 40 × 154.62 mm | 40 × 136.12 mm | 3.25 mm |
| PI | 83.50 × 56 mm | 65 × 56 mm | 4.60 mm |

The routed slot is [PCBWay’s default 2.00 mm](https://www.pcbway.com/helpcenter/panel_issues/Route_Process_in_panel_file.html). Its [panel guide](https://www.pcbway.com/helpcenter/panel_issues/Instructions_and_methods_for_panel_PCB___FPC_flexible_PCB.html) describes five or six holes per tab as typical. Here each tab uses four 0.55 mm unplated holes at 0.35 mm minimum edge spacing with a wider gap at the centre for ground. Request a fabrication review of the copper crossing both tabs and delivery with both tabs intact. The 1 mm separation in the comparison image is an idealised break through the drill centres, before dressing the edges.

Two white 0.50 mm lines mark each perforation row on the front. XQ and OL repeat the lines on the rear. The front title identifies the loose strip. The GND labels sit between the pins on the rear of both pieces.

Both tabs are 4.50 mm wide at the waist. Four 0.55 mm unplated drills leave a central 0.85 mm web on each tab. On each tab, GND crosses the central web on all four layers. The copper narrows to 0.23 mm on each layer and clears the nearest drill by 0.31 mm. There are no cut windows. A rear cut alone leaves the strip grounded. Ask the fabricator to preserve both tabs and deliver every unit with its strip attached. The v0.1 manufacturing packages include the attached strips.

For flat mounting, brace the strip against antenna loads. To separate it, disconnect power, support both pieces and trim through the two perforation rows. Dress both edges flush and inspect for torn copper. Test the cutting method on a prototype before a production run. To reattach upright, use two right-angle three-position 2.54 mm headers with the middle pins removed. The four remaining pin positions are 2.22, 7.30, 32.70 and 37.78 mm from one end. The strip holes are 2.54 mm from the trimmed edge. Set the stand-off for the destination board as described in its README. Keep the signal conductor separate from ground and use a coax cable for each RF path.

## Upright with straight pins

Both faces of the strip have four ground-only solder lands extending from the 1.05 mm holes towards the trimmed edge. The outer lands follow the corners. The land centres follow the 5.65 mm SMA feet. Align straight pins with the **holes** on 5.08 mm centres, 2.54 mm either side of the missing middle pin. All lands are for hand soldering, with no paste openings.

**Straight pins** - Trim the strip edge flush. Line up four 0.64 mm square posts with the strip holes and solder them lengthways against the face towards the radio. Pass the tails through the carrier and solder underneath. The model uses 11.1 mm of pin, with 3.5 mm on the strip, 5 mm of clear height, 1.6 mm through the board and 1 mm underneath. Use a jig to hold it square. The strip fouls the XQ and OL radio if seated directly on the carrier. Trial-fit the coax plugs and bends and support the antenna loads independently.

[Fit checks](straight.txt) · [Pad detail](XQ-tab-detail.png) · [XQ mounted](XQ-upright.png)

## Reproduce

Edit each carrier directly in its own `design/` directory. All three boards include the strip and local footprints. The [profile constants](../../PI%20-%20Raspberry%20Pi/docs/sma/strip.py) describe the common interface. The checks compare the actual KiCad outlines, tabs, contacts and copper across [all nine pairings](checks.txt).

Run `python3 tools/sma/family_copper.py` to regenerate the combined PNG, preview and SVG from the saved KiCad pours. Each column uses the same scale. All views look through the front of the board.

Run the root Make targets with KiCad CLI 10 and Python 3.12. Set `KICAD10_3DMODEL_DIR` to the installed KiCad 3D model library. Use Arial or DejaVu Sans.

```sh
make setup
make family-check
make previews
make pcbway
```

`gallery.py` uses KiCad's orthographic renderer and stores temporary scenes in `build/sma-gallery/`. Use `--reuse` only for layout changes with a current cache. The copper viewer uses the saved fills and drill centres, with L4 aligned to the front. It requires Chrome on macOS, Chromium on PATH or a Playwright browser installed with `python -m playwright install chromium`.

For the [PI antenna studies](../../PI%20-%20Raspberry%20Pi/docs/sma/), install CadQuery separately. Its `render.py` regenerates the STEP and assembly views. For additional hardware checks, run `adjust.py` and `tall.py` from an empty working directory. Run `straight.py` and `stand_view.py` after the gallery scripts from the render cache for the upright XQ study. These mechanical models omit the flexible leads.
