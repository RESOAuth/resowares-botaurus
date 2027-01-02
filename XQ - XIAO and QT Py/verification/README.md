# Verification record

KiCad 10.0.9 passed the following checks on the Botaurus-XQ v0.1 design. Run `make check` to repeat them with the installed KiCad version.

| Test | Result |
| --- | --- |
| [Electrical rules](erc.rpt) | Zero warnings and errors |
| [Saved board](drc-saved.rpt) and [refilled zones](drc-refilled.rpt) | Zero violations, open pads or parity issues |
| [JP1 cut](jp1-cut.rpt) | No alternate short with the bridge and net-tie exception removed on a temporary copy |
| [Net map](Nets.txt) | 104 numbered pad assignments match the schematic and the two outer copper X2 plots |
| [Drills and geometry](checks.json) | 32 distinct breadboard strips, 14 MCU socket holes and four 3.3 mm mounting holes checked |
| MCU pads | The front copper plot has fourteen 4.06 × 1.70 mm extensions. Each U1 pin shares one front mask opening with its matching J1 or J2 pin. J1.8 and J2.8 remain separate. |
| [Clock routing](checks.json) | SCK runs 43.979 mm on L4 from U1.9 through J2.6 to J4.7. The plated hole at J4.7 connects to the final 6.625 mm on L1 to U2.12. |
| Via drills | 40 ground, four VBUS, eight RF_VCC, three 3V3, one RESET and one P3 via. Each location matches the plated drill file. |
| MCU clearance | All other front SMT lands clear a centred 19.2 × 21 mm area from the USB edge. R2 to R5, C5 and U3 are between Y 21 and 28.38 mm from that edge. |
| U3 | All ten pad coordinates, orientation, port nets and 0.50 mm pitch checked. C5.1 is within 2.6 mm of VCC. |
| Silkscreen | 32 rear pin legends measured against adjacent mask or spacer edges, with gaps from 0.153 to 0.237 mm |
| Artwork | The 7.02 mm RESOAuth lion sits above the front title. The front OSHW gear matches the lion’s width. The gaps above and below the lion are both 1.215 mm. The 7.02 mm WEEE mark remains beside the rear title. The right edges of RESOWares, Botaurus-XQ and v0.1 align at X 38.268 mm. Botaurus-XQ has equal 1.732 mm gaps to the 4K7 and 100K markings and the board edge. The three horizontal rear rules are centred on X 20 mm. The plots also confirm the stacked rear name, pin 1 triangle and blank 24 × 10 mm rear silkscreen area. |
| Passives | Six vertical values identify C4, R2, R3, C5, R4 and R5. The right edge of the 0.1uF label aligns with the right copper edge of C4. The gap to the solder mask opening is 0.22 mm. C1 and C2 are outlined spares. C3 is fitted. |
| Radio ground | 15 × 15 mm front mask opening over solid GND. The square has no paste apertures or vias. |
| Module labels | The XIAO and QT Py lettering is centred between USB and the battery opening. “NiceRF” and “LoRa Module” share the radio centreline. The MCU and radio pin names are on the rear only. |
| Rear spacing | The plotted legend has 2.854 mm of space above the name and below the instructions, measured from the RX/TX row and the upper table rule. |
| Rear map | 32 pad labels and 12 rows covering both VCC feeds, the NSS pull-up, the two starred I²C signals and the EXP P0/P1 links. Rows are spaced 1.52 mm apart. The plotted gap is 0.72 mm at each end of a full line. |
| Population | BOM, values and mounting sides checked. All 50 openings are accounted for. The ten factory-fitted parts use 32. The other 18 match the radio edge pads for pre-tinning. U2 is absent from the factory placement list. |

The [offline copper viewer](../docs/routing/Copper.html) uses the saved KiCad copper fills and tracks. The review process independently replots all four copper layers and checks the packed Gerbers against the PCB.

The [U3 plot check](U3-mm.json) measures copper, mask and paste directly from the outputs of make pcbway. In the [front detail](../docs/routing/U3.png), the narrowest trace is 0.22 mm. The minimum U3 land gap is 0.230 mm. The nearest ground pour is over 0.26 mm away from other nets. All ten U3 mask openings are separate with a 0.128 mm minimum web. These are nominal file dimensions. Confirm actual mask registration, solder joints and radio RESET rise time on the first build.

The build checks JP1 at X 20.00, Y 86.70 mm with the USB feed on pad 1. It verifies the mask opening and rear bridge, checks all four copper plots at the centre of the cut and checks a 0.60 mm path for traces and vias. JP1 sits on the centreline of both four-via banks. JP2 sits 4.62 mm further inboard. It checks the capacitor positions and the four local 5 V vias in a row above U2 pin 1.

