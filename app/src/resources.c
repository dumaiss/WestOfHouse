#include "kos.h"
#include "kos/kres.h"
#include "kos/kres_konaos.h"
#include "kos/kimg.h"
#include "kos/gfx.h"
#include "resources.h"
#include "resource_names.h"
#include "consumer.h"

#include "resources_handles.h"
/* The caches are the target's (Zephyr-80 Mk2 XMEM and views); the host
 * tests read through the file. */
#if defined(__SDCC) && defined(KOS_BOARD_MK2)
#define WOH_CACHE 1
#include "zones.h"
#endif

/* Read only by this source's code (PRIVATE=resources.c). The generated
 * bound is the largest declared WHT1 payload. */
static kres_resource image;
static const char *archive_path;
static whs_table_t hotspots;
static uint8_t hotspot_bytes[WOH_HOTSPOT_BYTES];
/* The image read in steps (resources_step): its first byte past the KIMG
 * header, the bytes left. */
static uint32_t step_left;

#if WOH_CACHE
/* The scene cache: one XMEM object of CACHE_UNITS 8 KiB pages, page 0 the
 * archive's scene table (WST1, tools/resources/build.py scene_table), then
 * slots of 5 pages.  A load reaches it through one view of the story zone
 * (kres_xload), opened and closed inside each step, so the zone shows
 * nothing of it between steps.  The catalog cache is an object of its
 * own.  Without either the reads are 256-byte kres_reads (the caller's
 * buffer) and the lookups binary searches of the catalog. */
#define CACHE_UNITS 11u
#define SLOT_AT 0x2000ul
#define TABLE_HEADER 8u
static int cache, catalog;
static struct kres_xload load;
static struct kres_xspan catalog_span;
static uint8_t loading, scenes, rooms;
#endif

/* KRES permits short logical reads. Keep every borrowed buffer resident and
 * complete the requested span before handing it to the decoder or renderer. */
static int read_full(kres_resource *resource, void *buffer, uint16_t size)
{
    uint16_t done = 0;
    int result;
    while (done < size) {
        result = kres_read(resource, (uint8_t *)buffer + done, size - done);
        if (result < 0) return result;
        if (!result) return -KOS_EIO;
        done += (uint16_t)result;
    }
    return (int)done;
}

static char *append_u16(char *out, uint16_t value)
{
    char digits[5];
    uint8_t count = 0;
    do {
        digits[count++] = (char)('0' + value % 10u);
        value /= 10u;
    } while (value && count < sizeof(digits));
    while (count) *out++ = digits[--count];
    return out;
}

int resources_open(const char *path)
{
    kres_install(&kres_io_konaos_read, 0);
    archive_path = path;
    return kres_open(&resources_archive, path, KRES_OPEN_READ);
}

static void step_end(void)
{
#if WOH_CACHE
    if (loading) (void)kres_load_cancel(&load.load);
    loading = 0;
#endif
    step_left = 0;
}

void resources_close(void)
{
    step_end();
    (void)kres_rclose(&image);
    (void)kres_rclose(&resources_story_res);
    (void)kres_rclose(&resources_music_res);
    if (resources_music_archive.opened) (void)kres_close(&resources_music_archive);
    if (resources_archive.opened) (void)kres_close(&resources_archive);
    memset(&hotspots, 0, sizeof(hotspots));
#if WOH_CACHE
    if (cache > 0) (void)xfree((unsigned int)cache);
    if (catalog > 0) (void)xfree((unsigned int)catalog);
    cache = catalog = 0; scenes = 0;
#endif
}

int resources_cache(void)
{
#if WOH_CACHE
    cache = xalloc(CACHE_UNITS, KOS_XMEM_FLAG_UNITS);
    return cache > 0 ? 0 : -1;
#else
    return -1;
#endif
}

