#include "kos.h"
#include "kos/gfx.h"
#include "kos/timer.h"
#include "gfx_border.h"
#include "render.h"
#include "layout.h"
#include "resources.h"
#include "scene_cache.h"

#define BG 0x01u
static const struct gfx_text_style narrative = {COLOR_TEXT, BG, 0, 0};
static const struct gfx_text_style amber = {COLOR_COMMAND, BG, 0, 0};
static const struct gfx_text_style command = {COLOR_COMMAND, BG, GFX_TEXT_CELL, 0};
static const struct gfx_text_style cursor = {BG, COLOR_COMMAND, GFX_TEXT_CELL, 0};
static const struct gfx_text_style hint = {6u, BG, GFX_TEXT_CELL, 0};
static const struct gfx_text_style menu_normal = {COLOR_TEXT, 2u, 0, 0};
static const struct gfx_text_style menu_selected = {BG, COLOR_COMMAND, 0, 0};
/* Palette indices belong to UI pixels (A set); scene pixels use YJK.
 * Sprites retain the SDK's fixed GRAPHIC 7 sprite colours. */
static const struct gfx_rgb ui_palette[7] = {
    {0,0,0}, {0,0,73}, {36,36,73}, {109,73,73},
    {255,182,0}, {255,255,146}, {182,182,73}
};
static const uint8_t row_y[PANEL_ROWS] = {161,169,177,185,193};
/* Keep the SDK's pinned 6x8 letters (including bottom-row descenders).
 * Its two CP850 arrow slots contain placeholders; define those two only. */
static const uint8_t glyphs[2][8] = {
    {0,4,0x0E,0x1F,0x1F,0,0,0},
    {0,0,0,0x1F,0x1F,0x0E,4,0}
};
static const uint8_t glyph_codes[2] = {0x1E,0x1F};
typedef struct { uint16_t calls; uint32_t total, maximum; } perf_t;
static perf_t metrics[PERF_COUNT];
static int timer_handle;
static uint8_t opened, scene_loaded;
static uint16_t last_room, last_state;
/* Two pages: the shown one and the stage.  A scene change builds the new
 * scene on the hidden page, the turn end draws the UI there and
 * render_present flips; the page a flip hides keeps the previous scene.
 * `ui_y` is the y base of every UI draw (the shown page, or the stage
 * until the flip).  The menu's save-under is page 0's (0, 212). */
static uint8_t shown, staged, menu_saved;
static uint16_t ui_y;
static uint8_t upload_buffer[256];
/* The prompt line as drawn: its command cells' characters, the inverse
 * (cursor) cell or 0xFF, the cell count and the page arrows.  A redraw
 * draws only the span of cells that differ (with the cursor's old cell),
 * the cursor and the arrows that changed; a new cell count, or anything else drawn over
 * the line, redraws it whole.  The line's text is GFX_TEXT_CELL: each
 * glyph writes its own cell only, so a run never touches a neighbour. */
static uint8_t prompt_drawn, prompt_cells, prompt_inverse, prompt_arrows;
static char prompt_line[40];

static uint32_t start(void)
{
    uint32_t now = 0;
    if (timer_handle > 0) (void)timer_now(timer_handle, &now);
    return now;
}
static void stop(uint8_t op, uint32_t before)
{
    uint32_t elapsed;
    if (timer_handle < 1) return;
    elapsed = start() - before;
    ++metrics[op].calls;
    metrics[op].total += elapsed;
    if (elapsed > metrics[op].maximum) metrics[op].maximum = elapsed;
}

int render_open(void)
{
    timer_handle = timer_open();
    if (gfx_open() < 0) return -1;
    opened = 1;
    return 0;
}

int render_game_screen(void)
{
    uint32_t before = start();
    uint8_t i;
    if (gfx_set_mode(GFX_MODE_256x212_YJK_YAE) < 0 ||
        gfx_set_palette(0,7u,ui_palette) < 0 || gfx_clear(BG) < 0 ||
        gfx_fill_rect(0,256,256,212,BG,GFX_OP_COPY) < 0) return -2;
    for (i = 0; i < 2u; ++i)
        if (gfx_font_set_glyph(GFX_FONT_6X8, glyph_codes[i], glyphs[i]) < 0) return -3;
    if (gfx_fill_rect(0,SCENE_HEIGHT,256,1,3u,GFX_OP_COPY) < 0 ||
        gfx_fill_rect(0,256u + SCENE_HEIGHT,256,1,3u,GFX_OP_COPY) < 0) return -4;
    prompt_drawn = 0; shown = staged = menu_saved = 0; ui_y = 0; scene_loaded = 0;
    stop(PERF_SETUP, before);
    return 0;
}

/* The image's pixels in steps of at most `max` bytes (whole rows), each
 * one whole-row upload at (0, y). */
