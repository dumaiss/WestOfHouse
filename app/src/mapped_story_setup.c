/* Preload the story into the one object the VM callbacks show through
 * views. */
#include "mapped_story.h"
#include "kos.h"
#include "kos/xmem.h"

#define PRELOAD_CHUNK 256u

/* The caller lends 256 bytes of scratch before VM initialization. */

int mapped_story_init(mapped_story_t *m, kos_reader_t *reader, uint16_t dynamic_size,
		      uint32_t story_end, uint16_t *checksum, uint8_t *preload_scratch)
{
	uint32_t offset = 0;
	uint16_t sum = 0;
	int handle;
	if (!m || !reader || !checksum || !preload_scratch || !dynamic_size || story_end < 64ul ||
	    story_end > reader->size || dynamic_size > story_end)
		return -1;
	memset(m, 0, sizeof(*m));
	memset(m->view_page, MAPPED_STORY_NONE, sizeof(m->view_page));
	memset(m->page_view, MAPPED_STORY_NONE, sizeof(m->page_view));
	m->reader = reader;
	m->dynamic_size = dynamic_size;
	m->current = m->held_slot = MAPPED_STORY_NONE;
	if (reader->size > (uint32_t)MAPPED_STORY_PAGES * MAPPED_STORY_PAGE_SIZE)
		return -1;
	m->count = (uint8_t)((reader->size + MAPPED_STORY_PAGE_SIZE - 1u) /
			     MAPPED_STORY_PAGE_SIZE);
	handle = xalloc(m->count, KOS_XMEM_FLAG_UNITS);
	if (handle < 1) {
		m->count = 0;
		return -1;
	}
	m->handle = (unsigned int)handle;
	while (offset < reader->size) {
		uint32_t remain = reader->size - offset;
		uint16_t n = (uint16_t)(remain > PRELOAD_CHUNK ? PRELOAD_CHUNK : remain);
		if (kos_reader_read_full(reader, offset, preload_scratch, n) != (int)n ||
		    xwrite(m->handle, offset, preload_scratch, n) != (int)n)
			goto fail;
		if (offset < story_end) {
			uint16_t start = offset < 64ul ? (uint16_t)(64ul - offset) : 0u;
			uint16_t end = n;
			uint16_t i;
			if (offset + end > story_end)
				end = (uint16_t)(story_end - offset);
			for (i = start; i < end; ++i)
				sum = (uint16_t)(sum + preload_scratch[i]);
		}
		offset += n;
	}
	m->bytes = offset;
	*checksum = sum;
	return 0;
fail:
	mapped_story_close(m);
	return -1;
}
