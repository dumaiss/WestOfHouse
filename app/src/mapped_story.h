#ifndef WOH_MAPPED_STORY_H
#define WOH_MAPPED_STORY_H

#include "kos.h"
#include "kos/reader.h"
#include "zvm.h"

/* The story is one object of 8 KiB pages, shown one page at a time in the
 * program's data zone `story` through a bounded working set of prepared
 * views (MAPPED_STORY_VIEWS of the system's 16). */
#define MAPPED_STORY_PAGE_SIZE 8192u
#define MAPPED_STORY_PAGES 16u
#define MAPPED_STORY_VIEWS 6u
#define MAPPED_STORY_NONE 0xffu

typedef struct {
	kos_reader_t *reader;
	unsigned int handle;
	struct kview views[MAPPED_STORY_VIEWS];
	uint8_t view_page[MAPPED_STORY_VIEWS]; /* the story page each shows */
	uint8_t page_view[MAPPED_STORY_PAGES]; /* its view slot, or NONE   */
	uint8_t count, next_victim;
	uint8_t current, valid;
	uint8_t active, held, held_slot, shown;
	uint16_t dynamic_size;
	uint32_t bytes, remaps, page_loads, page_writes, prepares;
} mapped_story_t;

int mapped_story_init(mapped_story_t *mapped, kos_reader_t *reader, uint16_t dynamic_size,
		      uint32_t story_end, uint16_t *checksum, uint8_t *scratch);
zvm_error_t mapped_story_read(void *user, uint32_t address, uint8_t *value);
zvm_error_t mapped_story_write(void *user, uint32_t address, uint8_t value);
uint8_t *mapped_story_page(void *user, uint32_t address, uint8_t write);
/* mapped_story_run.c: the execution scope (its own module, so the story
 * callbacks' permanent closure does not take the VM). */
zvm_status_t mapped_story_run(mapped_story_t *mapped, zvm_t *vm, uint16_t budget);
void mapped_story_release(mapped_story_t *mapped);
void mapped_story_close(mapped_story_t *mapped);

#endif
