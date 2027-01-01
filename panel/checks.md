# Botaurus v0.1 family checks

Each model passed ERC, saved and refilled DRC, schematic parity and stack checks.
Every v0.1 board includes the [SMA breakaway](../tools/sma/). See the [nine pairing checks](../tools/sma/checks.txt).
All three boards use the Qwiic spelling and the GND, 3.3 V, SDA, SCL pin order.
Each board has four local 0.30 mm supply vias. PI uses L2 and XQ and OL use L3. XQ has four vias on each side of JP1. The MCU 5 V feed uses L3 and L4. OL shares four radio vias across JP1 and JP2.
C1 and C2 are unpopulated with exposed lands and no paste. C3 is fitted on the same radio supply.
XQ SCK runs on L4 over L3 3V3 to J4.7 and on L1 to the module. OL uses L1. PI uses L4 over L3 ground and L1 over L2 ground, with one SCK via.
The front mask plot has one 15 × 15 mm window over solid GND. No paste touches it.

Distances from the window edge in mm. The module margin uses the two nominal LoRa2021F33-2G4 F.Fab outlines.

| Model | Nearest L1 signal trace | Nearest via annulus | Module margin | GND beyond window | Stencil openings on board |
| --- | ---: | ---: | ---: | ---: | ---: |
| Botaurus-XQ | 0.653 | 0.355 | 1.337 | 0.392 | 50 |
| Botaurus-OL | 0.410 | 0.325 | 1.337 | 0.209 | 46 |
| Botaurus-PI | 0.914 | 0.725 | 1.337 | 0.654 | 58 |

These checks cover the design files only. Confirm module fit, ground identity and thermal behaviour on hardware.
