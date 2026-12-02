/* Preload the story into the one object the VM callbacks show through
 * views, and prepare a view for each of its pages. */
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

/* Each page is read whole, straight into its view (one direct read of
 * 8 KiB); the pages below MAPPED_STORY_RESIDENT also fill the segment
 * zdyn, the VM's resident area (game.c binds it).  The VM never reads the
 * object's copy of those pages again (zvm_set_resident), so on the target
 * their views are freed: the system's views serve the scene loader. */

int mapped_story_init(mapped_story_t *m, kos_reader_t *reader, uint16_t dynamic_size,
		      uint32_t story_end, uint16_t *checksum)
{
	uint32_t offset = 0;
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
	for (k = 0; k < m->count; ++k) {
		uint32_t remain = reader->size - offset;
		uint16_t n = remain > MAPPED_STORY_PAGE_SIZE ? MAPPED_STORY_PAGE_SIZE : (uint16_t)remain;
		uint8_t *page = (uint8_t *)ZONE_STORY_BASE;
		int ok;
		if (prepare(m, k) != 0 || vopen(&m->views[k]) != 0)
			goto fail;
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
		(void)vclose(&m->views[k]);
		if (!ok)
			goto fail;
#ifdef __SDCC
		if (offset + n <= MAPPED_STORY_RESIDENT) {
			(void)vfree(&m->views[k]);
			m->view_page[k] = m->page_view[k] = MAPPED_STORY_NONE;
			ms_page_vid[k] = 0;
		}
#endif
		offset += n;
	}
	m->bytes = offset;
	*checksum = sum;
	return 0;
fail:
	mapped_story_close(m);
	return -1;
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
