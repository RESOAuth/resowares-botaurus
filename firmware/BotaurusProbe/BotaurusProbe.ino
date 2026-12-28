// Botaurus v0.1, RadioLib 8.0.0, Arduino ESP32-S3. No RF transmissions.
// Default test exercises reset only. Read the firmware notes before enabling SPI detection.
#include <SPI.h>
#include <Wire.h>
#include <RadioLib.h>
#include "BotaurusHal.h"

static_assert((A0 == 1 && A1 == 2 && A3 == 4 && SDA == 5 && SCL == 6 &&
               SCK == 7 && MISO == 8 && MOSI == 9) ||
              (A0 == 18 && A1 == 17 && A3 == 8 && SDA == 7 && SCL == 6 &&
               SCK == 36 && MISO == 37 && MOSI == 35), "Check Botaurus S3 variant and pins");

BotaurusHal botaurus(Wire);
Module wiring(&botaurus, A1, A0, BotaurusHal::ResetPin, A3);  // NSS, IRQ, RESET, BUSY
LR2021 radio(&wiring);

void setup() {
  Serial.begin(115200);
  pinMode(A0, INPUT);
  pinMode(A3, INPUT);
  pinMode(A1, OUTPUT);
  digitalWrite(A1, HIGH);
  if (!Wire.begin(SDA, SCL, 100000) || !botaurus.enableRadio()) {
    Serial.println("Check 3V3, pull-ups and U3 at 0x41");
    return;
  }
  SPI.begin(SCK, MISO, MOSI, A1);
  const int16_t resetResult = radio.reset();
  if (botaurus.ioFailed() || resetResult != RADIOLIB_ERR_NONE) {
    Serial.printf("Reset failed. I2C fault %d, RadioLib status %d\n", botaurus.ioFailed(), resetResult);
    return;
  }
  Serial.println("U3 reset sequence complete. BUSY low. SPI detection is separate.");
#if defined(BOTAURUS_CONFIRMED_NICERF_MHZ)
  // Use only after confirming this DIO/TCXO profile for your specific module.
  radio.irqDioNum = 9;
  radio.tcxoVoltage = RadioLibTCXOVoltage_t::Voltage3V3;
  ConfigLoRa_t config;
  config.frequency = RADIOLIB_UNIT_MEGA(BOTAURUS_CONFIRMED_NICERF_MHZ);
  const int16_t result = radio.begin(config);
  Serial.printf("RadioLib begin status %d, U3 I2C fault %d\n", result, botaurus.ioFailed());
#endif
}

void loop() { delay(1000); }
