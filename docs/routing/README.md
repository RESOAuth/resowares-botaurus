# RESOWares Botaurus v0.1 copper views

Download [Botaurus-Copper.html](Botaurus-Copper.html) and open the saved file in a browser. It works offline. Select **Inspect** to start with both layers, then choose a pin or a signal. Select the same signal again to clear it. Press Esc to return to the grid. **Light** switches to a light background with legible signal colours. **Invert** reverses every colour.

[Full grid](Botaurus-4x4.png) · [Inverted grid](Botaurus-4x4-Inverted.png) · [Light grid](Botaurus-4x4-Light.png) · [Aligned front and rear](Botaurus-Aligned.png) · [Zoomable SVG](Botaurus-4x4.svg)

| Column | View with USB at the top |
| --- | --- |
| Front | Component side, F.Cu |
| Rear aligned | B.Cu seen through the board. Pin positions line up with F.Cu. |
| Rear flipped | B.Cu as seen after turning the board over left to right |
| Both layers | Front view with the rear tracks marked by dashed centres. A crossing connects through a plated hole. |

[Layer overview](Botaurus-Layout.png) shows both sides aligned with USB at the top. The J4.7 clock tap is 1.399 mm long. The main SCK trace passes outside its pad clearance over continuous rear ground at the radio header.

The rows show all tracks, ground planes, supply and I²C, then radio signals and spare GPIO. The default ground colours are green for the front, blue for the rear and turquoise for overlap. The 40 ground vias join the two planes. Grey pads give context. The two antenna pads are isolated.

The pink USB 5 V and red radio 5 V rails meet at the normally closed JP1 bridge. Both external 5 V header pins are on the radio side. R1 pulls NSS up to 3.3 V. U3 controls CE and RESET. R2 and R3 are 4.7 kΩ I²C pull-ups on the front.

These are inspection views made from the v0.1 X2 Gerbers and Excellon drills. All 157 track segments match the KiCad PCB, and all 92 pad assignments match the verified net list. Use the project manufacturing files for fabrication.
