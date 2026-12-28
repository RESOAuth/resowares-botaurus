#pragma once
#include <Wire.h>
#include <RadioLib.h>
#include <hal/Arduino/ArduinoHal.h>

// Botaurus v0.1. Use a single owner for TCA9536 register updates.
// Bits 0 and 1 are handled as low or released, never driven high.
class BotaurusHal : public ArduinoHal {
 public:
  static constexpr uint32_t ResetPin = 0x10000UL;  // virtual pin for Module only
  explicit BotaurusHal(TwoWire& bus)
      : ArduinoHal(SPI, SPISettings(1000000, MSBFIRST, SPI_MODE0)), bus_(bus) {}

  // Call once with both supplies present, before radio.begin().
  // Assert P1 and release P0. RadioLib's reset sequence subsequently releases P1.
  bool enableRadio() {
    failed_ = false;
    if (!update(Output, CE | RST, 0)) return false;
    if (!update(Direction, CE | RST, CE)) return false;
    delay(10);  // bench starting margin for the module's internal regulator
    return true;
  }

  // Quiesce SPI and set all host-driven radio lines low before disabling CE.
  bool disableRadio() {
    return update(Output, CE | RST, 0) && update(Direction, RST, 0)
        && update(Direction, CE, 0);
  }

  bool ioFailed() const { return failed_; }

  void pinMode(uint32_t pin, uint32_t mode) override {
    if (pin != ResetPin) {
      ArduinoHal::pinMode(pin, mode);
    } else if (mode == GpioModeOutput) {
      update(Output, RST, 0);
    } else {
      update(Direction, RST, RST);
    }
  }

  void digitalWrite(uint32_t pin, uint32_t value) override {
    if (pin == ResetPin) {
      update(Direction, RST, value == GpioLevelLow ? 0 : RST);
    } else {
      ArduinoHal::digitalWrite(pin, value);
    }
  }

 private:
  static constexpr uint8_t Address = 0x41, Output = 0x01, Direction = 0x03;
  static constexpr uint8_t CE = 1u << 0, RST = 1u << 1;
  TwoWire& bus_;
  bool failed_ = false;

  bool update(uint8_t reg, uint8_t mask, uint8_t bits) {
    if (failed_) return false;
    bus_.beginTransmission(Address);
    bus_.write(reg);
    if (bus_.endTransmission(false) != 0 ||
        bus_.requestFrom(Address, static_cast<uint8_t>(1)) != 1) {
      failed_ = true;
      return false;
    }
    const int previous = bus_.read();
    if (previous < 0) {
      failed_ = true;
      return false;
    }
    const uint8_t next = (previous & ~mask) | (bits & mask);
    if (next != previous) {
      bus_.beginTransmission(Address);
      bus_.write(reg);
      bus_.write(next);
      failed_ = bus_.endTransmission() != 0;
    }
    return !failed_;
  }
};
