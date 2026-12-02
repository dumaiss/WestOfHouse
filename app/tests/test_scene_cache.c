/* The scene cache's policy (src/scene_cache.c) over the archive's scene
 * table, with the cache object, its views, the uploads and the resource
 * reads modelled here: candidates, eviction, cancel on a change, images
 * shared between pairs, staging and the flip, and the hotspot menu.  Not
 * modelled: timing, the card, the music. */
#include "kos.h"
#include "kos/gfx.h"
#include <assert.h>
#include <stdlib.h>
#include "../src/scene_cache.c"

#define PAGES 11u
static uint8_t object[PAGES * 8192u], vram[512][256];
static unsigned int opens, prepared, uploads, scene_reads, hotspot_reads, cancels;
static const char *hotspot_dir;
/* The fill or cold read: the pair, its offset in the object, bytes done. */
static uint16_t read_room, read_state;
static uint32_t read_at, read_done;
static uint8_t reading;

/* The music's feed (main.c): between load steps. */
void woh_music_feed(void) {}

int xread(unsigned int h, unsigned long at, void *dst, unsigned int n)
{ assert(h == 1 && at + n <= sizeof(object)); memcpy(dst, object + at, n); return (int)n; }
int xwrite(unsigned int h, unsigned long at, const void *src, unsigned int n)
{ assert(h == 1 && at + n <= sizeof(object)); memcpy(object + at, src, n); return (int)n; }
/* A view shows from `at` to the zone's end (8 KiB pages), the request
 * or the object's end. */
int xview(unsigned int h, unsigned long at, unsigned int n, unsigned char zone, struct kview *v)
{
 unsigned long end = (at | 0x1FFFu) + 1u;
 assert(h == 1 && zone == ZONE_STORY && n && at < sizeof(object));
 if (end > sizeof(object)) end = sizeof(object);
 if (end - at > n) end = at + n;
 v->id = 9; v->zone = zone; v->ptr = object + at; v->length = (unsigned int)(end - at); ++prepared; return 0;
}
int vopen(const struct kview *v) { assert(v->id == 9 && !opens); ++opens; return 0; }
int vclose(const struct kview *v) { assert(v->id == 9 && opens == 1); --opens; return 0; }
int vfree(struct kview *v) { assert(v->id == 9 && !opens && prepared); --prepared; v->id = 0; return 0; }
static uint16_t upload_y, upload_rows, upload_done;
int gfx_upload_begin(uint16_t x, uint16_t y, uint16_t w, uint16_t h)
{ assert(!x && w == 256 && h && h <= 16); upload_y = y; upload_rows = h; upload_done = 0; return 0; }
int gfx_upload_write(const void *data, uint16_t n)
{ assert(opens == 1); memcpy(vram[upload_y] + upload_done, data, n); upload_done += n; return n; }
/* The SDK's upload from an object (user/sdk/gfx/src/gfx_upload_xmem.c):
 * the view kept, closed, until a byte outside it is asked for. */
void gfx_upload_xmem_free(struct gfx_xsrc *src) { if (src->view.id) (void)vfree(&src->view); }
int gfx_upload_xmem(struct gfx_xsrc *src, uint32_t at, uint16_t length)
{
 int done = 0; uint16_t into, n;
 while (length) {
  if (src->view.id && (at < src->view_at || at - src->view_at >= src->view.length)) (void)vfree(&src->view);
  if (!src->view.id) { assert(xview(src->handle, at, 0xFFFFu, src->zone, &src->view) == 0); src->view_at = at; }
  (void)vopen(&src->view);
  into = (uint16_t)(at - src->view_at); n = (uint16_t)(src->view.length - into); if (n > length) n = length;
  (void)gfx_upload_write((const uint8_t *)src->view.ptr + into, n);
  (void)vclose(&src->view);
  at += n; length = (uint16_t)(length - n); done += n;
 }
 return done;
}
int gfx_upload_end(void) { assert(upload_done == upload_rows * 256u); ++uploads; return 0; }

/* A pair's pixels: a pattern of the pair (images are keyed by the table). */
static uint8_t pixel(uint16_t room, uint16_t state, uint32_t at) { return (uint8_t)(room * 7u + state * 13u + at % 251u); }

