# Verification record

KiCad 10.0.9 passed the following checks on the Botaurus-XQ v0.1 design. Run `make check` to repeat them with the installed KiCad version.

| Test | Result |
| --- | --- |
| [Electrical rules](erc.rpt) | Zero warnings and errors |
| [Saved board](drc-saved.rpt) and [refilled zones](drc-refilled.rpt) | Zero violations, open pads or parity issues |
| [JP1 cut](jp1-cut.rpt) | No alternate short with the bridge and net-tie exception removed on a temporary copy |
| [Net map](Nets.txt) | 98 pad assignments match the schematic and the two outer copper X2 plots |
| [Drills and geometry](checks.json) | 32 distinct breadboard strips, 14 MCU socket holes and four 3.20 mm mounting holes checked |
| [Clock routing](checks.json) | SCK runs 54.548 mm on the front from U1.9 through J2.6 to U2.12. J4.7 connects through a single 1.399 mm tap. MOSI and MISO stay on the front. |
| Via drills | 40 ground, two VBUS, four RF_5V, three 3V3, one RESET and one P3 via. Each location matches the plated drill file. |
| MCU clearance | All front SMT lands clear a centred 19.2 × 21 mm area from the USB edge. R2 to R5, C3 and U3 are between Y 21 and 28.38 mm from that edge. |
| U3 | All ten pad coordinates, orientation, port nets and 0.50 mm pitch checked. C3.1 is within 2.6 mm of VCC. |
| Silkscreen | 64 front and rear pin legends measured against adjacent mask or spacer edges, with gaps from 0.153 to 0.246 mm |
| Artwork | The OSHW and RESOAuth marks are 7.02 mm high with equal spacing to the centre. The six WEEE shapes span 5.24 × 6.50 mm above the lower-right M3 hole on the rear. The right edges of RESOWares, Botaurus-XQ and v0.1 align at X 38.268 mm. Botaurus-XQ has equal 1.732 mm gaps to the 4K7 and 100K markings and the board edge. The three horizontal rear rules are centred on X 20 mm. The plots also confirm the stacked rear name, pin 1 triangle and blank 24 × 12 mm rear silkscreen area. |
| Passives | The five vertical values identify R2, R3, C3, R4 and R5. For R2, R3 and C3 the mask-to-ink gaps are 0.562, 0.562 and 0.315 mm. Both radio capacitor labels clear the adjacent mask opening by 0.299 mm. |
| Radio ground | 13 × 13 mm front mask opening over solid GND. The square has no paste apertures or vias. |
| Module labels | The plotted XIAO and QT Py lettering is centred on the MCU footprint. NiceRF and the model share the radio centreline. VCC is horizontal and centred on the radio pin 1 row. The left edge of the lettering sits 0.35 mm beyond the right edge of the adjacent via drill. |
| Rear spacing | The plotted legend has 2.854 mm of space above the name and below the instructions, measured from the RX/TX row and the upper table rule. |
| Rear map | 32 pad labels, ten rows including EXP P0 and EXP P1, JP1 and R1 markers, eight dashes |
| Population | BOM, values and mounting sides checked. All 50 openings are accounted for. The ten factory-fitted parts use 32. The other 18 match the radio edge pads for pre-tinning. U2 is absent from the factory placement list. |

The [offline copper viewer](../docs/routing/Botaurus-Copper.html) was built from the X2 Gerbers. All 161 plotted track segments matched the saved PCB by net, layer, width and endpoints. The viewer was tested for pin selection, layer controls, palettes and mobile width separately from the KiCad build.

The [U3 plot check](U3-mm.json) measures copper, mask and paste directly from the outputs of make pcbway. In the [front detail](../docs/routing/U3.png), the narrowest trace is 0.22 mm. Different-net pad, track and via edges clear each other by at least 0.23 mm. The nearest ground pour is over 0.26 mm away from other nets. All ten U3 mask openings are separate with a 0.128 mm minimum web. These are nominal file dimensions. Confirm actual mask registration, solder joints and radio RESET rise time on the first build.

