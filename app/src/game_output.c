#include "game.h"
#include "probe.h"
/* The story emits its own trailing '>'; the graphical prompt owns that
 * character. Delay one byte, removing only a final standalone prompt. */
/* `last` 0: none pending (the VM never outputs byte 0). */
static uint8_t last, line_start, last_at_start;
#if defined(__SDCC)
static uint8_t byte_now; /* the byte being output (game_output's scratch) */
#endif

#if defined(__SDCC)
/* The VM's output callback, the hot path of every printed byte: the
 * probe's count and djb2 hash (hash x 33 + byte), then the delayed byte
 * to the panel (panel_put).  sdcccall(1): HL = the panel, the channel
 * and the byte on the stack (removed here); A = ZVM_OK. */
typedef char output_bytes_at_19[__builtin_offsetof(woh_probe_t, output_bytes) == 19 ? 1 : -1];
typedef char output_hash_at_23[__builtin_offsetof(woh_probe_t, output_hash) == 23 ? 1 : -1];
zvm_error_t game_output(void *user, uint8_t channel, uint8_t byte) __naked
{
    (void)user; (void)channel; (void)byte;
    // clang-format off
    __asm
    ex  de,hl               ; DE = the panel
    ld  hl,#2
    add hl,sp
    ld  a,(hl)              ; the channel byte
    or  a
    jp  nz,09190$
    inc hl
    push de
    push hl                 ; the address of the byte
    ; ++output_bytes
    ld  hl,#_woh_probe + 19
    inc (hl)
    jr  nz,09101$
    inc hl
    inc (hl)
    jr  nz,09101$
    inc hl
    inc (hl)
    jr  nz,09101$
    inc hl
    inc (hl)
09101$:
    ; output_hash = output_hash x 33 + byte: the hash shifted left 5 (40 bits: 8 left, 3 right), plus it
    ld  de,(_woh_probe + 23)
    ld  hl,(_woh_probe + 25)
    ld  a,h
    ld  b,l
    ld  c,d
    ld  d,e
    ld  e,#0
    srl a
    rr  b
    rr  c
    rr  d
    rr  e
    srl a
    rr  b
    rr  c
    rr  d
    rr  e
    srl a
    rr  b
    rr  c
    rr  d
    rr  e
    ld  a,(_woh_probe + 23)
    add a,e
    ld  e,a
    ld  a,(_woh_probe + 24)
    adc a,d
    ld  d,a
    ld  a,l
    adc a,c
    ld  c,a
    ld  a,h
    adc a,b
    ld  b,a
    pop hl
    ld  a,(hl)              ; the byte
    ld  (_byte_now),a
    add a,e
    ld  e,a
    jr  nc,09102$
    inc d
    jr  nz,09102$
    inc c
    jr  nz,09102$
    inc b
09102$:
    ld  (_woh_probe + 23),de
    ld  (_woh_probe + 25),bc
    pop hl                  ; the panel
    ; the delayed byte to the panel
    ld  a,(_last)
    or  a
    jr  z,09103$
    call _panel_put         ; HL = the panel, A = the byte
09103$:
    ld  a,(_line_start)
    ld  (_last_at_start),a
    ld  a,(_byte_now)
    ld  (_last),a
    cp  #10
    ld  a,#0
    jr  nz,09104$
    inc a
09104$:
    ld  (_line_start),a
09190$:
    pop hl
    pop bc
    sub a,a
    jp  (hl)
    __endasm;
    // clang-format on
}
#else
zvm_error_t game_output(void *user, uint8_t channel, uint8_t byte)
{
    panel_t *panel = user;
    if (channel != ZVM_OUTPUT_NARRATIVE) return ZVM_OK;
    ++woh_probe.output_bytes;
    woh_probe.output_hash = (woh_probe.output_hash << 5) + woh_probe.output_hash + byte;
    if (last) panel_byte(panel, last);
    last = byte;
    last_at_start = line_start;
    line_start = byte == '\n';
    return ZVM_OK;
}
#endif

void game_output_finish(panel_t *panel)
{
    if (last && !(last == '>' && last_at_start)) panel_byte(panel, last);
    last = 0;
    line_start = 1;
}
