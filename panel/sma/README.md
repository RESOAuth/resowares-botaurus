# RESOWares Botaurus v0.1 - SMA panel review

**The recommended prototype panel is 9up-Route with solid factory tabs.** On this layout every perforation belongs to the user. Both styles use the same outline. PCBWay still needs to confirm assembly support and routing access. The seven-carrier layout adds a third PI for 6.3% more panel area than six. Actual pricing depends on the factory's panel yield, design count and finishing charges.

![Three mixed layouts at the same scale](Layout-options-preview.png)

| Layout | XQ | OL | PI | Overall size | Area per carrier | Factory tabs | Retain |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 6up-Route | 2 | 2 | 2 | 199 × 218 mm | 72.30 cm² | 25 solid | 12 |
| 7up-Route | 2 | 2 | 3 | 274.5 × 168 mm | 65.88 cm² | 27 solid | 14 |
| 9up-Route | 3 | 3 | 3 | 274.5 × 210 mm | 64.05 cm² | 32 solid | 18 |
| 9up-Snap | 3 | 3 | 3 | 274.5 × 210 mm | 64.05 cm² | 32 perforated | 18 |

[Download the four KiCad projects and cut maps](Botaurus-SMA-KiCad-v0.1.zip) · [Offline panel viewer](Botaurus-panel.html) · [Nine-carrier Gerbers for review](Botaurus-9up-Route-DFM.zip) · [PCBWay instructions](PCBWay-review.txt)

Download the HTML file and open it locally to compare the bare boards, factory cuts and trimmed carriers.

## Separation

![Factory and user tab comparison](Tab-detail-preview.png)

- **Route** uses 3.00 mm solid webs with 1 mm radiused shoulders. Fixture the carriers and support the strips. Route the marked tabs flush. Keep all perforated tabs intact.
- **Snap** uses a 4.50 mm web with five unplated 0.55 mm holes on 0.90 mm pitch. The intervening material is 0.35 mm wide. Trim both shoulders after separation. Breaking along the centre alone leaves about 1 mm of web to dress. Trial separation on a supported sample before committing assembled boards. Hole count alone does not guarantee these will break first.
- **User** tabs have four unplated holes, twin white bars and a central 0.85 mm web carrying a 0.20 mm rear GND link. Leave both links per carrier intact. None of the strips supports a neighbour or the frame. The end user can later cut the exposed links before separating a strip.

![Nine-carrier factory cut map](Botaurus-9up-Route-map-preview.png)

The illustrations show nominal geometry. The colours identify actions on the drawing only. Use the supplied Edge.Cuts for routing. Each Separation.csv lists tab centres in mm from the top left, X right and Y down. It is an inspection aid. Positions.csv lists carrier origins and clockwise rotations. Neither CSV is a CNC or pick-and-place programme.

## PCBWay review

[PCBWay's panel rules](https://www.pcbway.com/pcb_prototype/Panel_Requirements_for_Assembly.html) cover solid tabs of at least 2 mm and typically five or six 0.55-0.60 mm drills for perforated tabs, with at least 0.35 mm between holes. Their 50 × 50 to 330 × 530 mm assembly range accommodates all these layouts. Continuous V-scores would risk the integral tabs. The [routing guide](https://www.pcbway.com/helpcenter/panel_issues/Route_Process_in_panel_file.html) gives 2.00 mm as the default gap.

I used 8 mm perimeter rails, a 6 mm cross rail, three asymmetrical 1 mm front fiducials with 1.7 mm mask openings, and four 2 mm NPTH tooling holes. The [tooling guide](https://www.pcbway.com/helpcenter/design_instruction/PCB_Panelization__Breakaway_Rails__Fiducial_Marks__Tooling_Holes.html) informed these choices. Confirm the conveyor direction, fiducial mask clearance, support under the floating ends, depanel tool and final edge tolerance with the assembler.

Use [Panel by Customer](https://www.pcbway.com/helpcenter/ordering_parameter_instruction/Board_type.html) with the [review note](PCBWay-review.txt) and the matching cut map. The [three designs share the same manufacturing parameters](https://www.pcbway.com/project/question/How_to_get_four_different_pcb_s_in_a_single_panel_.html). Ask how PCBWay counts the integral strips. [Assembled panels normally ship intact](https://www.pcbway.com/helpcenter/pcb_assembly_ordering/Why_assemblied_PCB_will_be_shipped_out_in_panel.html). Request selective separation in writing and get the CAM proof agreed first. Keep the whole panel if the factory cannot guarantee retention.

## Checks and limits

KiCad 10 saved and refilled DRC, nominal separation, closed outlines, grounding, placement and routing checks cover all four variants. Removing just the specified factory webs leaves one waste frame and the correct number of intact units. All match the standalone SMA profiles. Nominal copper clearance at the factory cuts is at least 0.45 mm. The nearest surface-mount pad bounds are 3.625 mm from the solid cut areas and 3.277 mm from the perforated cut areas. The PI through-hole header lands come within 1.38 mm. Support and route before hand-fitting headers, radio and hosts.

Each KiCad panel is a PCB-only derivative with instance-specific nets, references and local libraries. The carrier schematics and boards remain the source of truth. The first-run nine-carrier quote archive contains nine bare-board Gerbers and separate plated and unplated drill files. The plot check compares drill centres, diameters and profile endpoints to the board. The 0.05 mm profile stroke is centred on the nominal edge.

Keep this as a DFM review until the fabricator confirms the retained GND links and tooling. Physical break force, strip vibration during transport and assembled clearances need a first article. An assembly run also needs a panel-specific BOM, placement data and stencil review. Existing individual-board assembly coordinates do not apply.

## Regeneration in the source repository

Run from the repository root with KiCad CLI 10, Python 3.11+, sexpdata, Shapely 2, Pillow with WebP and Arial or DejaVu Sans. Use an empty output directory to avoid reusing old renders.

```sh
python3 panel/sma/build.py --out build/sma
python3 panel/sma/build.py --out build/sma --snaps --counts 9
python3 panel/sma/audit.py build/sma
python3 panel/sma/quote.py build/sma
python3 panel/sma/draw.py build/sma
python3 panel/sma/plates.py build/sma
python3 panel/sma/inspect_panel.py build/sma
```

Open Botaurus-panel.html locally. The views use KiCad's saved panel renders. The trimmed view removes the waste at the nominal boundaries. Rebuild whenever any source in a carrier’s `design/` folder changes.
