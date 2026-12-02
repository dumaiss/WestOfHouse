#include "kos.h"
#include "kos/gfx.h"
#include "scene_cache.h"
#include "resources.h"
#include "resource_names.h"
#include "consumer.h"
#include "render.h"
#include "zones.h"

/* Read only by this source's code (PRIVATE=scene_cache.c): the policy,
 * the slots and both hotspot tables (the shown pair's and the hidden
 * page's, which a flip swaps). */
#define NONE 0xFFu
#define TABLE_HEADER 8u
#define ROWS 159u
#define STEP_ROWS 16u
#define FILL_STEP 2048u
#define IMAGE_BYTES 40704u
/* Slot s holds 5 pages from 2000h + s * A000h; hotspot area a (a slot's,
 * or SCENE_SLOTS for a change's own) 512 bytes from 1800h. */
#define SLOT_AT(s) (0x2000ul + ((uint32_t)(s) << 15) + ((uint32_t)(s) << 13))
#define AREA_AT(a) (0x1800u + ((uint16_t)(a) << 9))
enum { EMPTY, FILLING, READY };
/* A fill: the hotspot record, the image's header, then its 2 KiB steps. */
enum { FILL_RECORD, FILL_IMAGE, FILL_PIXELS };

typedef struct {
    uint8_t image, scene;      /* the image; the scene row its hotspot area holds */
    uint8_t state, phase, age;
    uint16_t done;             /* pixel bytes read */
} slot_t;

static int cache;
static uint8_t scenes, rooms, title, ages;
static uint16_t prefetch_at;
static slot_t slots[SCENE_SLOTS];
/* The candidates: scene rows, distinct images, the first wanted most. */
static uint8_t candidate[SCENE_CANDIDATES], candidate_image[SCENE_CANDIDATES], candidates;
/* The shown pair's image (from a change: the target's) and the image the
 * change hides; the shown and the target scene rows. */
static uint8_t shown_image, prior_image, shown_scene, target_scene;
/* The hidden page: the image on it, its rows, its y base. */
static uint8_t hidden_image, hidden_rows;
static uint16_t hidden_y;
/* The slots' bytes reach the hidden page through one kept view. */
static struct gfx_xsrc source;
/* Hotspots: tables[active] is the shown pair's, the other the hidden
 * page's (spare_scene's). */
static whs_table_t tables[2];
static uint8_t bytes[2][WOH_HOTSPOT_BYTES];
static uint8_t active, spare_scene;

static void row_of(uint8_t scene, uint8_t *row)
{
    if (xread((unsigned int)cache, TABLE_HEADER + 3u * (uint16_t)scene, row, 3) != 3)
        row[0] = row[1] = 0, row[2] = NONE;
}

/* The room's row {room, first, states, prefetch count, prefetch offset}. */
static int room_of(uint8_t room, uint8_t *row)
{
    uint8_t lo = 0, hi = rooms, mid;
    while (lo < hi) {
        mid = (uint8_t)((lo + hi) >> 1);
        if (xread((unsigned int)cache, TABLE_HEADER + 3u * (uint16_t)scenes + 6u * (uint16_t)mid,
                  row, 6) != 6) return 0;
        if (row[0] == room) return 1;
        if (row[0] < room) lo = (uint8_t)(mid + 1u); else hi = mid;
    }
    return 0;
}

static uint8_t scene_of(uint16_t room, uint16_t state)
{
    uint8_t r[6], s[3], i;
    if (room > 255u || state > 255u || !room_of((uint8_t)room, r)) return NONE;
    for (i = 0; i < r[2]; ++i) {
        row_of((uint8_t)(r[1] + i), s);
        if (s[1] == state) return (uint8_t)(r[1] + i);
    }
    return NONE;
}

static void add(uint8_t scene)
{
    uint8_t s[3], i;
    row_of(scene, s);
    if (s[2] == NONE || s[2] == shown_image || candidates == SCENE_CANDIDATES) return;
    for (i = 0; i < candidates; ++i) if (candidate_image[i] == s[2]) return;
    candidate[candidates] = scene; candidate_image[candidates++] = s[2];
}

