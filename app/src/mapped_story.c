/* The story's byte callbacks.  The story lives in one XMEM object of 8 KiB
 * pages, shown one page at a time in the data zone `story`; every page has
 * a view prepared at load (mapped_story_setup.c).  Inside the execution
 * scope (mapped_story_run.c) the shown page stays shown, as the page
 * callback (mapped_story_page.asm) leaves it, and a page change is one
 * REPLACE; outside it each access opens and closes the page's view.
 * Permanent code: the VM calls these through function pointers.  The
 * view operations are the view vector's (RST 28h, docs/abi.md 8.3). */
#include "mapped_story.h"
#include "kos.h"
#include "zones.h"

uint8_t ms_page_vid[MAPPED_STORY_PAGES];
uint8_t ms_shown_vid;

#if defined(__SDCC)
/* Evict one non-shown prepared story view (round-robin) before preparing
 * `page` into its own slot so we never consume the spare system views
 * reserved for scene/catalog/hotspot loading under KView. */
int ms_fault_c(mapped_story_t *m, uint16_t page)
{
	uint8_t i, v;
	if (!m || page >= m->count) return -1;
	if (m->page_view[page] != MAPPED_STORY_NONE) return 0;
	v = m->spare;
	for (i = 0; i < MAPPED_STORY_VIEWS; ++i) {
		if (v >= MAPPED_STORY_VIEWS) v = 0;
		if (m->view_page[v] != MAPPED_STORY_NONE &&
		    !(m->held && m->shown == v)) {
			(void)vfree(&m->views[v]);
			m->view_page[v] = MAPPED_STORY_NONE;
			m->page_view[v] = MAPPED_STORY_NONE;
			ms_page_vid[v] = 0;
			++v;
			m->spare = v >= MAPPED_STORY_VIEWS ? 0 : v;
			break;
		}
		++v;
	}
	if (xview(m->handle, (unsigned long)page * MAPPED_STORY_PAGE_SIZE,
		  MAPPED_STORY_PAGE_SIZE, ZONE_STORY, &m->views[page]) != 0)
		return -1;
	m->view_page[page] = (uint8_t)page;
	m->page_view[page] = (uint8_t)page;
	ms_page_vid[page] = m->views[page].id;
	++m->prepares;
	return 0;
}
#endif

#if defined(__SDCC)
/* The offsets this file and mapped_story_page.asm read. */
#define AT(field, offset) \
	typedef char field##_at_##offset[__builtin_offsetof(mapped_story_t, field) == offset ? 1 : -1]
AT(reader, 0);
AT(views, 4);
AT(page_view, 81);
AT(count, 97);
AT(active, 99);
AT(held, 100);
AT(held_slot, 101);
AT(shown, 102);
AT(dynamic_size, 103);
AT(remaps, 109);
AT(page_loads, 113);
AT(page_writes, 117);
typedef char kview_is_6[sizeof(struct kview) == 6 ? 1 : -1];
typedef char reader_size_at_4[__builtin_offsetof(kos_reader_t, size) == 4 ? 1 : -1];
typedef char story_zone_at_c000[ZONE_STORY_BASE == 0xC000u ? 1 : -1];

/* sdcccall(1): HL = the mapped_story_t; the address and the value (read:
 * its pointer) on the stack, removed here; A = the error. */
zvm_error_t mapped_story_read(void *user, uint32_t address, uint8_t *value) __naked
{
	(void)user; (void)address; (void)value;
	// clang-format off
	__asm
	call	ms_args			; IY = m, BCDE = address, HL -> the value
	jr	c,00190$
	ld	a,(hl)
	inc	hl
	or	(hl)
	jr	z,00190$
	call	ms_insize
	jr	c,00190$
	call	ms_open
	jr	c,00190$
	ld	a,(hl)
	push	af
	call	ms_close
	ld	bc,#113			; page_loads
	call	ms_count
	pop	af
	ld	hl,#6
	add	hl,sp
	ld	e,(hl)
	inc	hl
	ld	d,(hl)
	ld	(de),a
	sub	a
	jr	00191$
00190$:
	ld	a,#4			; ZVM_EBOUNDS
00191$:
	pop	hl
	pop	bc
	pop	bc
	pop	bc
	jp	(hl)
	__endasm;
	// clang-format on
}

