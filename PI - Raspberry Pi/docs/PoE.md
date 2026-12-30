# Botaurus-PI v0.1 over a PoE board

The Pi 4 with the official PoE+ HAT is the first combination to try. For Pi 5 the Waveshare G has better socket clearance than the H in the supplied CAD. Both are third-party options. These are design checks. No combination has been tested on hardware.

## Raspberry Pi 4 Model B

[![Botaurus-PI over the official Raspberry Pi PoE+ HAT](poe-pi4-preview.png)](poe-pi4.png)

Botaurus occupies the upper position, with J1 facing down. The PoE board must sit below it to reach the Pi’s four PoE pins. Use the correct pass-through hardware for the exact revision. A standard pair of HAT sockets cannot mate to each other.

| Lower board | Rated output shared with the host | Stacking hardware |
| --- | --- | --- |
| [Official PoE+ HAT](https://www.raspberrypi.com/products/poe-plus-hat/) | 5 V, 4 A | [PoE+ kit](https://thepihut.com/products/poe-hat-push-fit-extra-tall-header-kit) with a separate short four-pin extension below the PoE+ board and a tall 40-pin extension |
| [Original PoE HAT](https://www.raspberrypi.com/products/poe-hat/) | 5 V, 2.5 A | [Original PoE kit](https://thepihut.com/products/4-40-pin-pin-extra-tall-header-push-fit-version-poe-hat-set) with two tall pass-through headers. Check that the four PoE pins cannot touch Botaurus. |

The [PoE+ drawing, p. 4](https://pip-assets.raspberrypi.com/categories/748-raspberry-pi-poe-hat/documents/RP-008321-DS-1-poe-plus-hat-product-brief.pdf#page=4) and [original drawing, p. 4](https://datasheets.raspberrypi.org/poe/poe-hat-product-brief.pdf#page=4) show a 65 × 56.5 mm PCB with 58 × 49 mm mounting centres and 2.75 mm holes. The 65 × 56 mm carrier portion aligns at all four centres. Allow an extra 18.50 mm towards the microSD end for the attached SMA bracket. Register the boards by their holes and GPIO pins, allowing for the 0.5 mm outline difference.

The drawing above scales the 25 mm fan position from the product illustration. Its intake projects onto solid Botaurus PCB. The two narrow cable slots do little for it. Air will need to enter from the sides. Keep the sides open for the prototype and check fan speed, temperatures and throttling under combined Pi and radio load. Avoid cutting a vent through the radio, ground or SPI region. The source drawing gives no fan or transformer height. Measure the assembled board before selecting spacers.

Section 3.2 of the [Raspberry Pi HAT+ specification](https://datasheets.raspberrypi.com/hat/hat_plus_specification.pdf) explicitly identifies both official PoE boards as lacking an ID EEPROM. Botaurus can retain U1 at 0x50. That removes the EEPROM address conflict alone. Verify boot detection, SPI0, fan control and standby on the real pair. Botaurus remains a Standard HAT+ prototype and uses GPIOs. Do not change its ID to a Stackable or Power class address.

## Raspberry Pi 5

The official Pi 4 PoE products do not fit Pi 5 directly. The four-pin PoE header moved. Raspberry Pi [described a Pi 5 design](https://www.raspberrypi.com/news/designing-the-poe-hat-for-raspberry-pi-5-compact-efficient-power-and-networking/) but a production mechanical drawing for that design could not be verified. The comparison below uses Waveshare’s own [G model](https://www.waveshare.com/wiki/PoE_HAT_%28G%29) and [H model](https://www.waveshare.com/wiki/PoE_HAT_%28H%29).

[![Pi 5 stack study with Waveshare G and H](poe-pi5-preview.png)](poe-pi5.png)

- **[G](../verification/poe-G.txt)** leaves 2.54 mm minimum J1 clearance at 16 mm between the boards. Use three shared fasteners and support the fourth Botaurus corner from the Pi with a separate appropriately sized post. The vendor model’s GPIO axes differ by up to 0.123 mm after aligning the mounting holes. Fit the connector before tightening screws. Verify the separate post, host and cooler clearances on hardware.
- **[H](../verification/poe-H.txt)** shares four mounts. The narrowest clearance is 0.121 mm from the J1 housing to a nearby component. That is too tight to recommend at nominal 16 mm spacing. Raising the upper board to 17 mm gives 0.630 mm, or 17.5 mm gives 1.093 mm. It also reduces pin insertion by 1 or 1.5 mm respectively. Check the actual pin length first.

The calculation uses the repository’s illustrative 13.46 mm high, 5.08 mm wide J1 model. It checks the supplied STEP solids, shared mounting positions, idealised 5 mm diameter spacers and an uncut upper PCB envelope. The render omits the host, supports and male extensions to expose the gap. Check the hardware supplied with the actual PoE kit. Verify the ID bus and GPIO usage on the specific third-party revision. No claim of electrical compatibility follows from the mechanical check.

## Measuring either stack

1. With power disconnected, assemble the host and PoE board with their matching extensions and lower supports. Check all headers are fully seated and square.
2. Measure the exposed GPIO pin length from the top surface of the PoE PCB. Subtract the distance to the J1 opening, calculated as the desired upper gap minus actual socket height. Compare the result with the connector manufacturer’s minimum engagement and maximum insertion depth. Never use screws to pull connectors together.
3. Confirm tallest-part clearance including solder, cable exit and underside tolerances. Check all four supports and lateral airflow. The 16 mm in this study is the **additional gap** above the PoE PCB. Raspberry Pi’s direct-host spacer guidance alone cannot determine that gap.
4. Power from the intended PoE source. Budget for host, peripherals and transmitter together. At the radio’s [1.2 A class test condition](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=5), a 4 A supply leaves about 2.8 A for everything else, before margin. Confirm available PoE power, voltage at U2 and cooling before sustained TX. Follow the [PI bring-up checks](../README.md).

## Reproduce

Run from the PI folder. The supplier CAD files are external. Extract the STEP files from [Waveshare G](https://files.waveshare.com/wiki/PoE-HAT-%28G%29/PoE_HAT_G_3D.zip) and [Waveshare H](https://files.waveshare.com/wiki/PoE%20HAT%20%28H%29/PoE_HAT_%28H%29_3D.zip). Pass the actual paths to the commands below. The checks require CadQuery and sexpdata. The drawings use Python 3.10+, Pillow, sexpdata, Arial or DejaVu Sans, KiCad 10 and its STEP libraries.

```sh
python3 verification/poe.py G 'PoE HAT (G).step' > verification/poe-G.txt
python3 verification/poe.py H 'PoE HAT (H).step' > verification/poe-H.txt
python3 docs/fit/poe4.py
python3 docs/fit/poe5.py 'PoE HAT (G).step' 'PoE HAT (H).step'
```