/* The list of `scene` (shown_image set): its room's neighbours, then the
 * room's other states. */
static void list_of(uint8_t scene)
{
    uint8_t s[3], r[6], i, p;
    candidates = 0;
    if (scene == NONE) return;
    row_of(scene, s);
    if (!room_of(s[0], r)) return;
    for (i = 0; i < r[3]; ++i) {
        if (xread((unsigned int)cache, prefetch_at + r[4] + ((uint16_t)r[5] << 8) + i, &p, 1) != 1)
            return;
        add(p);
    }
    for (i = 0; i < r[2]; ++i) if ((uint8_t)(r[1] + i) != scene) add((uint8_t)(r[1] + i));
}

static uint8_t slot_of(uint8_t image)
{
    uint8_t v;
    for (v = 0; v < SCENE_SLOTS; ++v) if (slots[v].state != EMPTY && slots[v].image == image) return v;
    return NONE;
}

static uint8_t rank_of(uint8_t image)
{
    uint8_t i;
    for (i = 0; i < candidates; ++i) if (candidate_image[i] == image) return i;
    return NONE;
}

/* A slot for candidate `k`: an empty one, else the oldest whose image no
 * candidate wants, else the lowest priority below k's; NONE when every
 * slot holds a candidate before k. */
static uint8_t victim(uint8_t k)
{
    uint8_t v, best = NONE, rank, worst = 0;
    for (v = 0; v < SCENE_SLOTS; ++v) if (slots[v].state == EMPTY) return v;
    for (v = 0; v < SCENE_SLOTS; ++v)
        if (rank_of(slots[v].image) == NONE &&
            (best == NONE || (uint8_t)(ages - slots[v].age) > (uint8_t)(ages - slots[best].age))) best = v;
    if (best != NONE) return best;
    for (v = 0; v < SCENE_SLOTS; ++v) {
        rank = rank_of(slots[v].image);
        if (rank > k && rank >= worst) { worst = rank; best = v; }
    }
    return best;
}

static void drop(uint8_t v)
{
    if (slots[v].state == FILLING) resources_cancel();
    slots[v].state = EMPTY;
}

static void release_view(void)
{
    gfx_upload_xmem_free(&source);
}

/* The scene row's hotspot record into area `a` (a card read). */
static void record(uint8_t a, uint8_t scene)
{
    uint8_t s[3];
    row_of(scene, s);
    release_view();
    if (resources_hotspots(s[0], s[1], AREA_AT(a)) < 0) (void)xwrite((unsigned int)cache, AREA_AT(a), "\0", 2);
}

/* Area `a`'s record (scene row `scene`'s) as the hidden page's table. */
static void spare_open(uint8_t a, uint8_t scene)
{
    uint8_t spare = active ^ 1u, s[3];
    uint16_t size = 0;
    whs_table_t *t = &tables[spare];
    memset(t, 0, sizeof(*t));
    spare_scene = scene;
    if (scene == NONE) return;
    row_of(scene, s);
    if (xread((unsigned int)cache, AREA_AT(a), &size, 2) != 2 || !size || size > WOH_HOTSPOT_BYTES ||
        xread((unsigned int)cache, AREA_AT(a) + 2u, bytes[spare], size) != (int)size ||
        !whs_open(t, bytes[spare], size) || !whs_matches(t, s[0], s[1]))
        memset(t, 0, sizeof(*t));
}

/* The hidden page's hotspots for `scene`, whose image is in slot `v`
 * (NONE: read for the change's own area). */
static void spare_for(uint8_t v, uint8_t scene)
{
    uint8_t a = v == NONE ? SCENE_SLOTS : v;
    if (v == NONE || slots[v].scene != scene) {
        record(a, scene);
        if (v != NONE) slots[v].scene = scene;
    }
    spare_open(a, scene);
}

