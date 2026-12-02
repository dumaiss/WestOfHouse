#ifndef WOH_RESOURCES_H
#define WOH_RESOURCES_H
#include "kos/reader.h"
/* One sealed KRES backing file; story and scene descriptors have independent
 * logical cursors.  The scene cache and the catalog cache are XMEM objects
 * (resources_cache, resources_catalog); without them the reads and lookups
 * go to the file. */
int resources_open(const char *path);
void resources_close(void);
int resources_story(kos_reader_t *reader);
/* The background music (a KonaOS PCM stream), or negative when the archive
 * carries none. */
int resources_music(kos_reader_t *reader);
/* The pair's image, read in steps (resources_step) into the scene cache
 * from `at`: 1 mapped, 0 no artwork for the pair, negative a bad payload. */
int resources_scene(uint16_t room, uint16_t state, uint32_t at);
/* The pair's hotspot record into the scene cache at `at`: its size (u16,
 * 0 without a record) then its bytes.  0, or negative without a cache. */
int resources_hotspots(uint16_t room, uint16_t state, uint16_t at);
/* Ends the image read in steps. */
void resources_cancel(void);
/* Title is the existing full-screen YJK KIMG resource. */
int resources_title(void);
/* The scene cache's object (before the title): its handle, or negative
 * without it. */
int resources_cache(void);
/* The catalog cache and the archive's scene table (after the title). */
int resources_catalog(void);
/* The open image's next pixels, at most `max` bytes (whole rows): the
 * count, 0 at the end, negative on an error.  *data points into the
 * cache's view (open until resources_step_done) or into `buffer` (256
 * bytes, used without a cache). */
int resources_step(uint8_t *buffer, uint16_t max, const uint8_t **data);
void resources_step_done(void);
#endif
