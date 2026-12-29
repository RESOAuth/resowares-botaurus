#pragma once
#include <stdbool.h>
#include <stdint.h>

/* Botaurus-OL v0.1, Olimex ESP32-P4-DevKit Rev F. Explicit GPIO matrix. */
#define BOTAURUS_SCK       9
#define BOTAURUS_MOSI     14
#define BOTAURUS_MISO     15
#define BOTAURUS_NSS      11
#define BOTAURUS_IRQ      18
#define BOTAURUS_BUSY     12
#define BOTAURUS_SDA       7
#define BOTAURUS_SCL       8
#define BOTAURUS_INITIAL_SPI_HZ 1000000
#define BOTAURUS_INITIAL_I2C_HZ 100000

/* TCA9537 port masks, never ESP32 GPIO numbers. */
#define BOTAURUS_EXP_ADDR   0x49u
#define BOTAURUS_EXP_OUTPUT 0x01u
#define BOTAURUS_EXP_CONFIG 0x03u
#define BOTAURUS_EXP_CE     0x01u
#define BOTAURUS_EXP_RESET  0x02u
#define BOTAURUS_EXP_P2     0x04u
#define BOTAURUS_EXP_P3     0x08u

/* Callbacks take a 7-bit address. Return true only on a successful transfer.
 * Serialize all access to U3 across each operation, including other port users.
 * Keep both low-bit latches at zero. Config bit 1 releases a pin as input.
 * Never drive CE high against the module pull-up. */
typedef struct {
    void *ctx;
    bool (*read)(void *ctx, uint8_t addr, uint8_t reg, uint8_t *value);
    bool (*write)(void *ctx, uint8_t addr, uint8_t reg, uint8_t value);
} botaurus_i2c;

static inline bool botaurus_exp_update(const botaurus_i2c *bus,
                                       uint8_t reg, uint8_t mask, uint8_t bits) {
    uint8_t old;
    if (!bus->read(bus->ctx, BOTAURUS_EXP_ADDR, reg, &old)) return false;
    const uint8_t next = (uint8_t)((old & ~mask) | (bits & mask));
    return old == next || bus->write(bus->ctx, BOTAURUS_EXP_ADDR, reg, next);
}

/* Both supplies must be present. Assert RESET and release CE.
 * Wait for regulator startup and the reset pulse before releasing RESET. */
static inline bool botaurus_enable(const botaurus_i2c *bus) {
    const uint8_t mask = BOTAURUS_EXP_CE | BOTAURUS_EXP_RESET;
    return botaurus_exp_update(bus, BOTAURUS_EXP_OUTPUT, mask, 0) &&
           botaurus_exp_update(bus, BOTAURUS_EXP_CONFIG, mask, BOTAURUS_EXP_CE);
}

/* After successful enable. Reinitialise on any bus or expander reset. */
static inline bool botaurus_reset(const botaurus_i2c *bus, bool asserted) {
    return botaurus_exp_update(bus, BOTAURUS_EXP_OUTPUT, BOTAURUS_EXP_RESET, 0) &&
           botaurus_exp_update(bus, BOTAURUS_EXP_CONFIG, BOTAURUS_EXP_RESET,
                               asserted ? 0 : BOTAURUS_EXP_RESET);
}

/* First stop SPI and drive NSS, MOSI and SCK low. Leave MCU inputs high-Z.
 * Assert RESET before sinking CE. U3 needs 3V3 to hold the module off. */
static inline bool botaurus_disable(const botaurus_i2c *bus) {
    const uint8_t mask = BOTAURUS_EXP_CE | BOTAURUS_EXP_RESET;
    return botaurus_exp_update(bus, BOTAURUS_EXP_OUTPUT, mask, 0) &&
           botaurus_exp_update(bus, BOTAURUS_EXP_CONFIG, BOTAURUS_EXP_RESET, 0) &&
           botaurus_exp_update(bus, BOTAURUS_EXP_CONFIG, BOTAURUS_EXP_CE, 0);
}
