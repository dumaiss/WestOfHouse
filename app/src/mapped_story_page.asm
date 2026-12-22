; uint8_t *mapped_story_page(void *user, uint32_t address, uint8_t write)
; The VM's page callback (zvm.h region contract): inside the execution
; scope, show the 8 KiB story page holding `address` in the data zone
; `story` and return the zone's base; held_slot (the generation byte) is
; that page.  The scope's first page is one OPEN (_ms_open in
; mapped_story.c); with a page held, a page change is one REPLACE of the
; shown view (ms_shown_vid) by the page's view (ms_page_vid), made here.
; NULL outside the scope, past the story or on a refusal.  sdcccall(1):
; HL = the mapped_story_t, the address and the write flag on the stack
; (removed here); result DE.  Permanent: reached through a function
; pointer while the story zone shows story pages.
	.module mapped_story_page
	.globl _mapped_story_page
	.globl _ms_open, _ms_fault
	.globl _ms_page_vid, _ms_shown_vid

MS_COUNT	= 97		; mapped_story_t offsets (checked in mapped_story.c)
MS_ACTIVE	= 99
MS_HELD		= 100
MS_HELD_SLOT	= 101
MS_SHOWN	= 102
ZONE_BASE	= 0xC000

	.area _CODE
_mapped_story_page::
	push	hl
	pop	iy
	ld	a,MS_ACTIVE(iy)
	or	a
	jp	z,9$
	ld	hl,#5
	add	hl,sp
	ld	a,(hl)			; address bits 24-31
	dec	hl
	or	(hl)
	and	#0xFE			; bits 17-31 must be clear
	jp	nz,9$
	ld	c,(hl)			; bit 16
	dec	hl
	ld	a,(hl)			; bits 8-15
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
	cp	MS_COUNT(iy)
	jp	nc,9$
	cp	MS_HELD_SLOT(iy)
	jr	z,8$			; held and shown
	ld	c,a
	ld	a,MS_HELD(iy)
	or	a
	jr	z,6$
	ld	hl,#_ms_page_vid
	ld	e,c
	ld	d,#0
	add	hl,de
	ld	a,(hl)
	or	a
	jr	nz,7$
	call	_ms_fault
	jr	c,9$
	ld	hl,#_ms_page_vid
	ld	e,c
	ld	d,#0
	add	hl,de
	ld	a,(hl)
	or	a
	jp	z,9$
7$:	ld	l,a
	ld	a,(_ms_shown_vid)
	ld	e,a
	ld	h,#5			; REPLACE
	push	bc
	push	hl
	rst	0x28
	pop	hl
	pop	bc
	jr	c,9$
	ld	a,l
	ld	(_ms_shown_vid),a
	ld	MS_HELD_SLOT(iy),c
	ld	MS_SHOWN(iy),c		; slot = page
8$:	ld	de,#ZONE_BASE
	jr	1$
6$:	ld	hl,#4			; the scope's first page
	add	hl,sp
	ld	c,(hl)			; bit 16
	dec	hl
	ld	d,(hl)
	dec	hl
	ld	e,(hl)
	call	_ms_open
	jr	c,9$
	ld	hl,#_ms_page_vid
	ld	e,MS_SHOWN(iy)
	ld	d,#0
	add	hl,de
	ld	a,(hl)
	ld	(_ms_shown_vid),a
	ld	de,#ZONE_BASE
	jr	1$
9$:	ld	de,#0
1$:	pop	hl
	pop	bc
	pop	bc
	inc	sp
	jp	(hl)