static int upload_image(uint16_t y, uint16_t max)
{
    const uint8_t *data;
    int n;
    for (;;) {
        n = resources_step(upload_buffer,max,&data);
        if (n <= 0) return n;
        if (gfx_upload_begin(0,y,256,(uint16_t)n >> 8) < 0 ||
            gfx_upload_write(data,(uint16_t)n) != n || gfx_upload_end() < 0) {
            resources_step_done(); return -1;
        }
        resources_step_done();
        y += (uint16_t)n >> 8;
        woh_music_feed();
    }
}

/* No UI is drawn over the native title. It remains visible until the
 * controller receives the first decoded key.  Steps of 16 rows. */
int render_title(void)
{
    prompt_drawn = 0;
    if (resources_title() < 0 || gfx_set_mode(GFX_MODE_256x212_YJK) < 0 ||
        upload_image(0,4096u) < 0) return -1;
    if (gfx_wait() < 0) return -3;
    return gfx_display_enable(1);
}

/* A new pair on the hidden page (scene_change: staged already, uploaded
 * from the cache, or read here in steps of 8 rows), which the turn end's
 * UI draws and render_present then show.  The same pair: the shown page
 * stays. */
int render_scene(uint16_t room, uint16_t state)
{
    uint32_t before;
    uint16_t base;
    int result;
    if (scene_loaded && room == last_room && state == last_state) return 0;
    before = start();
    base = shown ? 0u : 256u;
    result = scene_change(room,state,base);
    if (result < 0) return -1;
    if (result == SCENE_COLD) {
        result = upload_image(base,2048u);
        scene_cold_done(result == 0);
        if (result < 0) return -3;
    } else if (result == SCENE_NONE && gfx_fill_rect(0,base,256,SCENE_HEIGHT,BG,GFX_OP_COPY) < 0) return -4;
    /* Missing/unbound artwork has no borrowed scene or hotspots. */
    scene_loaded = 1; last_room = room; last_state = state;
    staged = 1; ui_y = base; prompt_drawn = 0;
    stop(PERF_SCENE,before);
    return 0;
}

/* Show the staged page (after its UI is drawn): the flip at a vertical
 * blank. */
int render_present(void)
{
    if (!staged) return 0;
    staged = 0; shown ^= 1u; ui_y = shown ? 256u : 0u;
    scene_flip();
    if (gfx_show_page(shown) < 0) return -1;
    return gfx_display_enable(1);
}

int render_panel(const panel_t *p, uint8_t transition)
{
    const panel_page_t *page = panel_visible(p);
    uint32_t before = start();
    uint8_t row, length;
    int result = 0;
    if (gfx_fill_rect(0,ui_y + PANEL_TOP,256,PROMPT_TOP - PANEL_TOP,BG,GFX_OP_COPY) < 0) return -1;
    if (page) for (row = 0; row < page->rows; ++row) {
        result = gfx_text(2,ui_y + row_y[row],page->text[row],
                         page->color[row] == COLOR_COMMAND ? &amber : &narrative);
        if (result < 0) return result;
        if (row == PANEL_ROWS - 1u && page->continued) {
            length = (uint8_t)strlen(page->text[row]);
            if (gfx_text((uint16_t)(2u + ((uint16_t)(length + 1u) << 2) +
                                    ((uint16_t)(length + 1u) << 1)),ui_y + row_y[row],"[...]",&amber) < 0) return -1;
        }
    }
    (void)gfx_wait(); stop(transition ? PERF_PAGE : PERF_PANEL,before);
    return 0;
}

static int prompt_cell_run(uint8_t first, uint8_t n, const struct gfx_text_style *style)
{
    uint16_t x = (uint16_t)first;
    return gfx_text_n(14u + (x << 2) + (x << 1),ui_y + 203,prompt_line + first,n,style);
}