zvm_error_t mapped_story_write(void *user, uint32_t address, uint8_t value) __naked
{
	(void)user; (void)address; (void)value;
	// clang-format off
	__asm
	call	ms_args
	jr	c,00290$
	; dynamic memory only: below dynamic_size (and the story end)
	ld	a,b
	or	c
	jr	nz,00290$
	ld	a,e
	sub	103 (iy)
	ld	a,d
	sbc	a,104 (iy)
	jr	nc,00290$
	call	ms_insize
	jr	c,00290$
	call	ms_open
	ld	a,#4			; ZVM_EBOUNDS
	jr	c,00291$
	push	hl
	ld	hl,#8
	add	hl,sp
	ld	a,(hl)
	pop	hl
	ld	(hl),a
	call	ms_close
	ld	bc,#117			; page_writes
	call	ms_count
	sub	a
	jr	00291$
00290$:
	ld	a,#5			; ZVM_EREADONLY
00291$:
	pop	hl
	pop	bc
	pop	bc
	inc	sp
	jp	(hl)

; IY = HL (the mapped story), BCDE = the address at SP+4, HL = SP+8.
; Carry: no mapped story.
ms_args:
	ld	a,h
	or	l
	scf
	ret	z
	push	hl
	pop	iy
	ld	hl,#4
	add	hl,sp
	ld	e,(hl)
	inc	hl
	ld	d,(hl)
	inc	hl
	ld	c,(hl)
	inc	hl
	ld	b,(hl)
	inc	hl
	or	a
	ret

; Carry: no reader, or BCDE >= its size.
ms_insize:
	ld	l,0 (iy)
	ld	h,1 (iy)
	ld	a,h
	or	l
	scf
	ret	z
	push	de
	ld	de,#4
	add	hl,de
	pop	de
	ld	a,e
	sub	(hl)
	inc	hl
	ld	a,d
	sbc	a,(hl)
	inc	hl
	ld	a,c
	sbc	a,(hl)
	inc	hl
	ld	a,b
	sbc	a,(hl)
	ccf
	ret

; Show the page of C:DE (inside the scope the shown page stays); HL = its
; byte in the zone.  Carry: no page or no view.  IY = the mapped story;
; the page callback (mapped_story_page.asm) shares it.
_ms_open::
ms_open:
	ld	a,d
	rlca
	rlca
	rlca
	and	#7
	ld	b,a
	ld	a,c
	add	a,a
	add	a,a
	add	a,a
	or	b			; the page
	cp	97 (iy)
	ccf
	ret	c
	ld	c,a
	ld	a,99 (iy)
	and	100 (iy)
	jr	z,00301$
	ld	a,c
	cp	101 (iy)
	jr	z,00305$		; held and shown
00301$:
	push	de
	push	iy
	pop	hl
	ld	de,#81
	add	hl,de
	ld	e,c
	ld	d,#0
	add	hl,de
	ld	a,(hl)			; its view slot
	pop	de
	cp	#0xFF
	jr	nz,00306$
	call	_ms_fault
	ret	c
	ld	a,c
00306$:
	ld	b,a
	push	de
	push	bc
	ld	bc,#109			; remaps
	call	ms_count
	pop	bc
	call	ms_view
	ld	l,a
	ld	h,#1			; OPEN
	ld	a,99 (iy)
	and	100 (iy)
	jr	z,00302$
	push	hl
	push	bc
	ld	b,102 (iy)
	call	ms_view
	pop	bc
	pop	hl
	ld	e,a
	ld	h,#5			; REPLACE
00302$:
	push	bc
	push	iy
	rst	0x28
	pop	iy
	pop	bc
	pop	de
	ret	c
	ld	a,99 (iy)
	or	a
	jr	z,00304$
	ld	100 (iy),#1
	ld	101 (iy),c
00304$:
	ld	102 (iy),b
00305$:
	ld	a,d
	and	#0x1F
	or	#0xC0
	ld	h,a
	ld	l,e
	or	a
	ret

; Fault in story page C for mapped story IY; keeps IY, BC, DE. Carry on error.
_ms_fault::
	push	de
	push	bc
	push	iy
	push	iy
	pop	hl
	ld	e,c
	ld	d,#0
	call	_ms_fault_c
	ld	a,d
	or	e
	pop	iy
	pop	bc
	pop	de
	or	a
	ret	z
	scf
	ret

; Outside the scope: close the shown view.
ms_close:
	ld	a,99 (iy)
	or	a
	ret	nz
	ld	b,102 (iy)
	call	ms_view
	ld	l,a
	ld	h,#2			; CLOSE
	push	iy
	rst	0x28
	pop	iy
	ret

; A = the view id of slot B; keeps BC and DE.
ms_view:
	push	de
	ld	a,b
	add	a,a
	add	a,b
	add	a,a
	add	a,#4
	ld	e,a
	ld	d,#0
	push	iy
	pop	hl
	add	hl,de
	ld	a,(hl)
	pop	de
	ret

; The 32-bit counter at IY + BC.
ms_count:
	push	iy
	pop	hl
	add	hl,bc
	inc	(hl)
	ret	nz
	inc	hl
	inc	(hl)
	ret	nz
	inc	hl
	inc	(hl)
	ret	nz
	inc	hl
	inc	(hl)
	ret
	__endasm;
	// clang-format on
}
#else
/* The host build (the app's tests): the same callbacks in C. */
static unsigned char *open_page(mapped_story_t *m, uint32_t address)
{
	uint8_t page = (uint8_t)(address / MAPPED_STORY_PAGE_SIZE), slot;
	if (page >= m->count)
		return 0;
	if (!(m->active && m->held && m->held_slot == page)) {
		slot = m->page_view[page];
		if (slot == MAPPED_STORY_NONE)
			return 0;
		++m->remaps;
		if (m->active && m->held) {
			if (vreplace(&m->views[m->shown], &m->views[slot]) != 0)
				return 0;
		} else if (vopen(&m->views[slot]) != 0) {
			return 0;
		}
		if (m->active) {
			m->held = 1;
			m->held_slot = page;
		}
		m->shown = slot;
	}
	return (unsigned char *)ZONE_STORY_BASE +
	       ((uint16_t)address & (MAPPED_STORY_PAGE_SIZE - 1u));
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
	at = open_page(m, address);
	if (!at)
		return ZVM_EBOUNDS;
	byte = *at;
	close_page(m);
	++m->page_loads;
	*value = byte; /* the destination may be in the zone: after the close */
	return ZVM_OK;
}

zvm_error_t mapped_story_write(void *user, uint32_t address, uint8_t value)
{
	mapped_story_t *m = (mapped_story_t *)user;
	unsigned char *at;
	if (!m || !m->reader || address >= m->dynamic_size || address >= m->reader->size)
		return ZVM_EREADONLY;
	at = open_page(m, address);
	if (!at)
		return ZVM_EBOUNDS;
	*at = value;
	close_page(m);
	++m->page_writes;
	return ZVM_OK;
}
#endif
