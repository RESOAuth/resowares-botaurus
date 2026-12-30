# Botaurus v0.1 family checks

Each model passed ERC, saved and refilled DRC, schematic parity and stack checks.
Every v0.1 board includes the [SMA breakaway](../tools/sma/). See the [nine pairing checks](../tools/sma/checks.txt).
All three boards use the Qwiic spelling and the GND, 3.3 V, SDA, SCL pin order.
SCK stays on L1 over L2 ground outside the clock header clearances. No SCK vias.
The front mask plot has one 13 × 13 mm window over solid GND. No paste touches it.

Distances from the window edge in mm. The module margin uses the two nominal F.Fab outlines.

| Model | Nearest L1 signal trace | Nearest via annulus | Module margin | GND beyond window | Stencil openings on board |
| --- | ---: | ---: | ---: | ---: | ---: |
| Botaurus-XQ | 0.879 | 0.325 | 0.318 | 0.619 | 50 |
| Botaurus-OL | 0.575 | 0.475 | 0.318 | 0.314 | 46 |
| Botaurus-PI | 0.945 | 0.430 | 0.318 | 0.684 | 58 |

These checks cover the design files only. Confirm module fit, ground identity and thermal behaviour on hardware.
