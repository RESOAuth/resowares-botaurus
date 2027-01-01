# RESOWares Botaurus v0.1 - SMA panel review

**Panel review** - The mixed panels include the XQ battery window, the open PI cable notch and a 15 × 15 mm radio ground opening on each carrier. Retain both SMA tabs and their ground connections on all four layers. Confirm tooling and supported separation with PCBWay before fabrication.

**For two of each model, use [6up-EdgeSnap](#six-carrier-pcbway-files).** Five panels yield ten of each model.

**For a small prototype run, use [3up-EdgeSnap](#three-carrier-pcbway-files).** Five panels yield five of each model.

**Use [7up-EdgeSnap](#seven-carrier-pcbway-files) for the seven-board prototype.** It keeps each SMA strip attached when the 27 factory tabs are removed. PCBWay still needs to confirm support and tooling access. The seven-carrier layout adds a third PI for 21.9% more panel area than the compact six-carrier layout. Actual pricing depends on the factory's panel yield, design count and finishing charges.

![Three mixed layouts at the same scale](Layout-options-preview.png)

| Layout | XQ | OL | PI | Overall size | Area per carrier | Factory tabs | Retain |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 3up-EdgeSnap | 1 | 1 | 1 | 188 × 120 mm | 75.20 cm² | 14 with 14 rows | 6 |
| 6up-EdgeSnap | 2 | 2 | 2 | 193 × 196 mm | 63.05 cm² | 20 with 32 rows | 12 |
| 6up-Route | 2 | 2 | 2 | 199 × 218 mm | 72.30 cm² | 25 solid | 12 |
| 7up-EdgeSnap | 2 | 2 | 3 | 274.5 × 168 mm | 65.88 cm² | 27 with 32 rows | 14 |
| 7up-Route | 2 | 2 | 3 | 274.5 × 168 mm | 65.88 cm² | 27 solid | 14 |
| 9up-Route | 3 | 3 | 3 | 274.5 × 210 mm | 64.05 cm² | 32 solid | 18 |
| 9up-Snap | 3 | 3 | 3 | 274.5 × 210 mm | 64.05 cm² | 32 perforated | 18 |

[Download the three routed projects and 9up-Snap](Botaurus-SMA-KiCad-v0.1.zip) · [Offline panel viewer](Botaurus-panel.html) · [Nine-carrier Gerbers for review](Botaurus-9up-Route-DFM.zip) · [PCBWay instructions](PCBWay-review.txt)

Download the HTML file and open it locally to compare the bare boards, factory cuts and trimmed carriers.

## Six-carrier PCBWay files

[Gerbers and drills](Botaurus-6up-EdgeSnap-DFM.zip) · [Factory note](PCBWay-6up-EdgeSnap.txt) · [Separation map](Botaurus-6up-EdgeSnap-map-preview.png) · [Optional SMT files](Botaurus-6up-EdgeSnap-SMT.zip) · [KiCad project](Botaurus-6up-EdgeSnap-KiCad-v0.1.zip)

![Two of each model, five-hole factory rows in red and retained SMA tabs in green](Botaurus-6up-EdgeSnap-map-preview.png)

Choose **Panel by Customer**, three designs, 193 × 196 mm. The two long OL boards sit above a pair of PI boards and a pair of XQ boards. A shared opening saves 12.8% of the original 199 × 218 mm routed panel area. There are 2 mm gaps, 5 mm minimum perimeter rails, four tooling holes and three top fiducials. Confirm panel support with PCBWay before assembly.

Leave the outlined C1 and C2 positions empty on each board. Keep the panel intact through assembly. Support the boards during separation. Cut the eight single rows next to the frame and both rows of each of the twelve shared bridges. Remove the twelve bridge offcuts. Keep all twelve four-hole SMA tabs and all their ground connections intact. The nearest copper lies 0.425 mm beyond the nominal scallops. The nearest fitted SMT pad is 3.426 mm from the tab area. The empty XQ lands are 2.505 mm from the tab area, leaving at least 2.230 mm after allowing for the scallops.

The optional SMT files cover 62 front placements, nine part types and 308 stencil openings. Leave all six radios off for hand soldering. Each of the eight PI mounting holes is 2.75 mm. All 26 mounting holes on the XQ carriers, OL carriers and SMA strips are 3.3 mm.

## Three-carrier PCBWay files

[Gerbers and drills](Botaurus-3up-EdgeSnap-DFM.zip) · [Factory note](PCBWay-3up-EdgeSnap.txt) · [Separation map](Botaurus-3up-EdgeSnap-map-preview.png) · [Optional SMT files](Botaurus-3up-EdgeSnap-SMT.zip) · [KiCad project and checks](Botaurus-3up-EdgeSnap-KiCad-v0.1.zip)

![One carrier of each type, with 14 factory rows in red and six retained tabs circled in green](Botaurus-3up-EdgeSnap-map-preview.png)

Choose **Panel by Customer**, three designs, 188 × 120 mm. The 5 mm perimeter rails and 6 mm cross rail support three independent carriers. The lower pocket steps in below XQ. Four tooling holes and three asymmetric fiducials stay on the frame. All 14 factory tabs have a single row at the carrier edge. Leave the six four-hole SMA tabs and ground links intact. Confirm panel handling and test separation on a supported sample.

The optional assembly files cover 31 placements and 154 front paste apertures per panel. U2 remains empty for later hand soldering. Gerber, drill and placement origins are bottom left. Each inspection CSV uses the top left.

## Seven-carrier PCBWay files

[Gerbers and drills](Botaurus-7up-EdgeSnap-DFM.zip) · [Factory note](PCBWay-7up-EdgeSnap.txt) · [Separation map](Botaurus-7up-EdgeSnap-map-preview.png) · [Optional SMT files](Botaurus-7up-EdgeSnap-SMT.zip) · [KiCad project and checks](Botaurus-7up-EdgeSnap-KiCad-v0.1.zip)

Use **Panel by Customer**, 274.50 × 168.00 mm. Each panel yields two OL, two XQ and three PI units. Supply the matching factory note and map separately. Request an intact panel unless selective separation is agreed.

![Actual KiCad views of rail tabs, shared bridges and retained SMA tabs](Botaurus-7up-EdgeSnap-detail-preview.png)

**EdgeSnap** uses 4.20 mm waists with R1 shoulders in 2 mm routed gaps. Each red row has five 0.55 mm unplated holes at 0.90 mm pitch. The 22 rail tabs have one row each. The five shared bridges have two, one on each carrier edge. Support each board and strip, separate all 32 red rows and remove the five loose bridges. Keep the 14 four-hole tabs marked with twin white bars. Trial separation on a supported sample.

The holes leave nominal 0.275 mm scallops at the edges. The nearest copper is at least 0.425 mm beyond these scallops. The nearest fitted SMT pad is 3.426 mm from the nominal tab area. The empty XQ C1 and C2 lands have 2.505 mm clearance to the tab area. Fit optional capacitors only after separation. Factory-rows.csv gives row centres from the top left, Y down. The separation check models the drilled edges as well as the nominal outlines.

Gerbers, drills and placements share the lower-left fabrication origin. For the prototype, the front-only SMT supplement has 75 placements across 9 part types and 366 paste apertures. Leave U2 empty on all seven carriers for later hand soldering.

The earlier **7up-Route** option has solid factory tabs. Its [Gerbers](Botaurus-7up-Route-DFM.zip), [instructions](PCBWay-7up.txt), [cut map](Botaurus-7up-Route-map-preview.png), [SMT files](Botaurus-7up-Route-SMT.zip) and [KiCad project](Botaurus-7up-Route-KiCad-v0.1.zip) form a separate set.

## Other separation options

![Factory and user tab comparison](Tab-detail-preview.png)

- **Route** uses 3.00 mm solid webs with 1 mm radiused shoulders. Fixture the carriers and support the strips. Route the marked tabs flush. Keep all perforated tabs intact.
- **Snap** uses a 4.50 mm web with five unplated 0.55 mm holes on 0.90 mm pitch. The intervening material is 0.35 mm wide. Trim both shoulders after separation. Breaking along the centre alone leaves about 1 mm of web to dress. Trial separation on a supported sample before committing assembled boards. Hole count alone does not guarantee these will break first.
- **User** tabs have four unplated holes, twin white bars and a central 0.85 mm web. In the current designs each web carries 0.23 mm of GND on all four layers. Preserve both tabs on each carrier. None of the strips supports a neighbour or the frame.

![Nine-carrier factory cut map](Botaurus-9up-Route-map-preview.png)

The illustrations show nominal geometry. The colours identify actions on the drawing only. Use the supplied Edge.Cuts for routing. Each Separation.csv lists tab centres in mm from the top left, X right and Y down. It is an inspection aid. Positions.csv lists carrier origins and clockwise rotations. Neither CSV is a CNC or pick-and-place programme.

## PCBWay review

Choose **1 oz outer and 1 oz inner copper** on the [PCBWay quote](https://www.pcbway.com/orderonline.aspx) for every panel. The standard 1.60 mm four-layer FR-4 build uses ENIG, black solder mask and white silkscreen. KiCad models 35 µm copper on each layer, 0.18 mm outer dielectric spacings and a 1.08 mm core. The dielectric values are nominal. PCBWay can use its standard laminate schedule. [Copper weight guidance](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/What_is_the_PCB_Copper_Weight_.html)

[PCBWay's panel rules](https://www.pcbway.com/pcb_prototype/Panel_Requirements_for_Assembly.html) cover solid tabs of at least 2 mm and typically five or six 0.55-0.60 mm drills for perforated tabs, with at least 0.35 mm between holes. Their 50 × 50 to 330 × 530 mm assembly range accommodates all these layouts. Continuous V-scores would risk the integral tabs. The [routing guide](https://www.pcbway.com/helpcenter/panel_issues/Route_Process_in_panel_file.html) gives 2.00 mm as the default gap.

The 6up-Route panel and the seven- and nine-carrier panels use 8 mm perimeter rails, a 6 mm cross rail, three asymmetrical 1 mm front fiducials with 1.7 mm mask openings, and four 2 mm NPTH tooling holes. The [tooling guide](https://www.pcbway.com/helpcenter/design_instruction/PCB_Panelization__Breakaway_Rails__Fiducial_Marks__Tooling_Holes.html) informed these choices. Confirm the conveyor direction, fiducial mask clearance, support under the floating ends, depanel tool and final edge tolerance with the assembler.

Use [Panel by Customer](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/Board_type.html) with the matching note and map. The [three designs share the same manufacturing parameters](https://www.pcbway.com/project/question/How_to_get_four_different_pcb_s_in_a_single_panel_.html). Ask how PCBWay counts the integral strips. [Assembled panels normally ship intact](https://www.pcbway.com/helpcenter/pcb_assembly_ordering/Why_assemblied_PCB_will_be_shipped_out_in_panel.html). Request selective separation in writing and get the CAM proof agreed first. Keep the whole panel if the factory cannot guarantee retention.

## Checks and limits

KiCad 10 saved and refilled DRC, nominal separation, closed outlines, grounding, placement and routing checks cover the three Route layouts, 9up-Snap and all three EdgeSnap panels. Removing just the specified factory webs leaves one waste frame and the correct number of intact units. Their nominal outlines match the standalone SMA profiles before accounting for the EdgeSnap scallops. Copper clears nominal solid cuts by at least 0.45 mm and the deepest EdgeSnap scallops by at least 0.425 mm. The nearest fitted surface-mount pad bounds are 3.625 mm from the solid cut areas and 3.278 mm from the 9up-Snap cut areas. The unpopulated XQ C1 and C2 lands clear the tab areas by at least 2.505 mm. These two paste-free positions have a separate 2.50 mm minimum as they carry no parts during separation. The PI through-hole header lands come within 1.38 mm. Support and route before hand-fitting headers, radio and hosts.

Each KiCad panel is a PCB-only derivative with instance-specific nets, references and local libraries. The carrier schematics and boards remain the source of truth. The first-run nine-carrier quote archive contains nine bare-board Gerbers and separate plated and unplated drill files. The plot check compares drill centres, diameters and profile endpoints to the board. The 0.05 mm profile stroke is centred on the nominal edge.

Keep this as a DFM review until the fabricator confirms the retained GND links and tooling. Physical break force, strip vibration during transport and assembled clearances need a first article. Each EdgeSnap SMT supplement includes the panel BOM, placement data and paste layer for stencil review. Other layouts need their own assembly exports. Existing individual-board assembly coordinates do not apply.

## Regeneration in the source repository

Run from the repository root with KiCad CLI 10, Python 3.11+, sexpdata, Shapely 2, Pillow with WebP and Arial or DejaVu Sans. Use an empty output directory to avoid reusing old renders.

```sh
python3 panel/sma/build.py --out build/sma
python3 panel/sma/build.py --out build/sma --snaps --counts 9
python3 panel/sma/build.py --out build/sma --edge-snaps --counts 3 6 7 --lower-left
python3 panel/sma/audit.py build/sma
python3 panel/sma/quote.py build/sma
python3 panel/sma/draw.py build/sma
python3 panel/sma/plates.py build/sma
python3 panel/sma/inspect_panel.py build/sma
```

Open Botaurus-panel.html locally. The views use KiCad's saved panel renders. The trimmed view removes the waste at the nominal boundaries. Rebuild whenever any source in a carrier’s `design/` folder changes.

For the three-carrier PCBWay files alone, start with current individual SMD review archives. For six or seven carriers, replace both counts with 6 or 7 and use a separate output directory. The panel check compares each transformed placement with its single-carrier counterpart.

```sh
python3 panel/sma/build.py --out build/three --counts 3 --lower-left --edge-snaps
python3 panel/sma/audit.py build/three
python3 panel/sma/quote.py build/three --count 3 --smt --edge-snaps
python3 panel/sma/draw.py build/three
python3 panel/sma/plates.py build/three
```