/* One fill step of slot `v`. */
static int fill_step(uint8_t v)
{
    slot_t *slot = &slots[v];
    uint8_t s[3];
    const uint8_t *data;
    int n;
    row_of(slot->scene, s);
    if (slot->phase == FILL_RECORD) {
        record(v, slot->scene);
        slot->phase = FILL_IMAGE;
        return 1;
    }
    if (slot->phase == FILL_IMAGE) {
        if (resources_scene(s[0], s[1], SLOT_AT(v)) != 1) { slot->state = EMPTY; return 1; }
        slot->phase = FILL_PIXELS; slot->done = 0;
        return 1;
    }
    n = resources_step(0, FILL_STEP, &data);
    if (n > 0) resources_step_done();
    if (n <= 0) { slot->state = EMPTY; return 1; }
    slot->done += (uint16_t)n;
    if (slot->done >= IMAGE_BYTES) { slot->state = READY; slot->age = ++ages; }
    return 1;
}

static void fill_begin(uint8_t v, uint8_t k)
{
    uint8_t w;
    for (w = 0; w < SCENE_SLOTS; ++w) if (slots[w].state == FILLING) drop(w);
    slots[v].image = candidate_image[k]; slots[v].scene = candidate[k];
    slots[v].state = FILLING; slots[v].phase = FILL_RECORD;
}

/* Up to 16 rows of slot `v` onto the hidden page: one whole-row upload
 * from the cache (gfx_upload_xmem keeps its view for the page). */
static int stage_step(uint8_t v)
{
    uint8_t n = ROWS - hidden_rows;
    if (n > STEP_ROWS) n = STEP_ROWS;
    if (gfx_upload_begin(0, hidden_y + hidden_rows, 256, n) < 0 ||
        gfx_upload_xmem(&source, SLOT_AT(v) + ((uint32_t)hidden_rows << 8), (uint16_t)n << 8) !=
        (int)((uint16_t)n << 8) || gfx_upload_end() < 0) return -1;
    hidden_rows += n;
    if (hidden_rows == ROWS) release_view();
    return 0;
}

/* The hidden page starts to take `image`.  A function of its own: SDCC
 * 4.5 stores the compare's difference when this assignment follows the
 * compare inline. */
static void stage_begin(uint8_t image)
{
    hidden_image = image; hidden_rows = 0; spare_scene = NONE;
}

int scene_open(int handle)
{
    uint8_t header[TABLE_HEADER], v;
    if (handle < 1 || xread((unsigned int)handle, 0, header, TABLE_HEADER) != TABLE_HEADER) return -1;
    cache = handle;
    source.handle = (unsigned int)handle; source.zone = ZONE_STORY;
    scenes = header[4]; rooms = header[5];
    prefetch_at = TABLE_HEADER + 3u * (uint16_t)scenes + 6u * (uint16_t)rooms;
    for (v = 0; v < SCENE_SLOTS; ++v) slots[v].state = EMPTY;
    shown_image = shown_scene = target_scene = hidden_image = spare_scene = NONE;
    hidden_rows = 0; candidates = 0;
    return 0;
}

void scene_title(void)
{
    uint8_t start;
    if (!scenes) return;
    start = scene_of(180u, 1u);
    title = 1;
    list_of(start);
    /* The start pair first. */
    if (start != NONE) {
        uint8_t s[3], i;
        row_of(start, s);
        for (i = 0; i < candidates; ++i) if (candidate_image[i] == s[2]) return;
        if (candidates == SCENE_CANDIDATES) --candidates;
        memmove(candidate + 1, candidate, candidates);
        memmove(candidate_image + 1, candidate_image, candidates);
        candidate[0] = start; candidate_image[0] = s[2]; ++candidates;
    }
}

int scene_step(void)
{
    uint8_t k, v;
    if (!scenes) return 0;
    for (k = 0; k < candidates; ++k) {
        v = slot_of(candidate_image[k]);
        if (v == NONE) {
            v = victim(k);
            if (v == NONE) return 0;
            drop(v);
            fill_begin(v, k);
            return fill_step(v);
        }
        if (slots[v].state == FILLING) return fill_step(v);
        if (k || title) continue;
        if (hidden_image != candidate_image[0]) stage_begin(candidate_image[0]);
        if (hidden_rows < ROWS) {
            if (stage_step(v) < 0) { hidden_image = NONE; return 1; }
            if (hidden_rows == ROWS) spare_for(v, candidate[0]);
            return 1;
        }
        if (spare_scene != candidate[0]) { spare_for(v, candidate[0]); return 1; }
    }
    return 0;
}

