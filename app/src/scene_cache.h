#ifndef WOH_SCENE_CACHE_H
#define WOH_SCENE_CACHE_H
#include "kos/types.h"
#include "menu.h"
/* The scene cache (XMEM, resources_cache): page 0 the archive's scene
 * table and the hotspot areas, then SCENE_SLOTS slots of one image each,
 * keyed by image (the table's first row with the same native image).
 * While the game waits for input, scene_step fills the slots with the
 * shown pair's candidates (its room's neighbours, prefetch_asset_order,
 * then the room's other states) and stages the first candidate on the
 * hidden page with its hotspots.  A change then flips a staged scene,
 * uploads a slot's, or reads the image from the card into a slot. */
#define SCENE_SLOTS 2u
#define SCENE_CANDIDATES 24u
enum { SCENE_NONE, SCENE_STAGED, SCENE_DRAWN, SCENE_COLD };
/* After resources_catalog: the cache's handle; negative without one. */
int scene_open(int cache);
/* The title wait fills the slots with the start pair and its list. */
void scene_title(void);
/* One bounded idle step: 1 when it did one. */
int scene_step(void);
/* A new pair for the hidden page at y `base`: SCENE_STAGED (already
 * there), SCENE_DRAWN (uploaded from a slot), SCENE_COLD (its image read
 * is open: the caller uploads it with resources_step, then calls
 * scene_cold_done), SCENE_NONE (no artwork), negative on an error. */
int scene_change(uint16_t room, uint16_t state, uint16_t base);
void scene_cold_done(uint8_t complete);
/* The hidden page is shown: its hotspots become the active table. */
void scene_flip(void);
/* The shown pair's hotspot menu at (x, y): 1 when one opened. */
int scene_menu(menu_t *menu, uint16_t x, uint16_t y);
#endif
