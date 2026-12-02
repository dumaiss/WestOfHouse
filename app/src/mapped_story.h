#ifndef WOH_MAPPED_STORY_H
#define WOH_MAPPED_STORY_H

#include "kos.h"
#include "kos/reader.h"
#include "zvm.h"

/* The story is one object of 8 KiB pages, shown one page at a time in the
 * program's data zone `story`.  A view is prepared for each page at load:
 * at most MAPPED_STORY_VIEWS pages (88 KiB), the system's 16 views less
 * the CODE zone's and two spare. */
#define MAPPED_STORY_PAGE_SIZE 8192u
#define MAPPED_STORY_PAGES 16u
#define MAPPED_STORY_VIEWS 11u
#define MAPPED_STORY_NONE 0xffu

typedef struct {
	kos_reader_t *reader;
	unsigned int handle;
	struct kview views[MAPPED_STORY_VIEWS];
	uint8_t view_page[MAPPED_STORY_VIEWS]; /* the story page each shows */
	uint8_t page_view[MAPPED_STORY_PAGES]; /* its view slot, or NONE   */
	uint8_t count, spare;
	uint8_t active, held, held_slot, shown;
	uint16_t dynamic_size;
	uint32_t bytes, remaps, page_loads, page_writes, prepares;
} mapped_story_t;

int mapped_story_init(mapped_story_t *mapped, kos_reader_t *reader, uint16_t dynamic_size,
		      uint32_t story_end, uint16_t *checksum);
zvm_error_t mapped_story_read(void *user, uint32_t address, uint8_t *value);
zvm_error_t mapped_story_write(void *user, uint32_t address, uint8_t value);
/* mapped_story_page.asm: the VM's page callback.  Inside the execution
 * scope it shows the 8 KiB story page holding `address` and returns the
 * zone's base (the VM's region contract, zvm.h); outside it, or past the
 * story, it returns NULL. */
uint8_t *mapped_story_page(void *user, uint32_t address, uint8_t write);
/* The page callback's REPLACE state (permanent, beside the callbacks):
 * each prepared page's view id (0: none) and the shown view's id. */
extern uint8_t ms_page_vid[MAPPED_STORY_PAGES];
extern uint8_t ms_shown_vid;
/* mapped_story_run.c: the execution scope (its own module, so the story
 * callbacks' permanent closure does not take the VM); mapped_story_close
 * is in mapped_story_setup.c. */
zvm_status_t mapped_story_run(mapped_story_t *mapped, zvm_t *vm, uint16_t budget);
void mapped_story_release(mapped_story_t *mapped);
void mapped_story_close(mapped_story_t *mapped);
void mapped_story_drop_resident(mapped_story_t *mapped);

#endif