[The copper map](../docs/routing/Copper.png) shows all four layers in registration. All supply vias and all signal via locations are checked against the plated drill file. The job file and X2 layer roles must agree with the four-layer stack.

The four signal pads of J5 are checked in order against GND, 3V3, SDA and SCL. The 3V3 supply trace and its branch to R1 are 0.44 mm wide. The test also checks the retention tabs and the D1/A1 to radio NSS connection.

During development the [RadioLib example](../firmware/) compiled and linked for the XIAO and both QT Py S3 variants with and without the optional radio detection code. An earlier host-side mock of the GPIO logic exercised all 256 combinations of the four output latch and four direction bits. It checked RESET and CE state transitions, preservation of P2/P3, native pin calls and reporting of I²C faults. It did not simulate electrical behaviour or RF.

The tests compare the copper-pad coordinates and drill hits against B1–B8, I1–I8, A14–A21 and J14–J21, counting from the first occupied row. They require 32 distinct five-hole strips. They also verify each new header against the matching radio pin, a 1.10 mm rear bridge and a 1.30 mm exposed mask window. Removing the bridge, shared window and net-tie exception on a temporary board with saved fills checks for another path from VBUS to RF_VCC. Check continuity again after cutting the actual board.

These are design-file checks. The 3D models are illustrative. Hardware fit, connector selection, power sequencing, USB current, thermal behaviour, SPI, RF output and regulatory compliance have not been validated on hardware. See [pre-order checks](../manufacturing/#radio-footprint) and [first power](../assembly/).

[SMA checks](sma.txt) cover the two tab bridges, unplated separation drills, washer rings and shared header geometry.

## Four-layer copper review

The [plane checks](../scripts/planes.py) compare the full widths of front NSS, IRQ, MOSI, MISO and the short SCK link with L2 ground on both the saved and refilled boards. A local 0.21 mm pour clearance gives a 0.234 mm ground strip between front SCK and the U2.13 NSS land. Both the filled layout and the L1 Gerber must connect this strip to the two ground stitches flanking the land. The rear SCK, RESET and P3 traces stay over L3 3V3. The 29.43 mm straight section of SCK has L1 ground opposite its full width. The ground strip between SCK and NSS at J4.5 measures 0.809 mm across and connects to a ground via. NSS and BUSY each cross the gap between the L3 5 V and 3.3 V regions once near U1. The crossings measure 0.266 mm and 0.376 mm respectively along the trace centrelines. The test excludes local clearances around each signal’s own drilled pads and vias. This is a geometric check. Measure the clock at U2.12 against U2.11 on a prototype.

The main L2 ground plane is continuous. L3 ground covers the full 15 × 15 mm radio thermal square. GND crosses each tab on all four layers. The bracket also connects to ground through its plated holes. The RF_VCC region has a continuous path at least 1 mm wide between the four vias beside JP1.2 and the four beside the capacitor bank. Four vias on the MCU side of JP1 join matching VBUS fills on L3 and L4. The checks cover U1.14 and J2.1 on both layers, plus the 7.83 mm inner cut clearance.

### Estimated carrier drop at 1.10 A

| Input | Earlier two-layer layout | Botaurus-XQ v0.1 |
| --- | ---: | ---: |
| U1 top, JP1 closed | 31.2 mV | 6.3 mV |
| J2 rear | 33.8 mV | 6.3 mV |
| J3 rear | 2.3 mV | 1.1 mV |

The v0.1 DC estimates include the grounded SMA strip and cover the carrier's supply and return copper with the same load. The model uses each plated hole centre to identify the eight SMA ground barrels, since each pair shares a pad number. It checks that the modelled copper forms one connected network for each solve. They assume 17.24 nΩ·m copper, 20 µm barrel plating, nominal 35 µm copper throughout the four-layer board and a common potential at the seven U2 ground lands. A triangular mesh used a 0.022 mm² maximum element area. A coarser 0.05 mm² mesh changed the four-layer results by less than 0.05 mV. The model omits cables, contacts, regulators, temperature rise, switching transients and the radio itself. The 1.10 A comparison is a model input, not a USB current rating. Check the voltage at U2.1 and U2.2 under real transmit load.

Run `python scripts/drop.py` from this project with NumPy, SciPy, Shapely and the Python `triangle` package for a new estimate. The earlier two-layer figures are historical estimates for a board without the SMA strip.
