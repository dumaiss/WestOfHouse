#include "kos.h"
#include "kos/kres.h"
#include "kos/kres_konaos.h"
#include "kos/kimg.h"
#include "kos/gfx.h"
#include "resources.h"
#include "resource_names.h"

#include "resources_handles.h"
/* The caches are the target's (Zephyr-80 XMEM and views); the host
 * tests read through the file. */
#if defined(__SDCC)
#define WOH_CACHE 1
#include "zones.h"
#endif

/* Read only by this source's code (PRIVATE=resources.c). */
static kres_resource image;
static const char *archive_path;
/* The image read in steps (resources_step): its first byte past the KIMG
 * header, the bytes left. */
static uint32_t step_left;

#if WOH_CACHE
/* The scene cache: one XMEM object of CACHE_UNITS 8 KiB pages, page 0 the
 * archive's scene table (WST1, tools/assets/build.py scene_table) and
 * the hotspot areas, then the slots (scene_cache.c).  A load reaches it
 * through one view of the story zone (kres_xload), shown only while a
 * step's bytes are read, so the zone shows nothing of it between steps;
 * the table and a hotspot record are whole loads (kres_xget).  The
 * catalog cache is an object of its own, built in place through the
 * story zone.  Without either the reads are 256-byte kres_reads (the
 * caller's buffer) and the lookups binary searches of the catalog. */
#define CACHE_UNITS 11u
#define TABLE_AT_MOST 0x1800u
static int cache, catalog;
static struct kres_xload load;
static struct kres_xspan catalog_span;
static uint8_t loading;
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
    if (!path || !path[0]) {
        if (kos_exec_origin(resources_origin_path, sizeof resources_origin_path) > 0 &&
            kres_open(&resources_archive, resources_origin_path, KRES_OPEN_READ) == 0) {
            archive_path = resources_origin_path;
            return 0;
        }
        path = "WOH.KPR";
    }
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
#if WOH_CACHE
    if (cache > 0) (void)xfree((unsigned int)cache);
    if (catalog > 0) (void)xfree((unsigned int)catalog);
    cache = catalog = 0;
#endif
}

int resources_cache(void)
{
#if WOH_CACHE
    cache = xalloc(CACHE_UNITS, KOS_XMEM_FLAG_UNITS);
    return cache > 0 ? cache : -1;
#else
    return -1;
#endif
}

int resources_catalog(void)
{
#if WOH_CACHE
    uint32_t bytes;
    uint8_t magic[4];
    if (kres_catalog_bytes(&resources_archive, &bytes) < 0) return -1;
    catalog = xalloc((unsigned int)((bytes + 0x1FFFul) >> 13), KOS_XMEM_FLAG_UNITS);
    if (catalog < 1) { catalog = 0; return -1; }
    catalog_span.handle = (unsigned int)catalog; catalog_span.zone = ZONE_STORY;
    if (kres_cache_catalog(&resources_archive, &kres_span_xview, &catalog_span) < 0) return -1;
    /* The scene table: one load into the cache's page 0. */
    if (cache < 1 ||
        kres_xget(&resources_archive, WOH_SCENE_TABLE_RESOURCE, (unsigned int)cache, 0,
                  TABLE_AT_MOST, ZONE_STORY) < 4 ||
        xread((unsigned int)cache, 0, magic, 4) != 4 || memcmp(magic, "WST1", 4u)) return -1;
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

/* The image's pixels follow in resources_step: from `at` in the cache
 * when there is one.  1, or -1 when the cache's load cannot begin. */
static int step_begin(uint32_t length, uint32_t at)
{
    step_left = length;
#if WOH_CACHE
    loading = cache > 0 &&
              kres_xload_begin(&load, &image, KIMG_HEADER_SIZE, length, (unsigned int)cache, at,
                               ZONE_STORY, KRES_XLOAD_KEEP) == 0;
    if (cache > 0 && !loading) { step_left = 0; return -1; }
#else
    (void)at;
#endif
    return 1;
}

/* The pair's resource name with the extension `ext` ("img", "wht"). */
static void scene_name(char *name, uint16_t room, uint16_t state, const char *ext)
{
    memcpy(name, "room-", 5u); name += 5u;
    name = append_u16(name, room);
    memcpy(name, "-state-", 7u); name += 7u;
    name = append_u16(name, state);
    *name++ = '.';
    memcpy(name, ext, 4u);
}

int resources_scene(uint16_t room, uint16_t state, uint32_t at)
{
    char resource_name[32];
    struct kimg_header header;
    int result;
    step_end();
    (void)kres_rclose(&image);
    scene_name(resource_name, room, state, "img");
    result = kres_get(&resources_archive, resource_name, &image, KRES_OPEN_READ);
    if (result == -KOS_ENOENT) return 0;
    if (result < 0 ||
        read_full(&image, &header, KIMG_HEADER_SIZE) != KIMG_HEADER_SIZE ||
        memcmp(header.magic, "KIMG", 4u) || header.version != 1u ||
        header.mode != GFX_MODE_256x212_YJK_YAE || header.flags || header.palette_count ||
        header.width != 256u || header.height != 159u || header.payload_size != 40704ul ||
        image.used_bytes != 40720ul) return -1;
    return step_begin(40704ul, at);
}

int resources_hotspots(uint16_t room, uint16_t state, uint16_t at)
{
#if WOH_CACHE
    char resource_name[32];
    int size;
    if (cache < 1) return -1;
    scene_name(resource_name, room, state, "wht");
    size = kres_xget(&resources_archive, resource_name, (unsigned int)cache, at + 2u,
                     WOH_HOTSPOT_BYTES, ZONE_STORY);
    if (size < 0) size = 0;
    return xwrite((unsigned int)cache, at, &size, 2) == 2 ? 0 : -1;
#else
    (void)room; (void)state; (void)at;
    return -1;
#endif
}

void resources_cancel(void)
{
    step_end();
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
    return step_begin(54272ul, 0x2000ul) < 0 ? -1 : 0;
}

int resources_step(uint8_t *buffer, uint16_t max, const uint8_t **data)
{
    int result;
    uint16_t n;
    if (!step_left) { step_end(); return 0; }
#if WOH_CACHE
    if (loading) {
        result = kres_xload_show(&load, max, data);
        if (result <= 0) { step_end(); return result < 0 ? result : -KOS_EIO; }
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
