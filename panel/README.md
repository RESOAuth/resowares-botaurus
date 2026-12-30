# Botaurus panel plan

For the carriers with integral antenna strips, see the [SMA panel layouts and factory separation guide](sma/README.md). The original study below covers the standard carriers.

The compact 194 × 221.8 mm study fits three of each model. All three use the same four-layer construction. Keep each model as an independent KiCad project and review them one at a time.

[![Compact nine-board layout](compact.png)](compact.png)

[Fabrication and sourcing review](fabrication.md) · [Shared parts](parts.csv) · [Copper and thermal-pad checks](checks.md)

## Before panelisation

1. Review Botaurus-XQ, Botaurus-OL and Botaurus-PI individually. Check the 13 mm radio ground window against the physical module and confirm the assembly process.
2. Run the [family checks](check.py) after edits. Regenerate the [fit study](layout.py) if the outlines change.
3. Confirm spacing, dimensions and mixed-design pricing with PCBWay. Add and verify tabs, tool access, rails, tooling holes, fiducials, assembly rotations and test access before ordering.

## Fabrication target

| Property | Decision |
| --- | --- |
| Material | FR-4, 1.60 mm nominal, ENIG, black mask, white legend |
| Copper | L1 signals and fill, L2 GND, L3 separate power regions, L4 signals and fill |
| Nominal thickness | 35 / 18 / 18 / 35 µm copper with 0.18 / 1.114 / 0.18 mm dielectric gaps |
| Layout | Three OL boards above three XQ boards, three PI boards rotated clockwise in the right column |
| Breakout | Tab routing with 1.6 mm gaps and 5 mm perimeter rails |

The render shows bare PCB extents and reserved rail space only. It omits tabs, tooling and components. The carrier outlines have been checked for fit. This is a fit study only. Confirm the production stack and assembly process before releasing files. See [PCBWay panel guidance](https://www.pcbway.com/pcb_prototype/PCB_Panel_Creation.html) and [mixed-design requirements](https://www.pcbway.com/project/question/How_to_get_four_different_pcb_s_in_a_single_panel_.html).

Run `python3 panel/layout.py` from the repository root with KiCad 10 CLI, Pillow and sexpdata to recheck the extents and regenerate both views.

## Populated comparison

[![Populated top views](populated-preview.png)](populated.png)

[PI carrier without the Pi 5](populated-carriers.png) · [XQ component detail](XQ-detail.png)

Run `python3 panel/populated.py` with KiCad 10, the standard 3D model libraries, sexpdata and Pillow. The script renders temporary copies of the three boards using the XQ black mask appearance. It uses the PI fit model for the Pi 5 and skips the OL resistors marked DNP. The images share one scale. Dimensions exclude connector overhangs and host boards.
