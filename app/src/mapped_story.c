/* The story lives in one XMEM object of 8 KiB pages, shown one page at a
 * time in the data zone `story`.  A bounded working set of prepared views
 * names the pages; a page outside it takes the least recently prepared
 * view that is not shown.  Callbacks access the zone directly.  Inside the
 * execution scope (mapped_story_run.c) the shown page stays shown across
 * byte accesses and a page change is one REPLACE of the zone's view; the
 * scope closes it on yield, input, quit or fault.  Calls outside a scope
 * open and close per access.  These callbacks are permanent code: the VM
 * calls them through function pointers. */
#include "mapped_story.h"
#include "kos.h"
#include "zones.h"

/* The view slot of story page `page`, prepared on a miss. */
static uint8_t page_slot(mapped_story_t *m, uint8_t page)
{
	uint8_t slot = m->page_view[page];
	if (slot != MAPPED_STORY_NONE)
		return slot;
	slot = m->next_victim;
	if (m->held && slot == m->shown)
		slot = (uint8_t)((slot + 1u) % MAPPED_STORY_VIEWS);
	m->next_victim = (uint8_t)((slot + 1u) % MAPPED_STORY_VIEWS);
	if (m->view_page[slot] != MAPPED_STORY_NONE) {
		m->page_view[m->view_page[slot]] = MAPPED_STORY_NONE;
		(void)vfree(&m->views[slot]);
	}
	m->view_page[slot] = MAPPED_STORY_NONE;
	if (xview(m->handle, (unsigned long)page * MAPPED_STORY_PAGE_SIZE,
		  MAPPED_STORY_PAGE_SIZE, ZONE_STORY, &m->views[slot]) != 0)
		return MAPPED_STORY_NONE;
	m->view_page[slot] = page;
	m->page_view[page] = slot;
	++m->prepares;
	return slot;
}

static unsigned char *story_byte(mapped_story_t *m, uint32_t address)
{
	uint8_t page = (uint8_t)(address / MAPPED_STORY_PAGE_SIZE);
	if (page >= m->count)
		return 0;
	if (!m->valid || m->current != page) {
		m->current = page;
		m->valid = 1;
		++m->page_loads;
	}
	return (unsigned char *)ZONE_STORY_BASE +
	       ((uint16_t)address & (MAPPED_STORY_PAGE_SIZE - 1u));
}

/* Show story page `current` in the zone: 0, or -1 when no view can be
 * prepared.  Inside the scope the page stays shown. */
static int open_page(mapped_story_t *m)
{
	uint8_t page = m->current, slot;
	if (m->active && m->held && m->held_slot == page)
		return 0;
	slot = page_slot(m, page);
	if (slot == MAPPED_STORY_NONE)
		return -1;
	++m->remaps;
	if (m->active && m->held) {
		if (vreplace(&m->views[m->shown], &m->views[slot]) != 0)
			return -1;
	} else if (vopen(&m->views[slot]) != 0) {
		return -1;
	}
	if (m->active) {
		m->held = 1;
		m->held_slot = page;
	}
	m->shown = slot;
	return 0;
}

static void close_page(mapped_story_t *m)
{
	if (!m->active)
		(void)vclose(&m->views[m->shown]);
}

zvm_error_t mapped_story_read(void *user, uint32_t address, uint8_t *value)
{
	mapped_story_t *m = (mapped_story_t *)user;
	unsigned char *at;
	uint8_t byte;
	if (!m || !value || !m->reader || address >= m->reader->size)
		return ZVM_EBOUNDS;
	at = story_byte(m, address);
	if (!at || open_page(m) != 0)
		return ZVM_EBOUNDS;
	byte = *at;
	close_page(m);
	/* The destination may be in the zone: written after the close. */
	*value = byte;
	return ZVM_OK;
}

zvm_error_t mapped_story_write(void *user, uint32_t address, uint8_t value)
{
	mapped_story_t *m = (mapped_story_t *)user;
	unsigned char *at;
	if (!m || !m->reader || address >= m->dynamic_size ||
	    address >= m->reader->size)
		return ZVM_EREADONLY;
	at = story_byte(m, address);
	if (!at || open_page(m) != 0)
		return ZVM_EBOUNDS;
	*at = value;
	close_page(m);
	++m->page_writes;
	return ZVM_OK;
}

/* Lend a native 512-byte view into the shown page.  The VM's assembly hit
 * paths access it directly without byte callbacks.  held_slot is the
 * mapping identity, the story page: returning to the same page makes its
 * old views valid again (the page is always at the zone's base); a
 * different page rejects them. */
uint8_t *mapped_story_page(void *user, uint32_t address, uint8_t write)
{
	mapped_story_t *m = user;
	unsigned char *at;
	if (!m->active || (address | 511ul) >= m->reader->size ||
	    (write && address >= m->dynamic_size)) return 0;
	at = story_byte(m, address);
	if (!at || open_page(m) != 0) return 0;
	return at - ((uint16_t)address & 511u);
}

/* The scope's end: the shown page closes, the identity is invalid. */
void mapped_story_release(mapped_story_t *m)
{
	m->held_slot = MAPPED_STORY_NONE;
	if (m->held)
		(void)vclose(&m->views[m->shown]);
	m->held = m->active = 0;
}

void mapped_story_close(mapped_story_t *m)
{
	uint8_t i;
	if (!m)
		return;
	for (i = 0; i < MAPPED_STORY_VIEWS; ++i) {
		if (m->view_page[i] != MAPPED_STORY_NONE)
			(void)vfree(&m->views[i]);
		m->view_page[i] = MAPPED_STORY_NONE;
	}
	if (m->handle)
		(void)xfree(m->handle);
	m->handle = 0;
	m->count = 0;
	m->valid = 0;
}