int resources_catalog(void)
{
#if WOH_CACHE
    uint32_t bytes;
    uint8_t header[TABLE_HEADER];
    kres_resource table;
    int result;
    if (kres_catalog_bytes(&resources_archive, &bytes) < 0) return -1;
    catalog = xalloc((unsigned int)((bytes + 0x1FFFul) >> 13), KOS_XMEM_FLAG_UNITS);
    if (catalog < 1) { catalog = 0; return -1; }
    catalog_span.handle = (unsigned int)catalog; catalog_span.base = 0;
    if (kres_cache_catalog(&resources_archive, &kres_span_xmem, &catalog_span) < 0) return -1;
    /* The scene table: one direct read into the cache's page 0. */
    if (cache < 1 || kres_get(&resources_archive, WOH_SCENE_TABLE_RESOURCE, &table, KRES_OPEN_READ) < 0)
        return -1;
    result = table.used_bytes > SLOT_AT ? -1 :
             kres_xload_begin(&load, &table, 0, table.used_bytes, (unsigned int)cache, 0,
                              ZONE_STORY, 0);
    if (result == 0) result = kres_load_step(&load.load, (uint16_t)table.used_bytes);
    (void)kres_rclose(&table);
    if (result != (int)table.used_bytes ||
        xread((unsigned int)cache, 0, header, TABLE_HEADER) != TABLE_HEADER ||
        memcmp(header, "WST1", 4u) ||
        (uint16_t)(TABLE_HEADER + 3u * header[4] + 6u * header[5]) > table.used_bytes) return -1;
    scenes = header[4]; rooms = header[5];
    return 0;
#else
    return -1;
#endif
}

int resources_story(kos_reader_t *reader)
{
    int result = kres_get(&resources_archive, WOH_STORY_RESOURCE, &resources_story_res, KRES_OPEN_READ);
    /* The preload reads whole pages straight into their views. */
    return result < 0 ? result : kos_reader_from_kres_direct(reader, &resources_story_res);
}

int resources_music(kos_reader_t *reader)
{
#ifdef WOH_MUSIC_RESOURCE
    int result = kres_open(&resources_music_archive, archive_path, KRES_OPEN_READ);
    if (result < 0) return result;
    result = kres_get(&resources_music_archive, WOH_MUSIC_RESOURCE, &resources_music_res, KRES_OPEN_READ);
    /* One file read per staging refill, straight into the player's
     * resident buffer. */
    return result < 0 ? result : kos_reader_from_kres_direct(reader, &resources_music_res);
#else
    (void)reader;
    return -1;
#endif
}

/* 1 when the scene table lists (room, state), 0 when it does not, -1
 * without a table. */
static int table_lists(uint16_t room, uint16_t state)
{
#if WOH_CACHE
    uint8_t row[6], lo = 0, hi, mid, i;
    if (!scenes) return -1;
    if (room > 255u || state > 255u) return 0;
    hi = rooms;
    while (lo < hi) {
        mid = (uint8_t)((lo + hi) >> 1);
        if (xread((unsigned int)cache, (uint16_t)(TABLE_HEADER + 3u * scenes + 6u * mid), row, 6) != 6) return -1;
        if (row[0] == room) {
            for (i = 0; i < row[2]; ++i) {
                uint8_t s[3];
                if (xread((unsigned int)cache, (uint16_t)(TABLE_HEADER + 3u * (uint8_t)(row[1] + i)), s, 3) != 3)
                    return -1;
                if (s[1] == state) return 1;
            }
            return 0;
        }
        if (row[0] < room) lo = (uint8_t)(mid + 1u); else hi = mid;
    }
    return 0;
#else
    (void)room; (void)state;
    return -1;
#endif
}

/* The image's pixels follow in resources_step: from `at` in the cache
 * when there is one. */
static void step_begin(uint32_t length, uint32_t at)
{
    step_left = length;
#if WOH_CACHE
    loading = cache > 0 &&
              kres_xload_begin(&load, &image, KIMG_HEADER_SIZE, length, (unsigned int)cache, at,
                               ZONE_STORY, KRES_XLOAD_KEEP) == 0;
#else
    (void)at;
#endif
}