The build checks JP1 at X 20.00, Y 67.65 mm with the USB feed on pad 1. It verifies the mask opening and rear bridge, checks all four copper plots at the centre of the cut and checks a 0.60 mm path for traces and vias. The neck clears the main rail by 2.34 mm. It checks both capacitor supply lands at X 6.75 mm, their 0.72 mm offset from J3.1, the 1 mm feed and the ground via locations.

[The copper map](../docs/routing/Botaurus-Aligned.png) shows all four layers in registration. Both supply pairs and all signal via locations are checked against the plated drill file. The job file and X2 layer roles must agree with the four-layer stack.

The four signal pads of J5 are checked in order against GND, 3V3, SDA and SCL. The test also checks the retention tabs and the D1/A1 to radio NSS connection.

During development the [RadioLib example](../firmware/) compiled and linked for the XIAO and both QT Py S3 variants with and without the optional radio detection code. An earlier host-side mock of the GPIO logic exercised all 256 combinations of the four output latch and four direction bits. It checked RESET and CE state transitions, preservation of P2/P3, native pin calls and reporting of I²C faults. It did not simulate electrical behaviour or RF.

The tests compare the copper-pad coordinates and drill hits against B1–B8, I1–I8, A14–A21 and J14–J21, counting from the first occupied row. They require 32 distinct five-hole strips. They also verify each new header against the matching radio pin, a 0.62 mm rear jumper and a 0.80 mm exposed mask window. Removing the bridge, shared window and net-tie exception on a temporary board with saved fills checks for another path from VBUS to RF_5V. Check continuity again after cutting the actual board.

These are design-file checks. The 3D models are illustrative. Hardware fit, connector selection, power sequencing, USB current, thermal behaviour, SPI, RF output and regulatory compliance have not been validated on hardware. See [pre-order checks](../manufacturing/#radio-footprint) and [first power](../assembly/).

## Four-layer copper review

The [plane checks](../scripts/planes.py) compare the full widths of front SCK, MOSI and MISO with L2 ground on both the saved and refilled boards. The rear NSS, IRQ, BUSY, RESET and P3 traces stay over L3 3V3. The test excludes local clearances around each signal's own drilled pads and vias. This is a geometric check. Measure the clock at U2.12 against U2.11 on a prototype.

Each inner pour forms a single connected region. The RF_5V region has a continuous path at least 1 mm wide between the two vias beside JP1 and the two beside C1. This path runs in parallel with the 1 mm rear feed. Both inner layers exclude copper under the centre of the JP1 cut for the first 4 mm from the USB edge.

### Estimated carrier drop at 1.10 A

| Input | Earlier two-layer layout | Botaurus-XQ v0.1 |
| --- | ---: | ---: |
| U1 top, JP1 closed | 31.2 mV | 15.7 mV |
| J2 rear | 33.8 mV | 14.1 mV |
| J3 rear | 2.3 mV | 2.1 mV |

These DC estimates cover the carrier's supply and return copper with the same load. They assume 17.24 nΩ·m copper, 20 µm barrel plating, nominal 35 µm outer and 18 µm inner copper and a common potential at the seven U2 ground lands. A triangular mesh used a 0.022 mm² maximum element area. A coarser 0.05 mm² mesh changed the four-layer results by less than 0.05 mV. The model omits cables, contacts, regulators, temperature rise, switching transients and the radio itself. The 1.10 A comparison is a model input, not a USB current rating. Check the voltage at U2.1 and U2.2 under real transmit load.

Run `python scripts/drop.py` from `XQ - XIAO and QT Py/` with NumPy, SciPy, Shapely and the Python `triangle` package to repeat the four-layer estimate using the committed viewer geometry. Pass `build/routing/Botaurus-Copper.html` to use freshly generated data. Set `AREA=0.05` for the coarser mesh. The baseline used the earlier two-layer plots with two 35 µm sheets and the same load and contact assumptions.
