/* Preload the story into the one object the VM callbacks show through
 * views, and prepare a view for each page outside the resident area. */
#include "mapped_story.h"
#include "kos.h"
#include "kos/xmem.h"
#include "zones.h"

#define MAPPED_STORY_RESIDENT 0x4000ul

/* Prepare the view of story page `page` in slot `page`. */
static int prepare(mapped_story_t *m, uint8_t page)
{
	if (xview(m->handle, (unsigned long)page * MAPPED_STORY_PAGE_SIZE,
		  MAPPED_STORY_PAGE_SIZE, ZONE_STORY, &m->views[page]) != 0)
		return -1;
	m->view_page[page] = page;
	m->page_view[page] = page;
	ms_page_vid[page] = m->views[page].id;
	++m->prepares;
	return 0;
}

/* Every page is read straight into its view in one direct read; the
 * pages below MAPPED_STORY_RESIDENT are copied from there to the segment
 * zdyn, the VM's resident area (game.c binds it). */

int mapped_story_init(mapped_story_t *m, kos_reader_t *reader, uint16_t dynamic_size,
		      uint32_t story_end, uint16_t *checksum)
{
	uint32_t offset;
	uint16_t sum = 0;
	uint8_t k;
	int handle;
	struct kos_seg_info zdyn;
	if (!m || !reader || !checksum || !dynamic_size || story_end < 64ul ||
	    story_end > reader->size || dynamic_size > story_end)
		return -1;
	memset(m, 0, sizeof(*m));
	memset(m->view_page, MAPPED_STORY_NONE, sizeof(m->view_page));
	memset(m->page_view, MAPPED_STORY_NONE, sizeof(m->page_view));
	memset(ms_page_vid, 0, sizeof(ms_page_vid));
	m->reader = reader;
	m->dynamic_size = dynamic_size;
	m->held_slot = MAPPED_STORY_NONE;
	if (reader->size > (uint32_t)MAPPED_STORY_VIEWS * MAPPED_STORY_PAGE_SIZE ||
	    seginfo(SEG_ZDYN, &zdyn) != 0)
		return -1;
	m->count = (uint8_t)((reader->size + MAPPED_STORY_PAGE_SIZE - 1u) /
			     MAPPED_STORY_PAGE_SIZE);
	handle = xalloc(m->count, KOS_XMEM_FLAG_UNITS);
	if (handle < 1) {
		m->count = 0;
		return -1;
	}
	m->handle = (unsigned int)handle;
	for (k = 0, offset = 0; k < m->count; ++k, offset += MAPPED_STORY_PAGE_SIZE) {
		uint32_t remain = reader->size - offset;
		uint16_t n = remain > MAPPED_STORY_PAGE_SIZE ? MAPPED_STORY_PAGE_SIZE : (uint16_t)remain;
		uint8_t *page = (uint8_t *)ZONE_STORY_BASE;
		struct kview tmp;
		int ok;
		if (xview(m->handle, offset, MAPPED_STORY_PAGE_SIZE, ZONE_STORY, &tmp) != 0)
			goto fail;
		if (vopen(&tmp) != 0) {
			(void)vfree(&tmp);
			goto fail;
		}
		ok = kos_reader_read_full(reader, offset, page, n) == (int)n &&
		     (offset >= MAPPED_STORY_RESIDENT ||
		      xwrite(zdyn.handle, offset, page, n) == (int)n);
		if (ok && offset < story_end) {
			uint16_t i = offset < 64ul ? (uint16_t)(64ul - offset) : 0u;
			uint16_t end = n;
			if (offset + end > story_end)
				end = (uint16_t)(story_end - offset);
			for (; i < end; ++i)
				sum = (uint16_t)(sum + page[i]);
		}
		(void)vclose(&tmp);
		(void)vfree(&tmp);
		if (!ok)
			goto fail;
	}
	/* Pre-prepare page 0 (for zvm_init_memory header check) plus as many
	 * non-resident pages as fit while leaving at least one view free for
	 * scene/hotspot loading. Under KView (fewer free views), misses fault
	 * in via round-robin eviction. */
	if (prepare(m, 0) != 0)
		goto fail;
	{
		uint8_t last = MAPPED_STORY_NONE;
		for (k = 2; k < m->count; ++k) {
			if (prepare(m, k) != 0) {
				if (last != MAPPED_STORY_NONE) {
					(void)vfree(&m->views[last]);
					m->view_page[last] = m->page_view[last] = MAPPED_STORY_NONE;
					ms_page_vid[last] = 0;
				}
				break;
			}
			last = k;
		}
	}
	offset = reader->size;
	m->bytes = offset;
	*checksum = sum;
	return 0;
fail:
	mapped_story_close(m);
	return -1;
}

/* The VM reads the pages below MAPPED_STORY_RESIDENT from zdyn once it is
 * bound (zvm_set_resident): their views go, so the system's views serve
 * the scene loader.  The host's C core reads every byte through the
 * callbacks: its model keeps them. */
void mapped_story_drop_resident(mapped_story_t *m)
{
#ifdef __SDCC
	uint8_t k;
	for (k = 0; k < m->count && (uint32_t)(k + 1u) * MAPPED_STORY_PAGE_SIZE <= MAPPED_STORY_RESIDENT; ++k) {
		if (m->page_view[k] == MAPPED_STORY_NONE)
			continue;
		(void)vfree(&m->views[k]);
		m->view_page[k] = m->page_view[k] = MAPPED_STORY_NONE;
		ms_page_vid[k] = 0;
	}
#else
	(void)m;
#endif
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
	memset(ms_page_vid, 0, sizeof(ms_page_vid));
	if (m->handle)
		(void)xfree(m->handle);
	m->handle = 0;
	m->count = 0;
}