int render_prompt(const panel_t *p, uint8_t active)
{
    uint32_t before = start();
    uint8_t cells = panel_prompt_cells(p), offset = 0, amount, i, first = 0, last = 0,
            arrows = 0, inverse = 0xFFu, drawn;
    const char *c = p->command;
    char *s = prompt_line;
    if (p->cursor >= cells) offset = p->cursor - cells + 1u;
    amount = p->command_length - offset;
    if (amount > cells) amount = cells;
    if (active) inverse = p->cursor - offset;
    if (cells != 40u) {
        if (p->view) arrows |= 1u;
        if (p->view + 1u < p->count) arrows |= 2u;
    }
    drawn = prompt_drawn && cells == prompt_cells;
    /* The cells that differ from the line as drawn span first..last-1
     * (blank past the command); then the line is the new one. */
    c += offset;
    if (drawn) first = cells;
    for (i = 0; i < cells; ++i, ++s) {
        char want = i < amount ? *c++ : ' ';
        if (*s != want) {
            if (first > i) first = i;
            last = i + 1u;
            *s = want;
        }
    }
    if (!drawn) {
        if (gfx_fill_rect(0,ui_y + 202,256,10,BG,GFX_OP_COPY) < 0 || gfx_text(2,ui_y + 203,"> ",&command) < 0 ||
            prompt_cell_run(0,amount,&command) < 0) return -1;
        if (p->hint && cells == 24u && gfx_text(158,ui_y + 203,"(PgUp/PgDn)",&hint) < 0) return -1;
        prompt_arrows = 0; prompt_inverse = 0xFFu;
        prompt_drawn = 1; prompt_cells = cells;
    } else {
        /* The span takes the cursor's old cell; its command cells are
         * text, the blank cells past the command a fill. */
        if (prompt_inverse < cells && prompt_inverse != inverse) {
            if (first > prompt_inverse) first = prompt_inverse;
            if (last <= prompt_inverse) last = prompt_inverse + 1u;
        }
        i = last < amount ? last : amount;
        if (first < i && prompt_cell_run(first,i - first,&command) < 0) return -1;
        if (i < first) i = first;
        if (i < last) {
            uint16_t x = i, w = last - i;
            if (gfx_fill_rect(14u + (x << 2) + (x << 1),ui_y + 203,(w << 2) + (w << 1),8,BG,GFX_OP_COPY) < 0)
                return -1;
        }
    }
    if ((arrows ^ prompt_arrows) & 1u &&
        gfx_text(230,ui_y + 203,(arrows & 1u) ? "\036" : " ",&command) < 0) return -1;
    if ((arrows ^ prompt_arrows) & 2u &&
        gfx_text(242,ui_y + 203,(arrows & 2u) ? "\037" : " ",&command) < 0) return -1;
    if (inverse != 0xFFu && (inverse != prompt_inverse || (inverse >= first && inverse < last)) &&
        prompt_cell_run(inverse,1,&cursor) < 0) return -1;
    prompt_inverse = inverse; prompt_arrows = arrows;
    (void)gfx_wait(); stop(PERF_PROMPT,before); return 0;
}

/* The menu draws on the shown page over a save-under of its 56x37 area
 * at page 0's (0, 212), taken when it opens; hovers redraw it. */
int render_menu(const menu_t *m)
{
    uint8_t i;
    uint16_t top = ui_y + m->y, y = top + 2u;
    uint32_t before = start();
    prompt_drawn = 0;
    if (!menu_saved) {
        if (gfx_copy_rect(m->x,top,0,212,MENU_RESTORE_WIDTH,37) < 0) return -1;
        menu_saved = 1;
    }
    if (gfx_fill_rect(m->x+2u,top+2u,MENU_WIDTH,32,0,GFX_OP_COPY) < 0 ||
        gfx_fill_rect(m->x,top,MENU_WIDTH,32,2u,GFX_OP_COPY) < 0 ||
        gfx_rect(m->x,top,MENU_WIDTH,32,COLOR_TEXT,GFX_OP_COPY) < 0) return -1;
    for (i = 0; i < m->count; ++i, y += 9u) {
        if (gfx_fill_rect(m->x+1u,y,MENU_WIDTH-2u,9,i == m->selected ? COLOR_COMMAND : 2u,GFX_OP_COPY) < 0 ||
            gfx_text(m->x+4u,y,m->labels[i],i == m->selected ? &menu_selected : &menu_normal) < 0) return -1;
    }
    if (gfx_line(m->x+8u,top+32u,m->x+8u,top+36u,COLOR_TEXT,GFX_OP_COPY) < 0 ||
        gfx_line(m->x+8u,top+36u,m->x+12u,top+32u,COLOR_TEXT,GFX_OP_COPY) < 0) return -1;
    (void)gfx_wait(); stop(PERF_MENU_OPEN,before); return 0;
}

int render_menu_close(const menu_t *m)
{
    uint32_t before = start();
    int result = 0;
    prompt_drawn = 0;
    if (menu_saved) result = gfx_copy_rect(0,212,m->x,ui_y + m->y,MENU_RESTORE_WIDTH,37);
    menu_saved = 0;
    (void)gfx_wait(); stop(PERF_MENU_CLOSE,before); return result;
}
int render_pointer(int x, int y, uint8_t visible)
{
    return visible ? gfx_pointer_bordered(x,y) : gfx_pointer_hide();
}
void render_close(void)
{
    if (opened) { (void)gfx_pointer_hide(); gfx_close(); opened = 0; }
    if (timer_handle > 0) { close((unsigned int)timer_handle); timer_handle = 0; }
}
void render_performance(void)
{
    uint8_t i;
    for (i = 0; i < PERF_COUNT; ++i)
        printf("\rwoh-perf: op=%u calls=%u total_us=%lu max_us=%lu\r\n",(unsigned)i,
               (unsigned)metrics[i].calls,(unsigned long)timer_us(metrics[i].total),
               (unsigned long)timer_us(metrics[i].maximum));
}
