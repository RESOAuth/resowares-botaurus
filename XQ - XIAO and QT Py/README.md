# RESOWares Botaurus-XQ v0.1

A four-layer breadboard carrier for a [NiceRF LoRa2021F33-2G4](https://www.nicerf.com/lora-module/lora2021f33-2g4.html) and either a **Seeed Studio XIAO ESP32S3** or an **Adafruit QT Py ESP32-S3**. Both modules face up. A TCA9537 controls CE and RESET over the shared 3.3 V Qwiic bus, leaving D2, TX and RX available.

[KiCad project](design/) · [Schematic](assembly/native/Schematic.pdf) · [Fabrication drawing](manufacturing/native/Fabrication.pdf) · [Top assembly](assembly/native/Top.pdf) · [Fit template](assembly/native/Assembly.pdf#page=2) · [RadioLib probe](firmware/)

[![Botaurus-XQ bare and fitted views](docs/SMA-Overview-preview.png)](docs/SMA-Overview.png)

[Angled assembly](docs/SMA-Assembly.png) · [Rear with headers](docs/renders/headers.png) · [Bare front](docs/renders/bare-modules.png) · [Bare rear](docs/renders/bare-headers.png)

**Supplied with the [SMA breakaway](docs/SMA.md) attached.** The PCB measures 40 × 88.50 mm overall and 40 × 70 mm after separation and edge dressing. The bracket contacts carry ground only. Fit a coax lead for each antenna.

## MCU mounting

Each of the 14 U1 socket holes shares one continuous exposed front pad with its matching J1 or J2 header hole. The two extra header pins for P2 and P3 remain separate. All holes retain their original positions. The standard build uses sockets. The [flush XIAO ESP32-C5 fit](docs/renders/hybrid.png) is a CAD trial. Check underside clearance on hardware before fitting it.

The 5.5 mm square opening has rounded corners and gives access to the battery pads on the XIAO ESP32-C5 and RP2350. The XIAO ESP32-S3 pads fall outside the opening. On the [C5 schematic](https://files.seeedstudio.com/wiki/XIAO_ESP32C5/res/Seeed_Studio_XIAO_ESP32C5.zip), the 5 V pin connects to USB VBUS. Battery power alone leaves the default 5 V radio feed unpowered.

## Four-layer board

The [copper plots](docs/routing/) show L2 ground and L3 power distribution. SCK runs on L4 to J4.7 and continues on L1 to the radio. MOSI, MISO and IRQ stay on L1. NSS runs on L4 between U1.2 and J4.6. Four vias on the MCU side of JP1 join the L3 and L4 VBUS pours. Four vias on the radio side connect JP1 to the L3 radio supply. A 15 × 15 mm opening in the front solder mask exposes ground beneath the radio. The stencil leaves the square clear.

[![Four aligned layers](docs/routing/Copper-preview.png)](docs/routing/Copper.png)

[Offline layer viewer](docs/routing/Copper.html) · [Inverted copper](docs/routing/Copper-Inverted.png) · [4 × 4 grid](docs/routing/4x4.png) · [Inverted grid](docs/routing/4x4-Inverted.png)

## PCBWay package

| Download | Contents | Status |
| --- | --- | --- |
| [Botaurus-XQ v0.1 SMD](manufacturing/packages/RESOWares_Botaurus_XQ_0.1_SMD.zip) | Fabrication ZIP, front stencil, SMT BOM, placements, schematic and drawings | Prototype review |

This package covers one XIAO carrier. See the [separate nine-board panel plan](../panel/). Unpack the package and use the inner fabrication ZIP for the bare PCB. The [assembly guide](assembly/) covers the ten reflow parts, hand-soldered U2, sockets and headers. Send the [assembly notes](assembly/Assembly-notes.txt) with the order to request pre-tinning on all 18 U2 edge pads. [ERC, DRC and schematic parity passed](verification/). Physical fit, RF performance and power under load remain untested. Confirm the [radio variant, antenna connections and underside cooling](manufacturing/#radio-footprint) before ordering.

## First use

**Use one 5 V source with JP1 closed.** For an independent radio supply, disconnect all power, cut JP1 on the carrier and verify isolation before connecting USB and external 5 V. See [power choices](assembly/#power-choices) for each host.

Connect SCK, MISO and MOSI through the MCU hardware SPI peripheral. Use D1/A1 for NSS, D0/A0 for IRQ and D3/A3 for BUSY. The expander at 0x49 controls CE on P0 and RESET on P1. J1 and J2 bring out the spare ports P2 and P3. Start with the [reset probe](firmware/) and [first-power checks](assembly/#first-firmware-checks).

[Bare front and rear](docs/SMA-Overview.png) · [QT Py option](docs/renders/qtpy.png) · [Component values](docs/renders/components.png) · [Copper and ground](docs/routing/) · [Pinout](#pinout)

## Mounting

The four 3.3 mm unplated holes take M3 fasteners on a **33 × 58.30 mm** rectangular pattern. Both pairs sit 3.50 mm from the sides. The top pair sits 3.50 mm from USB and the bottom pair 8.20 mm from the dressed radio edge. Use screw heads and standoff faces up to 6 mm in diameter. Use standoffs high enough to clear the header tails. Leave screws and standoffs off when using the breadboard. Print [page 2 of the guide](assembly/native/Assembly.pdf) at actual size and measure its 50 mm scale bar before using the template.

## Breadboard fit

[Power and breadboard connections](assembly/native/Power.pdf)

Place the modules up, with USB at the top. Use a [standard breadboard](https://www.sparkfun.com/breadboard-full-size-bare.html) with five holes per bank, 2.54 mm pitch and a 7.62 mm centre gap. Count from the first occupied row. All four strips fit together without sharing a five-hole contact.

| Pair | Left | Right | Span | Parts |
| --- | --- | --- | ---: | --- |
| J1 and J2 beside MCU | B1–B8 | I1–I8 | 22.86 mm | 2 × 1×8 male |
| J3 and J4 beside radio | A14–A21 | J14–J21 | 27.94 mm | 2 × 1×8 male |
| U1 sockets on the carrier | | | 15.24 mm | 2 × 1×7 female |

The rectangular board covers A to J along both modules. Prewire low jumpers before insertion, or use stacking headers with suitable tail lengths for top access. Match the four installed heights. Check the fit of the wider board against side power rails, neighbouring parts and your jumpers.

## Qwiic and pull-ups

J5 is a side-entry [Qwiic](https://www.sparkfun.com/qwiic) connector. With USB at the top, the cable exits left. From the USB end, pins 1–4 are **GND, 3.3 V, SDA, SCL**. The fitted MCU supplies 3.3 V even when JP1 is cut. Keep accessory current within the regulator's remaining capacity. Do not inject power through J5 or connect a sensor with pull-ups to 5 V.

**R2 and R3 are fitted 4.7 kΩ 0603 resistors** to 3.3 V. The expander works without any accessory pull-ups. Start at 100 kHz. Using [TI’s rise-time formula](https://www.ti.com/lit/an/slva689/slva689.pdf), a single 4.7 kΩ ±1% pull-up per line allows about 248 pF at 100 kHz or 74 pF at 400 kHz at the high end of its tolerance. These are calculated limits. Include all cable, device and board capacitance. Check rise time and sink current with the intended accessories because their pull-ups add in parallel. Reserve 0x49 on this bus.

[![U3 copper and black solder mask dimensions](docs/routing/U3.png)](docs/routing/U3.svg)

U3 is the **TI TCA9537DGSR** in VSSOP-10. R4 holds its reset input high through 4.7 kΩ. R5 pulls up the separate radio RESET through 100 kΩ when P1 releases it. Pin 7 (INT) is unused. The [PCBWay notes](manufacturing/#u3-and-black-solder-mask) cover the 0.50 mm pitch and stencil.

![Fitted SMD pull-ups, expander and header ends](docs/renders/pullups.png)

**R1 biases NSS high at boot** above Qwiic. A 100 kΩ 0603 draws about 33 µA at 3.3 V when NSS is held low. Holding RESET low adds about 33 µA through R5. Using 4.7 kΩ here would draw about 702 µA during the [NiceRF CE shutdown sequence](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=6). The larger value is a prototype choice. Verify the high level at the radio during reset, especially with a breadboard attached. Firmware must drive NSS actively during SPI.

Reflow the small parts and pre-tin the radio edge pads together. Hand solder U2 after checking alignment. C5 beside U3 uses the same 100 nF 0805 part as C4. C3 provides 47 µF on the radio supply. C1 and C2 are outlined spare 1210 positions with no stencil openings. Leave them empty.

## Power

[Jumper copper](docs/routing/JP1-JP2.png) · [Rear markings](docs/routing/JP1-JP2-rear.png)

| Radio VCC | JP1 | JP2 |
| --- | --- | --- |
| Host 5 V, factory default | Intact | Open |
| Separate regulated supply at J3.1, ground at J3.2 | Cut | Open |
| Host 3.3 V, subject to available current and radio requirements | Cut | Bridged |

**Never close both links.** Disconnect all power, cut JP1 and check isolation with a meter before applying a separate supply or bridging JP2. Leave the radio VCC header undriven whenever either link is closed. Remove any JP2 solder and check the gap before restoring JP1. Grounds stay common. The expander and Qwiic always use host 3.3 V.

J2.1 stays directly connected to the host 5 V pin. J3.1 follows the selected radio VCC. There is no source protection on the carrier.

**Use a single source with JP1 closed.** The [XIAO battery pads](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/#battery-usage) supply no 5 V boost. The [QT Py ESP32-S3](https://learn.adafruit.com/adafruit-qt-py-esp32-s3/pinouts) has an onboard USB diode rated for 1 A peak, with about 500 mA recommended. Use [separate power](assembly/#power-choices) for full-power radio transmission with QT Py. Leave the QT Py's own protection jumper alone.

[NiceRF](https://www.nicerf.com/lora-module/lora2021f33-2g4.html) lists transmit current approaching 1.2 A for 433 MHz at 5 V. Use a supply rated for both modules and short connections directly to the pins. Keep transmit current out of the breadboard strips. Fit the correct antennas or rated 50 ohm loads before transmitting.

## Pinout

![Rear pad names and radio connections](docs/renders/rear-map.png)

**Read the rear with USB at the top.** The XIAO name is closest to each U1 socket pad, so the order of the paired legends reverses across the board. The centre table maps XIAO pins and expander ports in **MCU** to radio functions in **FUNC**. The tee shows how JP1 (5 V) and JP2 (3.3 V) feed VCC. Leave JP1 closed by default. Cut JP1 before bridging JP2. **R** marks the on-board pull-ups on NSS, SDA and SCL. The asterisks on `SDA*` and `SCL*` identify the I²C bus shared by Qwiic and the expander. The final two rows show EXP P0 for CE and EXP P1 for RESET. The radio header labels identify radio pins. [Rear view](docs/renders/headers.png)

**Header pinout** - Pin 1 is nearest USB. The MCU and radio pin names appear on the rear only. Choose the matching MCU in firmware. These assignments follow the Arduino ESP32 definitions for [XIAO](https://github.com/espressif/arduino-esp32/blob/master/variants/XIAO_ESP32S3/pins_arduino.h), [QT Py 8 MB](https://github.com/espressif/arduino-esp32/blob/master/variants/adafruit_qtpy_esp32s3_nopsram/pins_arduino.h) and [QT Py 4 MB with PSRAM](https://github.com/espressif/arduino-esp32/blob/master/variants/adafruit_qtpy_esp32s3_n4r2/pins_arduino.h).

| Header | XIAO / GPIO | QT Py / GPIO | Use |
| --- | --- | --- | --- |
| J1.1 | D0 / 1 | A0 / 18 | IRQ ← U2.18 |
| J1.2 | D1 / 2 | A1 / 17 | NSS → U2.13 |
| J1.3 | D2 / 3 | A2 / 9 | Free. Keep XIAO GPIO3 undriven at reset. |
| J1.4 | D3 / 4 | A3 / 8 | BUSY ← U2.14 |
| J1.5 | D4 / 5 | SDA / 7 | J5.3 and U3.9 SDA |
| J1.6 | D5 / 6 | SCL / 6 | J5.4 and U3.8 SCL |
| J1.7 | D6 / 43 | TX / 5 | UART TX |
| J1.8 | P2 | P2 | Expander U3.3 |
| J2.1 | 5V | 5V | Host 5 V, directly connected to U1.14 |
| J2.2 | GND | GND | Common return |
| J2.3 | 3V3 | 3V3 | MCU regulator output and J5.2 |
| J2.4 | D10 / 9 | MO / 35 | MOSI → U2.15 |
| J2.5 | D9 / 8 | MI / 37 | MISO ← U2.16 |
| J2.6 | D8 / 7 | SCK / 36 | SCK → U2.12 |
| J2.7 | D7 / 44 | RX / 16 | UART RX |
| J2.8 | P3 | P3 | Expander U3.4 |

Use default Arduino `Wire` at J5. The [QT Py onboard STEMMA QT connector](https://learn.adafruit.com/adafruit-qt-py-esp32-s3/pinouts) uses `Wire1` on GPIO41 and GPIO40. Both connectors can operate independently. Set NSS high before SPI and keep it high when idle. P2 and P3 use I²C register access. Do not attach competing drivers to CE, RESET, IRQ or SPI.

### Radio headers

Read both strips from the USB end. Pins are direct taps. Avoid a second SPI master on an installed XIAO. Pads 9 and 10 remain isolated for the antenna configuration described in the [fabrication notes](manufacturing/#radio-footprint).

| Pin | J3 left | U2 pad | J4 right | U2 pad |
| ---: | --- | ---: | --- | ---: |
| 1 | VCC (selected supply) | 1 | IRQ | 18 |
| 2 | GND | 2 | RESET | 17 |
| 3 | GND | 3 | MISO | 16 |
| 4 | GND | 4 | MOSI | 15 |
| 5 | CE | 5 | BUSY | 14 |
| 6 | GND | 6 | NSS | 13 |
| 7 | GND | 7 | SCK | 12 |
| 8 | GND | 8 | GND | 11 |

## Development

[Install the tools](docs/development.md) and edit the [KiCad project](design/RESOWares-Botaurus-XQ.kicad_pro). The project includes local symbols, footprints and illustrative STEP models.

| Command | Result |
| --- | --- |
| `make setup` | Create a Python environment and install the drawing and geometry dependencies |
| `make open` | Open the project in KiCad |
| `make check` | Check the schematic, saved and refilled boards, pin map, copper, silkscreen and jumpers |
| `make previews` | Render bare and fitted boards |
| `make pcbway` | Update the XQ review package and native plots |

This is a new circuit and layout organised after [RESOAuth's RESOWares Fulmar v0.1](https://github.com/RESOAuth/resowares-fulmar/tree/v0.1). The project settings, workflow and documentation structure are adapted from that work, © 2026 RESOAuth. Shared under [CC BY-SA 4.0](../LICENSE). See [credits and third-party files](docs/development.md#credits).