int resources_scene(uint16_t room, uint16_t state, uint32_t at)
{
 assert(!reading); ++scene_reads;
 read_room = room; read_state = state; read_at = at; read_done = 0; reading = 1;
 return 1;
}
int resources_step(uint8_t *buffer, uint16_t max, const uint8_t **data)
{
 uint32_t i, n = IMAGE_BYTES - read_done;
 (void)buffer; assert(max == 2048u);
 if (!reading || !n) { reading = 0; return 0; }
 if (n > max) n = max;
 for (i = 0; i < n; ++i) object[read_at + read_done + i] = pixel(read_room, read_state, read_done + i);
 *data = object + read_at + read_done; read_done += n;
 if (read_done == IMAGE_BYTES) reading = 0;
 return (int)n;
}
void resources_step_done(void) {}
void resources_cancel(void) { if (reading) ++cancels; reading = 0; }
int resources_hotspots(uint16_t room, uint16_t state, uint16_t at)
{
 char path[512]; FILE *f; uint16_t size = 0;
 assert(!prepared); /* the stage view is freed first: one view left for the record */
 ++hotspot_reads;
 snprintf(path, sizeof(path), "%s/room-%u-state-%u.wht", hotspot_dir, room, state);
 f = fopen(path, "rb");
 if (f) { size = (uint16_t)fread(object + at + 2u, 1, WOH_HOTSPOT_BYTES, f); fclose(f); }
 memcpy(object + at, &size, 2); return 0;
}

static uint8_t pair_scene(uint16_t room, uint16_t state) { uint8_t s = scene_of(room, state); assert(s != NONE); return s; }
static uint8_t image_of(uint16_t room, uint16_t state) { uint8_t s[3]; row_of(pair_scene(room, state), s); return s[2]; }
/* The candidates are these pairs, in this order. */
static void expect(const uint16_t (*pairs)[2], unsigned int n)
{
 unsigned int i; uint8_t s[3];
 assert(candidates == n);
 for (i = 0; i < n; ++i) { row_of(candidate[i], s); assert(s[0] == pairs[i][0] && s[1] == pairs[i][1]); }
}
static void idle(unsigned int steps) { while (steps-- && scene_step()) assert(!opens); }
static int hidden_holds(uint16_t base, uint16_t room, uint16_t state)
{
 uint32_t i;
 for (i = 0; i < IMAGE_BYTES; ++i) if (vram[base + (i >> 8)][i & 255u] != pixel(room, state, i)) return 0;
 return 1;
}
/* A turn end's change on the hidden page and the flip. */
static int change(uint16_t room, uint16_t state)
{
 int r = scene_change(room, state, hidden_y);
 if (r == SCENE_COLD) { const uint8_t *d; uint16_t y = hidden_y; int n;
  while ((n = resources_step(0, 2048u, &d)) > 0) { memcpy(vram[y], d, (size_t)n); y += (uint16_t)n >> 8; }
  scene_cold_done(1); }
 scene_flip();
 return r;
}

