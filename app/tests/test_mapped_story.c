/* Mapping model (tests/host/views.c): the story object's pages shown one at
 * a time in the data zone through views prepared for every page.  It
 * models callback-visible mapping and restoration and REPLACE inside the
 * execution scope, not CPU timings/IRQs. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "mapped_story.h"
#include "views.h"
#include "zones.h"
/* A view for each page, as mapped_story_init prepares them. */
static void prepare(mapped_story_t *m, unsigned int pages)
{
    for (unsigned int p = 0; p < pages; ++p) {
        assert(xview(m->handle, p * 8192ul, 8192u, ZONE_STORY, &m->views[p]) == 0);
        m->view_page[p] = (uint8_t)p;
        m->page_view[p] = (uint8_t)p;
    }
}
static mapped_story_t *running;
static zvm_status_t next_status;
zvm_status_t zvm_run(zvm_t *vm, uint16_t budget)
{
    unsigned char value;
    unsigned int before = host_maps;
    (void)vm;
    if (!budget) return ZVM_YIELDED;
    for (unsigned int i = 0; i < 100; ++i)
        assert(mapped_story_read(running, 8191, &value) == ZVM_OK && value == 0x91);
    assert(host_maps == before + 1 && host_open_views() == 1);
    for (unsigned int i = 0; i < 100; ++i)
        assert(mapped_story_read(running, 8192, &value) == ZVM_OK && value == 0xCC);
    /* A page change inside the scope is one REPLACE: still one view. */
    assert(host_maps == before + 2 && host_open_views() == 1);
    assert(mapped_story_run(running, vm, 1) == ZVM_FAULT); /* refuse reentry */
    return next_status;
}
int main(void)
{
    mapped_story_t m;
    kos_reader_t reader = {0};
    unsigned char v;
    unsigned int before;
    assert((uintptr_t)host_zone <= UINT32_MAX);
    memset(&m, 0, sizeof(m));
    memset(m.view_page, MAPPED_STORY_NONE, sizeof(m.view_page));
    memset(m.page_view, MAPPED_STORY_NONE, sizeof(m.page_view));
    reader.size = 8195;
    m.reader = &reader;
    m.dynamic_size = 8193;
    m.count = 2;
    m.handle = (unsigned int)xalloc(2, KOS_XMEM_FLAG_UNITS);
    m.held_slot = MAPPED_STORY_NONE;
    prepare(&m, 2);
    host_pages[0][8191] = 0x91; host_pages[1][0] = 0xA2; host_pages[1][2] = 0xB3;
    host_zone[99] = 0x55;
    for (unsigned int i = 0; i < 100; ++i) {
        assert(mapped_story_read(&m, 8191, &v) == ZVM_OK && v == 0x91);
        assert(mapped_story_read(&m, 8192, &v) == ZVM_OK && v == 0xA2);
        assert(!host_open_views() && host_zone[99] == 0x55);
    }
    /* Two views, reused: each access opens and closes. */
    assert(m.remaps == 200 && host_maps == 400 && host_prepares == 2);
    assert(mapped_story_write(&m, 8192, 0xCC) == ZVM_OK);
    assert(host_pages[1][0] == 0xCC && !host_open_views());
    /* A destination in the zone's own page is written after the close. */
    assert(mapped_story_read(&m, 8194, &host_zone[99]) == ZVM_OK);
    assert(host_zone[99] == 0xB3 && host_pages[1][2] == 0xB3 && !host_open_views());
    before = host_maps;
    assert(mapped_story_read(&m, 8195, &v) == ZVM_EBOUNDS);
    assert(mapped_story_write(&m, 8193, 0) == ZVM_EREADONLY);
    assert(host_maps == before);
    running = &m;
    for (unsigned int k = 0; k < 5; ++k) {
        static const zvm_status_t outcomes[] = {ZVM_YIELDED, ZVM_NEED_INPUT, ZVM_FINISHED, ZVM_FAULT, ZVM_READY};
        next_status = outcomes[k];
        before = host_maps;
        assert(mapped_story_run(&m, 0, 1) == next_status);
        assert(!host_open_views() && !m.active && !m.held &&
               m.held_slot == MAPPED_STORY_NONE);
        assert(host_maps == before + 3); /* open, replace, the caller's close */
        assert(host_zone[99] == 0xB3);
    }
    before = host_maps;
    assert(mapped_story_run(&m, 0, 0) == ZVM_YIELDED && host_maps == before);
    /* Every page its own view: eight pages, each read reopens its view. */
    mapped_story_close(&m);
    m.handle = (unsigned int)xalloc(8, KOS_XMEM_FLAG_UNITS);
    reader.size = 8u * 8192u;
    m.count = 8;
    m.dynamic_size = 0xFFFFu;
    host_object_pages = 8;
    prepare(&m, 8);
    for (unsigned int p = 0; p < 8; ++p) host_pages[p][5] = (unsigned char)(0x40 + p);
    for (unsigned int r = 0; r < 3; ++r)
        for (unsigned int p = 0; p < 8; ++p) {
            assert(mapped_story_read(&m, p * 8192u + 5u, &v) == ZVM_OK && v == 0x40 + p);
            assert(host_prepared_views() == 8);
        }
    mapped_story_close(&m);
    assert(!host_objects && !host_prepared_views() && !m.count);
    puts("mapped story scopes: PASS (views, REPLACE in scope, every page a view, boundary, caller mapping, immediate writes, bounds, cleanup)");
}