int scene_change(uint16_t room, uint16_t state, uint16_t base)
{
    uint8_t scene, image, v, s[3];
    int result;
    title = 0;
    hidden_y = base;
    if (!scenes) {
        /* Without a table: the image straight from the card. */
        memset(&tables[active ^ 1u], 0, sizeof(whs_table_t));
        result = resources_scene(room, state, SLOT_AT(0));
        return result < 0 ? result : result ? SCENE_COLD : SCENE_NONE;
    }
    scene = scene_of(room, state);
    image = NONE;
    if (scene != NONE) { row_of(scene, s); image = s[2]; }
    prior_image = shown_image; shown_image = image; target_scene = scene;
    list_of(scene);
    /* A fill no candidate wants ends. */
    for (v = 0; v < SCENE_SLOTS; ++v)
        if (slots[v].state == FILLING && rank_of(slots[v].image) == NONE) drop(v);
    if (scene == NONE) {
        hidden_image = NONE; spare_open(0, NONE);
        return SCENE_NONE;
    }
    if (hidden_image == image && hidden_rows == ROWS) {
        if (spare_scene != scene) spare_for(slot_of(image), scene);
        return SCENE_STAGED;
    }
    v = slot_of(image);
    if (v != NONE && slots[v].state == READY) {
        slots[v].age = ++ages;
        hidden_image = image; hidden_rows = 0;
        while (hidden_rows < ROWS) {
            if (stage_step(v) < 0) { hidden_image = NONE; return -1; }
            woh_music_feed();
        }
        spare_for(v, scene);
        return SCENE_DRAWN;
    }
    /* Cold: the image into a victim slot (any fill ends: one read at a
     * time), uploaded by the caller as it reads. */
    for (v = 0; v < SCENE_SLOTS; ++v) if (slots[v].state == FILLING) drop(v);
    v = victim(0);
    if (v == NONE) v = 0;
    slots[v].state = EMPTY;
    hidden_image = NONE;
    spare_for(v, scene);
    woh_music_feed();          /* between the record's read and the image's */
    result = resources_scene(room, state, SLOT_AT(v));
    if (result <= 0) return result < 0 ? result : SCENE_NONE;
    slots[v].image = image; slots[v].state = FILLING; slots[v].phase = FILL_PIXELS;
    hidden_image = image; hidden_rows = 0;
    return SCENE_COLD;
}

void scene_cold_done(uint8_t complete)
{
    uint8_t v;
    if (!scenes) return;       /* no cache: no slots, no hotspot records */
    v = slot_of(hidden_image);
    if (v == NONE) return;
    if (complete) { slots[v].state = READY; slots[v].age = ++ages; hidden_rows = ROWS; }
    else { slots[v].state = EMPTY; hidden_image = NONE; }
}

void scene_flip(void)
{
    active ^= 1u;
    if (!scenes) return;
    /* The page the flip hides keeps the previous scene and its table. */
    hidden_image = prior_image; hidden_rows = prior_image == NONE ? 0 : ROWS;
    hidden_y ^= 256u;
    spare_scene = shown_scene; shown_scene = target_scene;
}

int scene_menu(menu_t *menu, uint16_t x, uint16_t y)
{
    whs_table_t *t = &tables[active];
    whs_region_t region;
    uint8_t i;
    if (!whs_hit(t, x, y, &region)) return 0;
    menu_open(menu, x, y, 0, menu->action_labels[0], menu->action_labels[1], menu->action_labels[2]);
    menu->count = region.action_count;
    for (i = 0; i < region.action_count; ++i) {
        if (!whs_action(t, &region, i, menu->action_labels[i], 9u, menu->commands[i], 81u)) {
            menu->open = 0; return 0;
        }
    }
    return 1;
}