int resources_scene(uint16_t room, uint16_t state)
{
    uint8_t name_length;
    char resource_name[32];
    char *name_end;
    struct kimg_header header;
    kres_resource table;
    int listed = table_lists(room, state), result;
    step_end();
    memset(&hotspots, 0, sizeof(hotspots));
    (void)kres_rclose(&image);
    if (!listed) return 0;
    name_end = resource_name;
    memcpy(name_end, "room-", 5u); name_end += 5u;
    name_end = append_u16(name_end, room);
    memcpy(name_end, "-state-", 7u); name_end += 7u;
    name_end = append_u16(name_end, state);
    memcpy(name_end, ".img", 5u);
    result = kres_get(&resources_archive, resource_name, &image, KRES_OPEN_READ);
    if (result == -KOS_ENOENT && listed < 0) return 0;
    if (result < 0 ||
        read_full(&image, &header, KIMG_HEADER_SIZE) != KIMG_HEADER_SIZE ||
        memcmp(header.magic, "KIMG", 4u) || header.version != 1u ||
        header.mode != GFX_MODE_256x212_YJK_YAE || header.flags || header.palette_count ||
        header.width != 256u || header.height != 159u || header.payload_size != 40704ul ||
        image.used_bytes != 40720ul) return -1;
    /* A missing or malformed optional interaction table disables hotspots;
     * the image and normal keyboard/parser path remain available. */
    /* The manifest enforces matching .img/.wht base names. */
    name_length = (uint8_t)(name_end - resource_name + 4u);
    memcpy(resource_name + name_length - 3u, "wht", 4u);
    if (kres_get(&resources_archive, resource_name, &table, KRES_OPEN_READ) == 0) {
        if (table.used_bytes <= sizeof(hotspot_bytes) &&
            read_full(&table, hotspot_bytes, (uint16_t)table.used_bytes) == (int)table.used_bytes &&
            whs_open(&hotspots, hotspot_bytes, (uint16_t)table.used_bytes) &&
            !whs_matches(&hotspots, room, state))
            memset(&hotspots, 0, sizeof(hotspots));
        (void)kres_rclose(&table);
    }
    step_begin(40704ul, 0x2000ul);
    return 1;
}

int resources_title(void)
{
    struct kimg_header header;
    step_end();
    if (kres_get(&resources_archive, WOH_TITLE_RESOURCE, &image, KRES_OPEN_READ) < 0 ||
        read_full(&image, &header, KIMG_HEADER_SIZE) != KIMG_HEADER_SIZE ||
        memcmp(header.magic, "KIMG", 4u) || header.version != 1u ||
        header.mode != GFX_MODE_256x212_YJK || header.flags || header.palette_count ||
        header.width != 256u || header.height != 212u || header.payload_size != 54272ul ||
        image.used_bytes != 54288ul) return -1;
    step_begin(54272ul, 0x2000ul);
    return 0;
}

int resources_step(uint8_t *buffer, uint16_t max, const uint8_t **data)
{
    int result;
    uint16_t n;
    if (!step_left) { step_end(); return 0; }
#if WOH_CACHE
    if (loading) {
        result = kres_load_step(&load.load, max);
        if (result <= 0 || vopen(&load.view) < 0) { step_end(); return result < 0 ? result : -KOS_EIO; }
        *data = load.load.dst - result;
        step_left -= (uint16_t)result;
        return result;
    }
#endif
    n = max > 256u ? 256u : max;
    if (n > step_left) n = (uint16_t)step_left;
    result = read_full(&image, buffer, n);
    if (result != (int)n) { step_end(); return result < 0 ? result : -KOS_EIO; }
    *data = buffer;
    step_left -= n;
    return result;
}

void resources_step_done(void)
{
#if WOH_CACHE
    if (loading) {
        (void)vclose(&load.view);
        if (!step_left) step_end();
    }
#endif
}

int resources_menu(menu_t *menu, uint16_t x, uint16_t y)
{
    whs_region_t region;
    uint8_t i;
    if (!whs_hit(&hotspots, x, y, &region)) return 0;
    menu_open(menu, x, y, 0, menu->action_labels[0], menu->action_labels[1], menu->action_labels[2]);
    menu->count = region.action_count;
    for (i = 0; i < region.action_count; ++i) {
        if (!whs_action(&hotspots, &region, i, menu->action_labels[i], 9u, menu->commands[i], 81u)) {
            menu->open = 0; return 0;
        }
    }
    return 1;
}
