# Botaurus-XQ v0.1 copper

[![Four aligned copper layers with the strip attached](Copper-preview.png)](Copper.png)

[Interactive copper viewer](Copper.html) · [Inverted layers](Copper-Inverted.png) · [4 × 4 grid](4x4.png)

Open the HTML locally. Select a colour to highlight its net or select a layer to enlarge it. Flip rear shows the solder side. Press Escape to return to the overview. USB is at the top on every layer.

- **L1, front** carries MOSI, MISO, IRQ, I²C, the local NSS links, the short radio feed and SCK from J4.7 to U2.12. The MCU 5 V vias have individual rings.
- **L2, ground** lies 0.18 mm below the front copper. It provides the reference for the front signal traces.
- **L3, power** carries VBUS from U1.14 and J2.1 to JP1.1. RF_VCC links JP1.2 and JP2.2 through the shared rear pour to J3.1 and the radio bypass bank. The 3V3 region supplies Qwiic, the expander and the rear clock reference. GND fills the antenna end and extends diagonally under the radio to cover its entire 15 × 15 mm thermal square.
- **L4, rear** carries SCK, NSS, BUSY, RESET and P3. The MCU 5 V pour matches L3. JP2.1 connects to host 3.3 V. Cut JP1 and verify isolation before bridging JP2. J2.1 stays on VBUS. J3.1 follows the selected radio supply. [Jumper detail](JP1-JP2.png)

The views use the saved PCB geometry. Each strip has ground pours on all four layers. GND crosses each perforation row on all four layers. Each crossing is 0.23 mm wide. Use the [manufacturing package](../../manufacturing/) for fabrication review.

## TCA9537 detail

[![U3 pads, tracks and mask openings](U3.png)](U3.svg)

The solid traces are on L1. The dashed P3 and RESET routes are on L4, shown through the board in the same orientation. The P3 crossing at R4 has no electrical connection there. U3 pin 6 is the expander reset. P1 on pin 2 controls the radio reset. [Review the land pattern and mask dimensions](../../manufacturing/#u3-and-black-solder-mask).

[Regeneration instructions](../development.md) · [Design checks and DC estimates](../../verification/)
