# Botaurus-XQ v0.1 with RadioLib

The [Arduino probe](BotaurusProbe/BotaurusProbe.ino) exercises U3 and the LR2021 hardware reset path without transmitting. [BotaurusHal.h](BotaurusProbe/BotaurusHal.h) is the reusable part. This example targets RadioLib 8.0.0 and the ESP32-S3 hosts listed below.

## How it works

RadioLib’s [chip detection loop](https://github.com/jgromes/RadioLib/blob/8.0.0/src/modules/LR2021/LR2021.cpp#L725-L749) invokes [hardware reset](https://github.com/jgromes/RadioLib/blob/8.0.0/src/modules/LR11x0/LR_common.cpp#L87-L107) on each attempt. The stock Arduino pin calls cannot directly drive a TCA9537 port. The [custom HAL constructor](https://github.com/jgromes/RadioLib/blob/8.0.0/src/Module.h#L153) lets the probe map a virtual RESET pin to P1 while keeping SPI, NSS, IRQ and BUSY native. No upstream source edits are required.

Use the main Wire bus at 100 kHz. U3 has the fixed address 0x49. Call `enableRadio()` before the first reset or begin. The HAL pulls P1 low and releases P0, then RadioLib releases P1 as part of the reset pulse. The output latch stays low and the direction selects low or release. R5 pulls the released RESET line up to 3.3 V. R4 holds U3’s separate reset input high. INT is disconnected. Register writes preserve P2 and P3. If you leave their header pins unused, configure them as outputs after checking for external drivers or add external bias. Keep I²C access out of interrupts. Serialise all writes to U3 if sharing it across tasks.

Check `ioFailed()` alongside each RadioLib result because its GPIO write callback cannot return an I²C error. A bus error invalidates the radio state. Stop operations and restore the bus before reinitialising. Before using `disableRadio()`, follow the [shutdown instructions](../assembly/#first-firmware-checks), including stopping SPI and holding host output pins low. A 3.3 V supply must remain on for the expander to hold CE low.

| Host | NSS / A1 | IRQ / A0 | BUSY / A3 | SDA, SCL | SCK, MISO, MOSI |
| --- | ---: | ---: | ---: | --- | --- |
| XIAO ESP32S3 | 2 | 1 | 4 | 5, 6 | 7, 8, 9 |
| QT Py ESP32-S3 | 17 | 18 | 8 | 7, 6 | 36, 37, 35 |

## Build and interpret the result

From this directory, `pio run` builds the three environments in [platformio.ini](platformio.ini). Alternatively open the sketch in the Arduino IDE with RadioLib 8.0.0 installed. Select the matching board. The monitor speed is 115200. The example does not enter sleep or transmit. Follow the carrier [power guide](../assembly/#power-choices).

The default probe checks I²C transactions and BUSY after reset. **A low BUSY input alone cannot prove that a radio is present.** Check RESET at J4.2 and CE at J3.5 with a scope.

The optional `radio.begin()` branch uses a profile [reported for the NiceRF module](https://github.com/meshtastic/firmware/issues/11835) with IRQ on DIO9 and a 3.3 V TCXO. Verify both against the exact module and vendor demo before enabling it. The [NiceRF datasheet](https://www.nicerf.com/pdf/lora2021f33-2g4-2w-high-power-high-speed-multi-band-lr2021-wireless-communication-module-v1.3.pdf#page=5) assigns DIO5 to 2.4 GHz LNA control, while [RadioLib defaults](https://github.com/jgromes/RadioLib/blob/8.0.0/src/modules/LR2021/LR2021.h#L43-L83) use DIO5 for IRQ and 1.6 V for the TCXO. If the reported profile matches, define `BOTAURUS_CONFIRMED_NICERF_MHZ` as the module's sub-GHz frequency in MHz. A successful begin requires RadioLib status zero and no U3 fault. RadioLib 8.0.0 also checks for chip firmware version 1.24 during detection. Check that version if detection fails despite correct SPI responses.

The example leaves the PA, LNA and RF switch configuration to a verified module-specific profile. It does not qualify the radio for reception or transmission.

## Verification

The default reset probe and the optional begin branch were each compiled and linked for `seeed_xiao_esp32s3`, `adafruit_qtpy_esp32s3_nopsram` and `adafruit_qtpy_esp32s3_n4r2` using PlatformIO Espressif32 6.11.0, Arduino-ESP32 2.0.17 and the unmodified RadioLib 8.0.0 release source. No firmware was flashed. The library warns about USB CDC output across sleep. This probe stays awake.