int main(int argc, char **argv)
{
 static const uint16_t l180[][2] = {{78,1},{81,1},{80,1},{178,1},{180,2}};
 static const uint16_t l193[][2] = {{203,1},{72,1},{51,1},{193,3},{193,7},{193,8},{193,2},{193,4},{193,6},{193,5}};
 static const uint16_t l199[][2] = {{154,1},{199,2},{199,4},{199,9},{199,7},{199,6},{199,10},{199,5},{199,8},{199,3}};
 FILE *f; menu_t menu; char command[81]; unsigned int reads; uint8_t black, v; uint16_t other[2] = {0, 0};
 assert(argc == 3); hotspot_dir = argv[2];
 f = fopen(argv[1], "rb"); assert(f); assert(fread(object, 1, 0x1800u, f) > TABLE_HEADER); fclose(f);
 assert(scene_open(1) == 0 && scenes && rooms);

 /* The title: the start pair first, then its list; slots fill, nothing
  * is staged (the screen shows the title). */
 scene_title();
 assert(candidates == 6 && candidate[0] == pair_scene(180, 1));
 idle(1000);
 assert(slots[0].state == READY && slots[0].image == image_of(180, 1));
 assert(slots[1].state == READY && slots[1].image == image_of(78, 1));
 assert(hidden_image == NONE && !uploads && !prepared && !reading);

 /* Candidates: neighbours (prefetch_asset_order), then the room's other
  * states, one per image. */
 reads = scene_reads;
 assert(change(180, 1) == SCENE_DRAWN && scene_reads == reads); /* in a slot: no card read */
 assert(hidden_holds(0, 180, 1) && hidden_y == 256);
 expect(l180, 5);
 /* The hotspot menu of the shown pair. */
 assert(scene_menu(&menu, 165, 100) == 1 && menu.count == 2); /* door inside house */
 menu_command(&menu, 1, command); assert(!strcmp(command, "open door"));
 assert(scene_menu(&menu, 20, 20) == 0);
 list_of(pair_scene(193, 1)); expect(l193, 10);
 list_of(pair_scene(199, 1)); expect(l199, 10);
 list_of(pair_scene(180, 1));

 /* Idle at (180,1): candidate 0 (78,1) is in a slot; staged on the
  * hidden page (page 0) with its hotspots; then (81,1) into the slot no
  * candidate wants (180,1's). */
 idle(1000);
 assert(hidden_image == image_of(78, 1) && hidden_rows == ROWS && hidden_holds(256, 78, 1));
 assert(spare_scene == pair_scene(78, 1) && !prepared);
 assert(slot_of(image_of(81, 1)) != NONE && slots[slot_of(image_of(81, 1))].state == READY);
 assert(slot_of(image_of(180, 1)) == NONE);
 /* Eviction by priority: a list of three wanted images keeps the first
  * two; the third never evicts them. */
 assert(slots[slot_of(image_of(78, 1))].state == READY && victim(2) == NONE);
 assert(victim(0) == slot_of(image_of(81, 1)));

 /* A staged change flips; the shown page is untouched until then. */
 uploads = 0;
 assert(change(78, 1) == SCENE_STAGED && !uploads && hidden_y == 0);
 /* The page the flip hides keeps (180,1): staged again for free. */
 assert(hidden_image == image_of(180, 1) && hidden_rows == ROWS);

 /* Cancel on a change: an unfinished fill of an image the new list does
  * not want ends, and the cold read takes a slot. */
 idle(1000);
 for (v = 0; v < SCENE_SLOTS; ++v) slots[v].state = EMPTY;
 hidden_image = NONE;
 assert(scene_step() && scene_step() && scene_step() && reading); /* record, header, 2 KiB */
 reads = cancels;
 assert(change(199, 1) == SCENE_COLD && cancels == reads + 1);
 assert(slot_of(image_of(199, 1)) != NONE && slots[slot_of(image_of(199, 1))].state == READY);
 assert(hidden_holds(0, 199, 1));

 /* The black image serves many pairs: one slot, one candidate, and a
  * change between two of its pairs reads no image. */
 black = image_of(199, 3);
 for (v = 0, reads = 0; v < scenes; ++v) { uint8_t s[3]; row_of(v, s);
  if (s[2] == black) { ++reads; if (s[0] != 199) { other[0] = s[0]; other[1] = s[1]; } } }
 assert(reads >= 2 && other[0]);
 assert(change(199, 3) == SCENE_COLD);
 for (v = 0; v < candidates; ++v) assert(candidate_image[v] != black);
 reads = scene_reads;
 assert(change(other[0], other[1]) != SCENE_COLD && scene_reads == reads);
 for (v = 0, reads = 0; v < SCENE_SLOTS; ++v) reads += slots[v].state != EMPTY && slots[v].image == black;
 assert(reads == 1);

 /* A partial stage is never shown: the change uploads the whole scene. */
 assert(change(180, 1) != SCENE_NONE);
 idle(1000);
 v = slot_of(image_of(78, 1)); assert(v != NONE && slots[v].state == READY);
 hidden_image = NONE; hidden_rows = 0;
 assert(scene_step() && hidden_image == image_of(78, 1) && hidden_rows == STEP_ROWS);
 memset(vram, 0, sizeof(vram));
 assert(change(78, 1) == SCENE_DRAWN && hidden_holds(hidden_y ^ 256u, 78, 1));
 /* No artwork: nothing to draw, no hotspots. */
 assert(change(201, 0) == SCENE_NONE && scene_menu(&menu, 165, 100) == 0);
 puts("scene cache tests passed: candidates (180, 193, 199), title fill, slot upload, staging, flip, eviction, cancel, shared image, partial stage, hotspot menu");
 return 0;
}
