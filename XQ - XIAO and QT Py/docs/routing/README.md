# Botaurus-XQ v0.1 copper

[![Four layers viewed from above](Preview.png)](Botaurus-Aligned-Light.png)

[Interactive copper viewer](Botaurus-Copper.html) · [Aligned layers](Botaurus-Aligned.png) · [4 × 4 grid](Botaurus-4x4.png) · [Inverted](Botaurus-4x4-Inverted.png) · [Light](Botaurus-4x4-Light.png) · [Vector](Botaurus-4x4.svg)

Save the HTML and open it locally. Select a pad, track or plane to highlight its net. Escape clears the selection. All layers are aligned with USB at the top. Select **Flip rear** to view L4 from the solder side.

- **L1, front** carries SPI, I²C and the short radio feed. SCK runs outside the right headers with a 1.399 mm tap to J4.7.
- **L2, ground** lies 0.18 mm below the front copper. The green area covers all three SPI data and clock traces outside their own drilled pads.
- **L3, power** distributes 3.3 V to the expander and Qwiic, with a separate 5 V region feeding the radio. The two regions stay electrically separate.
- **L4, rear** includes the 1 mm radio supply feed, control signals and normally closed JP1 bridge. Cutting the bridge disconnects U1 VBUS from both external 5 V pins and the radio. Ground remains common.

The grid separates all copper, ground, power and signal routing. Drilled pads and barrels appear on inner layers even where a clearance ring isolates them from the plane. The images are generated from X2 Gerbers and Excellon drills. Use the [manufacturing package](../../manufacturing/) for fabrication review.

## TCA9537 detail

[![U3 pads, tracks and mask openings](U3.png)](U3.svg)

The solid traces are on L1. The dashed P3 and RESET routes are on L4, shown through the board in the same orientation. The P3 crossing at R4 has no electrical connection there. U3 pin 6 is the expander reset. P1 on pin 2 controls the radio reset. [Review the land pattern and mask dimensions](../../manufacturing/#u3-and-black-solder-mask).

[Regeneration instructions](../development.md) · [Design checks and DC estimates](../../verification/)
