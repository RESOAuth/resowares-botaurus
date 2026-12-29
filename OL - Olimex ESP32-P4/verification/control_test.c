/* Run from OL with cc -std=c11 verification/control_test.c -o /tmp/control && /tmp/control */
#include <assert.h>
#include "../firmware/botaurus_p4.h"

struct model { uint8_t reg[4]; int until_error; };
static bool get(void *ctx, uint8_t addr, uint8_t reg, uint8_t *value) {
    struct model *m = (struct model *)ctx;
    assert(addr == 0x49 && (reg == 1 || reg == 3));
    if (--m->until_error == 0) return false;
    *value = m->reg[reg];
    return true;
}
static bool put(void *ctx, uint8_t addr, uint8_t reg, uint8_t value) {
    struct model *m = (struct model *)ctx;
    assert(addr == 0x49 && (reg == 1 || reg == 3));
    if (--m->until_error == 0) return false;
    assert((value & 0xfc) == (m->reg[reg] & 0xfc));
    m->reg[reg] = value;
    assert(!(m->reg[1] & ~m->reg[3] & 3));  /* neither control driven high */
    assert((m->reg[3] & 3) != 2);          /* CE off requires reset low */
    return true;
}
int main(void) {
    struct model m;
    botaurus_i2c bus = {&m, get, put};
    for (int spare = 0; spare < 16; ++spare) {
        m.reg[1] = (uint8_t)(0xf3 | ((spare & 3) << 2));
        m.reg[3] = (uint8_t)(0xf3 | (spare & 12));
        m.until_error = 100;
        assert(botaurus_enable(&bus) && (m.reg[3] & 3) == 1);
        assert(botaurus_reset(&bus, false) && (m.reg[3] & 3) == 3);
        assert(botaurus_reset(&bus, true) && (m.reg[3] & 3) == 1);
        assert(botaurus_reset(&bus, false) && (m.reg[3] & 3) == 3);
        assert(botaurus_disable(&bus) && (m.reg[3] & 3) == 0);
        assert(botaurus_enable(&bus) && (m.reg[3] & 3) == 1);
    }
    for (int fail = 1; fail <= 4; ++fail) {
        m.reg[1] = m.reg[3] = 0xff;
        m.until_error = fail;
        assert(!botaurus_enable(&bus) && m.until_error == 0);
    }
}
