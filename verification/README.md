# Verification record

KiCad 10.0.9 passed the following checks on the v0.1 design. Run `make check` to repeat them with the installed KiCad version.

| Test | Result |
| --- | --- |
| [Electrical rules](erc.rpt) | Zero warnings and errors |
| [Saved board](drc-saved.rpt) and [refilled zones](drc-refilled.rpt) | Zero violations, open pads or parity issues |
| [JP1 cut](jp1-cut.rpt) | No alternate short with the bridge and net-tie exception removed on a temporary copy |
| [Net map](Nets.txt) | 92 pad assignments match the schematic and both copper X2 plots |
| [Drills and geometry](checks.json) | 32 distinct breadboard strips, 14 MCU socket holes and four 3.20 mm mounting holes checked |
| [Clock routing](checks.json) | SCK runs 54.548 mm on the front from U1.9 through J2.6 to U2.12. J4.7 connects through a single 1.399 mm tap. MOSI and MISO stay on the front. |
| Via drills | 40 ground, two VBUS, two RF_5V, one RESET and one P3 via. Each location matches the plated drill file. |
| MCU clearance | All front SMT lands clear a centred 19.2 × 21 mm area from the USB edge. R2, R3, C3 and U3 are between Y 21 and 28.38 mm from that edge. |
| U3 | All eight pad coordinates, orientation, port nets and 0.65 mm pitch checked. C3.1 is within 2.6 mm of VCC. |
| Silkscreen | 64 front and rear pin legends measured against adjacent mask or spacer edges, with gaps from 0.153 to 0.246 mm |
| Artwork | The OSHW and RESOAuth marks are 7.02 mm high with equal spacing to the centre. The six WEEE shapes span 5.24 × 6.50 mm above the lower-right M3 hole on the rear. The stacked front names align 2.351 mm from the right edge. The three horizontal rear rules are centred on X 20 mm. The plots also confirm the stacked rear name, pin 1 triangle and blank 24 × 12 mm rear silkscreen area. |
| Passives | Two vertical 4K7 labels and one vertical 0.1uF label aligned with R2, R3 and C3. Measured mask-to-ink gaps are 0.377, 0.377 and 0.315 mm. Both radio capacitor labels clear the adjacent mask opening by 0.299 mm. |
| Module labels | The plotted XIAO and QT Py lettering is centred on the MCU footprint. NiceRF and the model share the radio centreline. VCC is horizontal and centred on the radio pin 1 row. The left edge of the lettering sits 0.35 mm beyond the right edge of the adjacent via drill. |
| Rear spacing | The plotted legend has 2.854 mm of space above the name and below the instructions, measured from the RX/TX row and the upper table rule. |
| Rear map | 32 pad labels, ten rows including EXP P0 and EXP P1, JP1 and R1 markers, eight dashes |
| Population | BOM, values and mounting sides checked. All 44 paste openings align with the nine front SMT parts. |

The [offline copper viewer](../docs/routing/Botaurus-Copper.html) was built from the X2 Gerbers. All 157 plotted track segments matched the saved PCB by net, layer, width and endpoints. The viewer was tested for pin selection, layer controls, palettes and mobile width separately from the KiCad build.

The build checks JP1 at X 20.00, Y 67.65 mm with the USB feed on pad 1. It verifies the mask opening and rear bridge, checks both ground pours at the centre of the cut and checks a 0.60 mm path for traces and vias. The neck clears the main rail by 2.34 mm. It checks both capacitor supply lands at X 6.75 mm, their 0.72 mm offset from J3.1, the 1 mm feed and the ground via locations.

[The copper map](../docs/routing/Botaurus-Aligned.png) shows the two radio supply vias and the C3 ground via. An independent test on a disposable copy removed the via and short ground trace at C3. KiCad reported one unconnected ground area after refill. The released board has zero unconnected pads. This checks connectivity only. Verify the supply response under load on a prototype.

The four signal pads of J5 are checked in order against GND, 3V3, SDA and SCL. The test also checks the retention tabs and the D1/A1 to radio NSS connection.

During development the [RadioLib example](../firmware/) compiled and linked for the XIAO and both QT Py S3 variants with and without the optional radio detection code. A host-side mock also exercised all 256 combinations of the four output latch and four direction bits. It checked RESET and CE state transitions, preservation of P2/P3, native pin calls and reporting of I²C faults. It did not simulate electrical behaviour or RF.

The tests compare the copper-pad coordinates and drill hits against B1–B8, I1–I8, A14–A21 and J14–J21, counting from the first occupied row. They require 32 distinct five-hole strips. They also verify each new header against the matching radio pin, a 0.62 mm rear jumper and a 0.80 mm exposed mask window. Removing the bridge, shared window and net-tie exception on a temporary board with saved fills checks for another path from VBUS to RF_5V. Check continuity again after cutting the actual board.

These are design-file checks. The 3D models are illustrative. Hardware fit, connector selection, power sequencing, USB current, thermal behaviour, SPI, RF output and regulatory compliance have not been validated on hardware. See [pre-order checks](../manufacturing/#radio-footprint) and [first power](../assembly/).

## v0.1 copper review

The RF_5V rail has two 0.30 mm drilled, 0.65 mm diameter vias. KiCad checks each 1 mm section connecting C2, C1 and J3.1 against the expected route, including the transitions to the U2 feed. A separate check of the Gerber output found a minimum routed width of 0.22 mm and a minimum unrelated copper gap of about 0.238 mm, excluding the intentional JP1 bridge. The measured minimum silkscreen-to-mask clearance is 0.160 mm on F and 0.158 mm on B.

The 54.548 mm SCK path stays on F and passes outside the J4.7 clearance in rear ground. The 1.399 mm tap is measured to the centre of the header pad. IRQ and NSS interrupt the rear ground reference where SCK exits J2.6. The three vias at X 33.00, 34.84 and 36.60 mm on Y 14.00 mm, measured from the upper left, connect the strips on B to a continuous area of F ground alongside the clock. Check the clock at U2.12 against U2.11 on a prototype.

At 1.10 A, a DC calculation on the plotted copper estimates 31.3 mV total carrier loss between U1 and U2, 33.8 mV from the back of J2 and 2.4 mV from the back of J3. Ground accounts for about 2.4 mV, 2.3 mV and 0.4 mV respectively. The model used triangular elements on both 35 µm layers, 17.24 nΩ·m copper resistivity, 20 µm assumed barrel plating and a common potential at the seven U2 ground lands. It excludes connector, cable and module losses, temperature rise and switching transients. Check voltage across U2.1 and U2.2 during actual transmit bursts.
