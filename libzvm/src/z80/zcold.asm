; Z-machine V3 core, cold half: the zvm.h entry points other than
; zvm_run (binding, the resident area, header validation, setters,
; inspection, input and the tokenizer) and the rare opcodes the hot half
; calls (show_status, div/mod, random, print_num, print_char, verify,
; insert/remove_obj, put_prop, load, pull and the rest).  It may live in
; any code segment: the hot half reaches it through the banked adapter, and
; it reaches resident story bytes through the hot half's zc_dynrw.
;
; Binding: one context at a time.  zvm_init/zvm_init_memory bind the
; caller's zvm_t (its storage holds the evaluation stack, the frame
; records and the cold fields below); zvm_release unbinds it.  A call
; naming another context while one is bound returns ZVM_ESTATE.
	.module zcold

	.globl zc_loc, zc_nloc, zc_a0, zc_a1, zc_a2, zc_a3, zc_argc, zc_svar
	.globl zc_pc, zc_pcpg, zc_pcwin, zc_cur, zc_curhi, zc_winhi
	.globl zc_work, zc_raw, zc_istart, zc_ipg, zc_iprev, zc_ppg, zc_ilog
	.globl zc_plog, zc_badpc, zc_opend, zc_flog, zc_sp, zc_sbase, zc_fc, zc_nlim, zc_gall
	.globl zc_frame, zc_stk, zc_frames, zc_glob, zc_vmax, zc_globals
	.globl zc_objects, zc_abbr, zc_static, zc_size, zc_small, zc_flat
	.globl zc_flathi, zc_vm, zc_valid, zc_tpend
	.globl zc_runsp, zc_tmp, zc_rdcb, zc_wrcb, zc_muser, zc_pgcb
	.globl zc_gen, zc_outcb, zc_ouser, zc_status, zc_error
	.globl zc_brs, zc_bro, zc_tc, zc_tend, zc_end, zc_mode
	.globl zc_reshi, zc_resbase, zc_resview, zc_vmaxr, zc_ltag
	.globl zc_lastrg, zc_coldb, zc_coldtab

	.globl zc_rdb, zc_rdb3, zc_rdw, zc_rdw3, zc_wrb, zc_wrb3, zc_wrw
	.globl zc_lt_size, zc_setpc, zc_pclog, zc_regen, zc_show
	.globl zc_rdv, zc_wrv, zc_print, zc_outb, zc_chan, zc_prop
	.globl zc_logical, zc_calliy, zc_wrb3n, zc_cidx, zc_cgetstore
	.globl zc_cgetbranch, zc_rdvi, zc_wrvi, zc_brdo, zc_ebounds
	.globl zc_entry, zc_links, zc_attr, zc_prop_addr, zv_status_update
	.globl zo_next, zo_store, zo_branch, zo_argc
	.globl zc_lend, zob_nul, zob_cl, zob_us, zob_gen, zsh_us, zsh_cb, zc_ffb


; This module's code segment ordinal: 0 here, the placer's ordinal when
; the module is placed in a code segment.
b_zcold == 0
	.globl b_zcold, zk_ordinal

	.globl _zv_op
	.globl _zvm_init, _zvm_init_memory, _zvm_set_page_access, _zvm_reset
	.globl _zvm_release, _zvm_set_output_callback, _zvm_set_status_callback
	.globl _zvm_seed_random, _zvm_set_story_checksum, _zvm_submit_input
	.globl _zvm_status, _zvm_error, _zvm_program_counter, _zvm_fault_address
	.globl _zvm_fault_opcode, _zvm_previous_address, _zvm_read_byte
	.globl _zvm_read_word, _zvm_write_byte, _zvm_stack_push, _zvm_stack_pop
	.globl _zvm_global, _zvm_object_links, _zvm_object_attribute
	.globl _zvm_object_property, _zvm_zork_room, _zvm_set_resident

E_OK		= 0
E_INVAL		= 1
E_VERSION	= 2
E_HEADER	= 3
E_BOUNDS	= 4
E_READONLY	= 5
E_STACK		= 6
E_STATE		= 7
E_UNSUP		= 8
E_DIVZERO	= 9

S_INPUT		= 1
S_FINISHED	= 5
S_FAULT		= 6

PG_BAD		= 0xFE
PG_LOG		= 0xFD

; The caller's zvm_t while bound.
ZV_DICT		= 0		; dictionary address
ZV_CKSUM	= 2		; story checksum (supplied or computed)
ZV_HCK		= 4		; header checksum
ZV_CKV		= 6		; 1: the story checksum is valid
ZV_RAND		= 7		; random state
ZV_PTEXT	= 9		; pending text and parse buffers
ZV_PPARSE	= 11
ZV_INPEND	= 13		; 1: sread waits for zvm_submit_input
ZV_STCB		= 14		; status callback and its user
ZV_SUSER	= 16
ZV_STACK	= 32		; 128 words
ZV_FRAMES	= 288		; 15 records of 38 bytes
ZV_LINE		= 864		; 128 bytes: a line of the resident area (zcore.asm)
ZV_SIZE		= 1088

	.area _CODE

; ---------------------------------------------------------------------------
; Context and frames.
; ---------------------------------------------------------------------------
; HL = vm -> A: 0 bound, 1 nothing bound, 2 another bound, 3 NULL.
; Keeps BC, DE, HL.
zk_ctx:
	ld	a,h
	or	l
	ld	a,#3
	ret	z
	push	de
	ld	de,(zc_vm)
	ld	a,d
	or	e
	ld	a,#1
	jr	z,2$
	ld	a,h
	cp	d
	jr	nz,1$
	ld	a,l
	cp	e
	jr	nz,1$
	sub	a
	jr	2$
1$:	ld	a,#2
2$:	pop	de
	ret

; A = 0 if HL is the bound context and the story size is nonzero.
zk_live:
	call	zk_ctx
	or	a
	ret	nz
	push	hl
	ld	hl,(zc_size)
	ld	a,h
	or	l
	ld	a,(zc_size+2)
	or	h
	or	l
	pop	hl
	ld	a,#1
	ret	z
	sub	a
	ret

; IY = the bound zvm_t.
zk_iy:
	ld	iy,(zc_vm)
	ret

; Zero BC bytes at HL.
zk_zero:
	ld	a,b
	or	c
	ret	z
	ld	(hl),#0
	dec	bc
	ld	a,b
	or	c
	ret	z
	ld	d,h
	ld	e,l
	inc	de
	ldir
	ret

; Inspection: windowed bytes through the byte callbacks, the window as
; the generation byte says.
zk_inspect:
	sub	a
	call	zc_lend
	jp	zc_regen

; A 32-byte frame at IX for routines that need scratch; they leave
; through `jp zk_leavef`.
	.macro	ENTERF
	push	ix
	ld	ix,#-32
	add	ix,sp
	ld	sp,ix
	.endm
; Leave it; A and F kept, BC clobbered.
zk_leavef:
	ld	sp,ix
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	pop	ix
	ret

zk_einval:
	ld	a,#E_INVAL
	ret
zk_estate:
	ld	a,#E_STATE
	ret
zk_ebounds:
	ld	a,#E_BOUNDS
	ret

; ---------------------------------------------------------------------------
; Binding and header validation.
; ---------------------------------------------------------------------------
; Bind HL: zero it and the core's state.
zk_bind:
	push	hl
	ld	bc,#ZV_SIZE
	call	zk_zero
	ld	hl,#zc_end
	ld	de,#zc_loc
	or	a
	sbc	hl,de
	ld	b,h
	ld	c,l
	ex	de,hl
	call	zk_zero
	ld	hl,#zob_nul		; no output callback
	ld	(zob_cl+1),hl
	ld	hl,#zc_ffb		; no generation byte
	ld	(zob_gen+1),hl
	pop	hl
	ld	(zc_vm),hl
	ld	de,#ZV_STACK
	add	hl,de
	ld	(zc_stk),hl
	ld	hl,(zc_vm)
	ld	de,#ZV_FRAMES
	add	hl,de
	ld	(zc_frames),hl
	; the cold routines the hot half calls (COLD k in zcore.asm)
	ld	hl,#zk_coldlist
	ld	de,#zc_coldtab
	ld	bc,#2*1
	ldir
	call	zk_ordinal
	ld	a,#0xFF
	ld	(zc_cur),a
	ld	a,#1
	ld	(zc_curhi),a
	ld	a,#PG_BAD
	ld	(zc_ipg),a
	ld	(zc_ppg),a
	ld	a,#PG_LOG
	ld	(zc_pcpg),a
	ret

; The table of COLD k (zcore.asm), in its order.
zk_coldlist:
	.dw	_zv_op

; Story size from C:HL (B = bits 24-31): at most 20000h (V3's 128 KiB).
zk_setsize:
	ld	a,b
	or	a
	jr	nz,1$
	ld	a,c
	cp	#2
	jr	c,2$
	jr	nz,1$
	ld	a,h
	or	l
	jr	z,2$
1$:	ld	hl,#0
	ld	c,#2
2$:	ld	(zc_size),hl
	ld	a,c
	ld	(zc_size+2),a
	or	a
	ld	a,#1
	jr	z,3$
	sub	a
3$:	ld	(zc_small),a
	; the last region: (size - 1) >> 13
	ld	a,h
	or	l
	jr	nz,4$
	dec	c
4$:	dec	hl
	ld	a,h
	rlca
	rlca
	rlca
	and	#7
	ld	b,a
	ld	a,c
	add	a,a
	add	a,a
	add	a,a
	or	b
	ld	(zc_lastrg),a
	ret

; Validate the V3 header; A = error (zc_error on failure).
zk_validate:
	call	zk_iy
	ld	de,#0
	call	zc_rdb
	jp	c,zk_vfail
	cp	#3
	ld	a,#E_VERSION
	jp	nz,zk_vfail
	ld	de,#6
	call	zc_rdw
	jp	c,zk_vfail
	ld	(zc_badpc),de
	ld	de,#0x0A
	call	zc_rdw
	jp	c,zk_vfail
	ld	(zc_objects),de
	ld	de,#0x0C
	call	zc_rdw
	jp	c,zk_vfail
	ld	(zc_globals),de
	ld	de,#0x0E
	call	zc_rdw
	jp	c,zk_vfail
	ld	(zc_static),de
	ld	de,#0x08
	call	zc_rdw
	jp	c,zk_vfail
	call	zk_iy
	ld	ZV_DICT(iy),e
	ld	ZV_DICT+1(iy),d
	ld	de,#0x18
	call	zc_rdw
	jp	c,zk_vfail
	ld	(zc_abbr),de
	ld	de,#0x1A
	call	zc_rdw
	jp	c,zk_vfail
	ld	a,d
	or	e
	ld	a,#E_HEADER
	jp	z,zk_vfail
	ex	de,hl
	add	hl,hl
	ld	(zc_tend),hl		; declared length
	ld	a,#0
	rla
	ld	(zc_tend+2),a
	; static memory >= 64
	ld	hl,(zc_static)
	ld	de,#64
	or	a
	sbc	hl,de
	jp	c,zk_vhdr
	; static <= size
	ld	de,(zc_static)
	dec	de
	ld	c,#0
	call	zc_lt_size
	jp	nc,zk_vhdr
	; pc < size
	ld	de,(zc_badpc)
	ld	c,#0
	call	zc_lt_size
	jp	nc,zk_vhdr
	; declared <= size
	ld	de,(zc_tend)
	ld	a,(zc_tend+2)
	ld	c,a
	ld	a,d
	or	e
	jr	nz,1$
	dec	c
1$:	dec	de
	call	zc_lt_size
	jp	nc,zk_vhdr
	; globals + 480 <= size
	ld	hl,(zc_globals)
	ld	de,#479
	call	zk_end_in
	jp	nc,zk_vhdr
	; objects + 62 <= size
	ld	hl,(zc_objects)
	ld	de,#61
	call	zk_end_in
	jp	nc,zk_vhdr
	ld	de,#0x1C
	call	zc_rdw
	jp	c,zk_vfail
	call	zk_iy
	ld	ZV_HCK(iy),e
	ld	ZV_HCK+1(iy),d
	ld	a,(zc_flat)
	or	a
	jr	z,3$
	; flat: the checksum of [64, declared)
	ld	hl,(zc_tend)
	ld	de,#64
	or	a
	sbc	hl,de
	ld	b,h
	ld	c,l
	ld	de,#0
	jr	c,2$
	jr	z,2$
	ld	a,(zc_flathi)
	ld	h,a
	ld	l,#64
4$:	ld	a,(hl)
	add	a,e
	ld	e,a
	jr	nc,5$
	inc	d
5$:	inc	hl
	dec	bc
	ld	a,b
	or	c
	jr	nz,4$
2$:	call	zk_iy
	ld	ZV_CKSUM(iy),e
	ld	ZV_CKSUM+1(iy),d
	ld	ZV_CKV(iy),#1
3$:	call	zk_iy
	ld	ZV_RAND(iy),#0xE1
	ld	ZV_RAND+1(iy),#0xAC
	ld	a,#1
	ld	(zc_fc),a
	ld	(zc_valid),a
	call	zk_stk0
	ld	(zc_status),a
	ld	(zc_error),a
	ret

; An empty evaluation stack, the root frame's locals (none).  A = 0;
; keeps BC, DE, HL.
zk_stk0:
	push	hl
	ld	hl,(zc_stk)
	ld	(zc_sp),hl
	ld	(zc_sbase),hl
	pop	hl
	ld	a,#1
	ld	(zc_nlim),a
	sub	a
	ld	(zc_nloc),a
	ret
zk_vhdr:
	ld	a,#E_HEADER
zk_vfail:
	ld	(zc_error),a
	ret

; CF = 1 iff HL + DE (17-bit) < story size.
zk_end_in:
	add	hl,de
	ex	de,hl
	ld	c,#0
	jr	nc,1$
	inc	c
1$:	jp	zc_lt_size

; zc_glob and zc_vmax for globals read and written at native address HL
; (global 16's word), the fast range ending at logical DE.
zk_globals:
	ld	bc,#-32
	add	hl,bc
	ld	(zc_glob),hl
	sub	a
	ld	(zc_gall),a
	; the static base ends it too
	ld	hl,(zc_static)
	or	a
	sbc	hl,de
	jr	nc,1$
	ld	de,(zc_static)
1$:	ex	de,hl
	ld	de,(zc_globals)
	or	a
	sbc	hl,de			; bytes of globals inside the range
	ld	a,#16
	jr	c,3$
	srl	h
	rr	l			; words
	; all 240 (16-255) at an even address: no bound check (zc_dyn1)
	ld	a,(zc_glob)
	rrca
	jr	c,5$
	ld	a,h
	or	a
	jr	nz,6$
	ld	a,l
	cp	#240
	jr	c,5$
6$:	ld	a,#1
	ld	(zc_gall),a
5$:	ld	a,h
	or	a
	jr	nz,2$
	ld	a,l
	cp	#239
	jr	c,4$
2$:	ld	a,#239			; variable 255 takes the slow path
4$:	add	a,#16
3$:	ld	(zc_vmax),a
	ret

; zvm_error_t zvm_init(zvm_t *vm, uint8_t *story, uint32_t size)
_zvm_init::
	ld	iy,#2
	add	iy,sp
	call	zk_init
	pop	hl
	pop	bc
	pop	bc
	jp	(hl)
zk_init:
	ld	a,h
	or	l
	jp	z,zk_einval
	ld	a,d
	or	e
	jp	z,zk_einval
	call	zk_ctx
	cp	#2
	jp	z,zk_estate
	ld	a,e			; target: the buffer is 256-byte aligned
	or	a
	jp	nz,zk_einval
	ld	c,0(iy)
	ld	b,1(iy)
	push	bc
	ld	c,2(iy)
	ld	b,3(iy)
	push	bc
	push	de
	call	zk_bind
	pop	de
	pop	bc
	pop	hl
	push	de
	call	zk_setsize
	pop	de
	ld	a,#1
	ld	(zc_flat),a
	call	zc_lend
	ld	hl,#zc_cur		; the window never moves
	ld	(zob_gen+1),hl
	ld	a,d
	ld	(zc_flathi),a
	call	zk_validate
	or	a
	ret	nz
	; globals straight in the buffer
	ld	a,(zc_flathi)
	ld	h,a
	ld	l,#0
	ld	de,(zc_globals)
	add	hl,de
	ld	de,#0xFFFF
	call	zk_globals
	sub	a
	ret

; zvm_error_t zvm_init_memory(zvm_t *vm, read, write, void *user, uint32_t size)
_zvm_init_memory::
	ld	iy,#2
	add	iy,sp
	call	zk_initm
	pop	hl
	pop	bc
	pop	bc
	pop	bc
	pop	bc
	jp	(hl)
zk_initm:
	ld	a,h
	or	l
	jp	z,zk_einval
	ld	a,d
	or	e
	jp	z,zk_einval
	ld	a,0(iy)
	or	1(iy)
	jp	z,zk_einval
	call	zk_ctx
	cp	#2
	jp	z,zk_estate
	ld	c,4(iy)
	ld	b,5(iy)
	push	bc
	ld	c,6(iy)
	ld	b,7(iy)
	push	bc
	ld	c,2(iy)
	ld	b,3(iy)
	push	bc			; user
	ld	c,0(iy)
	ld	b,1(iy)
	push	bc			; write
	push	de			; read
	call	zk_bind
	pop	hl
	ld	(zc_rdcb),hl
	pop	hl
	ld	(zc_wrcb),hl
	pop	hl
	ld	(zc_muser),hl
	ld	(zsh_us+1),hl
	pop	bc
	pop	hl
	call	zk_setsize
	sub	a
	call	zc_lend
	jp	zk_validate

; zvm_error_t zvm_set_page_access(zvm_t *vm, page, const volatile uint8_t *generation)
_zvm_set_page_access::
	ld	iy,#2
	add	iy,sp
	call	zk_spa
	pop	hl
	pop	bc
	jp	(hl)
zk_spa:
	ld	a,h
	or	l
	jp	z,zk_einval
	ld	a,d
	or	e
	jr	z,1$
	ld	a,0(iy)
	or	1(iy)
	jp	z,zk_einval
1$:	call	zk_ctx
	or	a
	jp	nz,zk_estate
	ld	a,(zc_flat)
	or	a
	jp	nz,zk_estate
	ld	hl,(zc_rdcb)
	ld	a,h
	or	l
	jp	z,zk_estate
	ld	(zc_pgcb),de
	ld	(zsh_cb+1),de
	ld	l,0(iy)
	ld	h,1(iy)
	ld	(zc_gen),hl
	ld	a,h
	or	l
	jr	nz,2$
	ld	hl,#zc_ffb
2$:	ld	(zob_gen+1),hl
	ld	a,#0xFF
	ld	(zc_cur),a
	ld	a,#1
	ld	(zc_curhi),a
	sub	a
	ret

; zvm_error_t zvm_set_resident(zvm_t *vm, uint8_t view, uint8_t *base,
;                              uint16_t length)
_zvm_set_resident::
	ld	iy,#2
	add	iy,sp
	call	zk_res
	pop	hl
	pop	bc
	pop	bc
	inc	sp
	jp	(hl)
zk_res:
	ld	a,h
	or	l
	jp	z,zk_einval
	call	zk_ctx
	or	a
	jp	nz,zk_estate
	ld	a,(zc_flat)
	or	a
	jp	nz,zk_estate
	ld	a,0(iy)			; a view
	or	a
	jp	z,zk_einval
	ld	a,1(iy)			; base 256-byte aligned
	or	a
	jp	nz,zk_einval
	ld	l,3(iy)
	ld	h,4(iy)			; length: 1..4000h
	ld	a,h
	or	l
	jp	z,zk_einval
	ld	de,#0x4001
	or	a
	sbc	hl,de
	add	hl,de
	jp	nc,zk_einval
	; at most the story size; a multiple of 256 unless it is the size
	ld	a,(zc_size+2)
	or	a
	jr	nz,1$
	ld	de,(zc_size)
	ex	de,hl
	or	a
	sbc	hl,de
	ex	de,hl
	jp	c,zk_einval
	jr	z,2$
1$:	ld	a,l
	or	a
	jp	nz,zk_einval
2$:	; zc_reshi = the length's pages; base + length <= 10000h
	ld	a,l
	or	a
	ld	a,h
	jr	z,3$
	inc	a
3$:	ld	b,a
	add	a,2(iy)
	jr	nc,4$
	jp	nz,zk_einval
4$:	ld	a,b
	ld	(zc_reshi),a
	ld	a,2(iy)
	ld	(zc_resbase),a
	ld	a,0(iy)
	ld	(zc_resview),a
	ld	a,#0xFF
	ld	(zc_ltag),a
	; globals read and written at base + address while the area is shown
	ex	de,hl			; DE = the length
	ld	h,2(iy)
	ld	l,#0
	ld	bc,(zc_globals)
	add	hl,bc
	call	zk_globals
	ld	a,(zc_vmax)
	ld	(zc_vmaxr),a
	sub	a
	ld	(zc_vmax),a
	ret

; zvm_error_t zvm_reset(zvm_t *vm)
_zvm_reset::
	ld	a,h
	or	l
	jp	z,zk_einval
	call	zk_ctx
	or	a
	jp	nz,zk_estate
	ld	hl,#0
	ld	(zc_badpc),hl
	sub	a
	ld	(zc_badpc+2),a
	ld	a,#PG_LOG
	ld	(zc_pcpg),a
	sub	a
	call	zk_inspect
	ld	de,#6
	call	zc_rdw
	ret	c
	ld	(zc_badpc),de
	call	zk_stk0
	ld	(zc_status),a
	ld	(zc_error),a
	ld	(zc_tpend),a		; no yielded text
	inc	a
	ld	(zc_fc),a
	sub	a
	ret

; void zvm_release(zvm_t *vm)
_zvm_release::
	ld	a,h
	or	l
	ret	z
	call	zk_ctx
	push	af
	ld	bc,#ZV_SIZE
	call	zk_zero
	pop	af
	or	a
	ret	nz
	ld	hl,#0
	ld	(zc_vm),hl
	ld	(zc_size),hl
	sub	a
	ld	(zc_size+2),a
	ld	(zc_valid),a
	ret

; zvm_error_t zvm_set_output_callback(zvm_t *vm, zvm_output_fn, void *user)
_zvm_set_output_callback::
	call	zk_setter
	jr	nz,1$
	ld	(zc_outcb),de
	ld	a,d
	or	e
	jr	nz,2$
	ld	de,#zob_nul		; none: nothing written or charged
2$:	ld	(zob_cl+1),de
	ld	hl,#2
	add	hl,sp
	ld	a,(hl)
	inc	hl
	ld	h,(hl)
	ld	l,a
	ld	(zc_ouser),hl
	ld	(zob_us+1),hl
	sub	a
1$:	pop	hl
	pop	bc
	jp	(hl)

; A = 0 (Z) if HL is the bound live context, else A = the error (NZ).
zk_setter:
	call	zk_ctx
	cp	#2
	jr	z,1$
	or	a
	jr	nz,2$
	call	zk_live
	or	a
	ret	z
2$:	ld	a,#E_INVAL
	or	a
	ret
1$:	ld	a,#E_STATE
	or	a
	ret

; zvm_error_t zvm_set_status_callback(zvm_t *vm, zvm_status_fn, void *user)
_zvm_set_status_callback::
	call	zk_setter
	jr	nz,1$
	call	zk_iy
	ld	ZV_STCB(iy),e
	ld	ZV_STCB+1(iy),d
	ld	hl,#2
	add	hl,sp
	ld	a,(hl)
	ld	ZV_SUSER(iy),a
	inc	hl
	ld	a,(hl)
	ld	ZV_SUSER+1(iy),a
	push	de
	call	zk_inspect
	ld	de,#1
	call	zc_rdb
	pop	hl
	jr	c,2$
	ld	c,a
	res	0,c
	ld	a,h
	or	l
	jr	z,3$
	set	0,c
3$:	ld	de,#1
	call	zc_wrb
	jr	c,1$
	sub	a
	jr	1$
2$:	ld	a,#E_BOUNDS
1$:	pop	hl
	pop	bc
	jp	(hl)

; zvm_error_t zvm_seed_random(zvm_t *vm, uint16_t seed)
_zvm_seed_random::
	call	zk_setter
	ret	nz
	ld	a,d
	or	e
	jr	nz,1$
	ld	de,#0xACE1
1$:	call	zk_iy
	ld	ZV_RAND(iy),e
	ld	ZV_RAND+1(iy),d
	sub	a
	ret

; zvm_error_t zvm_set_story_checksum(zvm_t *vm, uint16_t checksum)
_zvm_set_story_checksum::
	call	zk_setter
	ret	nz
	call	zk_iy
	ld	ZV_CKSUM(iy),e
	ld	ZV_CKSUM+1(iy),d
	ld	ZV_CKV(iy),#1
	sub	a
	ret

; zvm_status_t zvm_status(const zvm_t *vm)
_zvm_status::
	call	zk_live
	or	a
	ld	a,#S_FAULT
	ret	nz
	ld	a,(zc_status)
	ret

; zvm_error_t zvm_error(const zvm_t *vm)
_zvm_error::
	call	zk_live
	or	a
	ld	a,#E_INVAL
	ret	nz
	ld	a,(zc_error)
	ret

; uint32_t zvm_program_counter(const zvm_t *vm): DE low, HL high.
_zvm_program_counter::
	call	zk_ctx
	call	zk_u32
	ret	nz
	ld	hl,(zc_pc)
	ld	a,(zc_pcpg)
	jr	zk_ret_log

; Z: A = 0 bound; otherwise the zero-context or NULL value, NZ.
zk_u32:
	or	a
	ret	z
	dec	a
	jr	nz,1$
	ld	de,#0
	ld	h,d
	ld	l,e
	inc	a			; NZ
	ret
1$:	ld	de,#0xFFFF
	ld	h,d
	ld	l,e
	ret

; A = region of native HL (PG_LOG/PG_BAD: the logical address at IY).
zk_ret_log:
	cp	#PG_LOG
	jr	nc,1$
	call	zc_logical
	jr	2$
1$:	ld	de,(zc_badpc)
	ld	a,(zc_badpc+2)
	ld	c,a
2$:	ld	l,c
	ld	h,#0
	ret
zk_ret_ilog:
	cp	#PG_LOG
	jr	c,zk_ret_log
	ld	e,0(iy)
	ld	d,1(iy)
	ld	l,2(iy)
	ld	h,#0
	ret

; uint32_t zvm_fault_address(const zvm_t *vm)
_zvm_fault_address::
	call	zk_ctx
	call	zk_u32
	ret	nz
	ld	iy,#zc_ilog
	ld	hl,(zc_istart)
	ld	a,(zc_ipg)
	jr	zk_ret_ilog

; uint32_t zvm_previous_address(const zvm_t *vm)
_zvm_previous_address::
	call	zk_ctx
	call	zk_u32
	ret	nz
	ld	iy,#zc_plog
	ld	hl,(zc_iprev)
	ld	a,(zc_ppg)
	jr	zk_ret_ilog

; uint8_t zvm_fault_opcode(const zvm_t *vm): libzvm's numbering.
_zvm_fault_opcode::
	call	zk_ctx
	or	a
	jr	z,1$
	dec	a
	ld	a,#0
	ret	z
	ld	a,#0xFF
	ret
1$:	ld	a,(zc_raw)
	cp	#0x80
	jr	nc,2$
	and	#0x1F
	ret
2$:	cp	#0xC0
	jr	nc,4$
	ld	b,a
	and	#0x30
	cp	#0x30
	ld	a,b
	jr	z,3$
	and	#0x0F
	add	a,#128
	ret
3$:	and	#0x0F
	add	a,#176
	ret
4$:	bit	5,a
	jr	nz,5$
	and	#0x1F
	ret
5$:	and	#0x1F
	add	a,#224
	ret

; ---------------------------------------------------------------------------
; Inspection.
; ---------------------------------------------------------------------------
; C:DE = the 32-bit address at IY (CF = 1 when bits 24-31 are set).
zk_addr_iy:
	ld	e,0(iy)
	ld	d,1(iy)
	ld	c,2(iy)
	ld	a,3(iy)
	or	a
	ret	z
	ld	a,#E_BOUNDS
	scf
	ret

; zvm_error_t zvm_read_byte(const zvm_t *vm, uint32_t address, uint8_t *out)
_zvm_read_byte::
	ld	iy,#2
	add	iy,sp
	call	zk_rb
	pop	hl
	pop	bc
	pop	bc
	pop	bc
	jp	(hl)
zk_rb:
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	cp	#2
	jp	z,zk_estate
	or	a
	jp	nz,zk_ebounds
	ld	l,4(iy)
	ld	h,5(iy)
	ld	a,h
	or	l
	jp	z,zk_ebounds
	push	hl
	call	zk_addr_iy
	call	nc,zk_rb3
	pop	hl
	jp	c,zk_ebounds_a
	ld	(hl),a
	sub	a
	ret
zk_ebounds_a:
	ret				; A holds the error

; A = byte at C:DE through the inspection path, CF = 1 with A = error.
zk_rb3:
	push	bc
	push	de
	call	zc_lt_size
	pop	de
	pop	bc
	jr	nc,1$
	call	zk_inspect
	jp	zc_rdb3
1$:	ld	a,#E_BOUNDS
	scf
	ret

; zvm_error_t zvm_read_word(const zvm_t *vm, uint32_t address, uint16_t *out)
_zvm_read_word::
	ld	iy,#2
	add	iy,sp
	call	zk_rw
	pop	hl
	pop	bc
	pop	bc
	pop	bc
	jp	(hl)
zk_rw:
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	ld	l,4(iy)
	ld	h,5(iy)
	ld	b,a
	ld	a,h
	or	l
	jp	z,zk_einval
	ld	a,b
	cp	#2
	jp	z,zk_estate
	or	a
	jp	nz,zk_ebounds
	push	hl
	call	zk_addr_iy
	jr	c,2$
	call	zk_rb3
	jr	c,1$
	ld	b,a
	inc	e
	jr	nz,3$
	inc	d
	jr	nz,3$
	inc	c
	jr	z,2$			; past 24 bits
3$:	push	bc
	call	zk_rb3
	pop	bc
	jr	c,1$
	pop	hl
	ld	(hl),a
	inc	hl
	ld	(hl),b
	sub	a
	ret
2$:	ld	a,#E_BOUNDS
1$:	pop	hl
	ret

; zvm_error_t zvm_write_byte(zvm_t *vm, uint32_t address, uint8_t value)
_zvm_write_byte::
	ld	iy,#2
	add	iy,sp
	call	zk_wb
	pop	hl
	pop	bc
	pop	bc
	inc	sp
	jp	(hl)
zk_wb:
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	cp	#2
	jp	z,zk_estate
	or	a
	jp	nz,zk_ebounds
	call	zk_addr_iy
	jp	c,zk_ebounds
	push	bc
	push	de
	call	zc_lt_size
	pop	de
	pop	bc
	jp	nc,zk_ebounds
	call	zk_inspect
	ld	b,c
	ld	c,4(iy)
	call	zc_wrb3n
	ret	c
	sub	a
	ret

; zvm_error_t zvm_stack_push(zvm_t *vm, uint16_t value)
_zvm_stack_push::
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	or	a
	jp	nz,zk_estate
	ld	a,(zc_fc)
	or	a
	jp	z,zk_estate
	sub	a
	call	zc_wrv
	ret	c
	sub	a
	ret

; zvm_error_t zvm_stack_pop(zvm_t *vm, uint16_t *value)
_zvm_stack_pop::
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	ld	b,a
	ld	a,d
	or	e
	jp	z,zk_estate
	ld	a,b
	or	a
	jp	nz,zk_estate
	ld	a,(zc_fc)
	or	a
	jp	z,zk_estate
	push	de
	sub	a
	call	zc_rdv
	pop	hl
	ret	c
	ld	(hl),e
	inc	hl
	ld	(hl),d
	sub	a
	ret

; zvm_error_t zvm_global(const zvm_t *vm, uint8_t index, uint16_t *value)
_zvm_global::
	ld	iy,#2
	add	iy,sp
	ld	a,0(iy)
	ld	e,1(iy)
	ld	d,2(iy)
	call	zk_global
	pop	hl
	pop	bc
	inc	sp
	jp	(hl)
; HL = vm, A = index, DE = destination.
zk_global:
	ld	b,a
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	ld	c,a
	ld	a,b
	cp	#240
	jp	nc,zk_einval
	ld	a,d
	or	e
	jp	z,zk_einval
	ld	a,c
	cp	#2
	jp	z,zk_estate
	or	a
	jp	nz,zk_ebounds
	push	de
	call	zk_inspect
	ld	l,b
	ld	h,#0
	add	hl,hl
	ld	de,(zc_globals)
	add	hl,de
	ex	de,hl
	ld	c,#0
	jr	nc,1$
	inc	c
1$:	call	zc_rdw3
	pop	hl
	ret	c
	ld	(hl),e
	inc	hl
	ld	(hl),d
	sub	a
	ret

; zvm_error_t zvm_zork_room(const zvm_t *vm, uint16_t *room)
_zvm_zork_room::
	sub	a
	jr	zk_global

; zvm_error_t zvm_object_links(const zvm_t *vm, uint8_t object, uint8_t *parent,
;                              uint8_t *sibling, uint8_t *child)
_zvm_object_links::
	ld	iy,#2
	add	iy,sp
	call	zk_links
	pop	hl
	pop	bc
	pop	bc
	pop	bc
	inc	sp
	jp	(hl)
zk_links:
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	ld	b,a
	ld	a,1(iy)
	or	2(iy)
	jp	z,zk_einval
	ld	a,3(iy)
	or	4(iy)
	jp	z,zk_einval
	ld	a,5(iy)
	or	6(iy)
	jp	z,zk_einval
	ld	a,0(iy)
	or	a
	jr	z,1$
	ld	a,b
	cp	#2
	jp	z,zk_estate
	or	a
	jp	nz,zk_ebounds
	call	zk_inspect
	ld	a,0(iy)
	push	iy
	call	zc_links
	pop	iy
	ret	c
	jr	2$
1$:	ld	bc,#0
	ld	d,b
2$:	ld	l,1(iy)
	ld	h,2(iy)
	ld	(hl),b
	ld	l,3(iy)
	ld	h,4(iy)
	ld	(hl),c
	ld	l,5(iy)
	ld	h,6(iy)
	ld	(hl),d
	sub	a
	ret

; zvm_error_t zvm_object_attribute(const zvm_t *vm, uint8_t object,
;                                  uint8_t attribute, uint8_t *set)
_zvm_object_attribute::
	ld	iy,#2
	add	iy,sp
	call	zk_attr
	pop	hl
	pop	bc
	pop	bc
	jp	(hl)
zk_attr:
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	ld	b,a
	ld	a,2(iy)
	or	3(iy)
	jp	z,zk_einval
	ld	a,1(iy)
	cp	#32
	jp	nc,zk_einval
	ld	a,0(iy)
	or	a
	jp	z,zk_einval
	ld	a,b
	cp	#2
	jp	z,zk_estate
	or	a
	jp	nz,zk_ebounds
	call	zk_inspect
	sub	a
	ld	(zc_mode),a
	ld	b,1(iy)
	ld	a,0(iy)
	push	iy
	call	zc_attr
	pop	iy
	ret	c
	ld	l,2(iy)
	ld	h,3(iy)
	ld	(hl),a
	sub	a
	ret

; zvm_error_t zvm_object_property(const zvm_t *vm, uint8_t object, uint8_t property,
;                                 uint8_t *out, uint8_t capacity, uint8_t *length)
_zvm_object_property::
	ld	iy,#2
	add	iy,sp
	call	zk_prop
	pop	hl
	pop	bc
	pop	bc
	pop	bc
	inc	sp
	jp	(hl)
zk_prop:
	call	zk_ctx
	cp	#3
	jp	z,zk_einval
	ld	b,a
	ld	a,2(iy)
	or	3(iy)
	jp	z,zk_einval
	ld	a,5(iy)
	or	6(iy)
	jp	z,zk_einval
	ld	a,1(iy)
	or	a
	jp	z,zk_einval
	cp	#32
	jp	nc,zk_einval
	ld	a,b
	cp	#2
	jp	z,zk_estate
	or	a
	jr	z,1$
	ld	a,0(iy)			; zero context: object 0 EINVAL, else EBOUNDS
	or	a
	jp	z,zk_einval
	jp	zk_ebounds
1$:	call	zk_inspect
	ld	b,0(iy)
	ld	a,1(iy)
	push	iy
	call	zc_prop_addr
	pop	iy
	ret	c
	ld	b,a			; length
	ld	a,c
	or	d
	or	e
	jr	nz,3$
	; the default word
	ld	a,1(iy)
	dec	a
	ld	l,a
	ld	h,#0
	add	hl,hl
	ld	de,(zc_objects)
	add	hl,de
	ex	de,hl
	ld	c,#0
	jr	nc,2$
	inc	c
2$:	push	iy
	call	zc_rdw3
	pop	iy
	ret	c
	ld	a,4(iy)
	cp	#2
	jp	c,zk_ebounds
	ld	l,2(iy)
	ld	h,3(iy)
	ld	(hl),d
	inc	hl
	ld	(hl),e
	ld	b,#2
	jr	5$
3$:	ld	a,4(iy)
	cp	b
	jp	c,zk_ebounds
	ld	l,2(iy)
	ld	h,3(iy)
	push	bc
4$:	push	hl
	push	bc
	push	iy
	call	zc_rdb3
	pop	iy
	pop	bc
	pop	hl
	jr	c,6$
	ld	(hl),a
	inc	hl
	inc	e
	jr	nz,7$
	inc	d
	jr	nz,7$
	inc	c
7$:	djnz	4$
	pop	bc
5$:	ld	l,5(iy)
	ld	h,6(iy)
	ld	(hl),b
	sub	a
	ret
6$:	pop	bc
	ret

; ---------------------------------------------------------------------------
; Input.
; ---------------------------------------------------------------------------
; zvm_error_t zvm_submit_input(zvm_t *vm, const char *text)
_zvm_submit_input::
	ld	a,h
	or	l
	jp	z,zk_einval
	ld	a,d
	or	e
	jp	z,zk_einval
	call	zk_ctx
	or	a
	jp	nz,zk_estate
	ld	a,(zc_status)
	cp	#S_INPUT
	jp	nz,zk_estate
	call	zk_iy
	ld	a,ZV_INPEND(iy)
	or	a
	jp	z,zk_estate
	ENTERF
	ld	0(ix),e			; text
	ld	1(ix),d
	call	zc_regen
	ld	a,#1
	call	zc_lend
	call	zk_iy
	ld	e,ZV_PTEXT(iy)
	ld	d,ZV_PTEXT+1(iy)
	call	zc_rdb			; capacity
	jp	c,zk_si_out
	or	a
	jr	nz,0$
	ld	a,#E_HEADER
	jp	zk_si_out
0$:	dec	a
	ld	b,a			; at most capacity - 1 characters
	; length = min(strlen, capacity - 1)
	ld	l,0(ix)
	ld	h,1(ix)
	ld	c,#0
1$:	ld	a,c
	cp	b
	jr	nc,2$
	ld	a,(hl)
	or	a
	jr	z,2$
	inc	hl
	inc	c
	jr	1$
2$:	ld	2(ix),c			; length
	ld	3(ix),#0		; index
	; at = text + 1 (17-bit)
	call	zk_iy
	ld	e,ZV_PTEXT(iy)
	ld	d,ZV_PTEXT+1(iy)
	ld	b,#0
	inc	de
	ld	a,d
	or	e
	jr	nz,3$
	inc	b
3$:	ld	a,3(ix)
	cp	2(ix)
	jr	nc,6$
	ld	l,0(ix)
	ld	h,1(ix)
	ld	c,a
	ld	a,b
	ld	b,#0
	add	hl,bc
	ld	b,a
	ld	a,(hl)
	cp	#0x41
	jr	c,4$
	cp	#0x5B
	jr	nc,4$
	add	a,#0x20
4$:	cp	#32
	jr	c,5$
	cp	#127
	jr	c,7$
5$:	ld	a,#0x3F
7$:	call	zc_wrb3
	jp	c,zk_si_out
	inc	3(ix)
	inc	e
	jr	nz,3$
	inc	d
	jr	nz,3$
	inc	b
	jr	3$
6$:	sub	a
	call	zc_wrb3
	jp	c,zk_si_out
	call	zk_tokenize
	jp	c,zk_si_out
	call	zk_iy
	ld	ZV_INPEND(iy),#0
	sub	a
	ld	(zc_status),a
zk_si_out:
	push	af
	sub	a
	call	zc_lend
	pop	af
	jp	zk_leavef

; Separator test: A = character -> CF = 1 error (A), else Z = separator.
; Keeps BC, DE (and the frame).
zk_issep:
	push	bc
	push	de
	ld	c,a
	call	zk_iy
	ld	e,ZV_DICT(iy)
	ld	d,ZV_DICT+1(iy)
	ld	a,d
	or	e
	jr	z,9$
	call	zc_rdb			; separator count
	jr	c,8$
	ld	b,a
	or	a
	jr	z,9$
1$:	inc	de
	push	bc
	ld	c,#0
	ld	a,d
	or	e
	jr	nz,2$
	inc	c
2$:	call	zc_rdb3
	pop	bc
	jr	c,8$
	cp	c
	jr	z,7$
	djnz	1$
9$:	or	#1			; NZ, NC: not a separator
	jr	8$
7$:	sub	a			; Z, NC
8$:	pop	de
	pop	bc
	ret

; Tokenize: text and parse at ZV_PTEXT / ZV_PPARSE.  IX frame:
;   4 text capacity, 5 parse capacity, 6 count, 7 pos, 8-10 cursor,
;   11 start, 12 n, 13 seen; zc_tc: the word (6 bytes) and the key (4).
zk_tokenize:
	call	zk_iy
	ld	e,ZV_PTEXT(iy)
	ld	d,ZV_PTEXT+1(iy)
	call	zc_rdb
	ret	c
	ld	4(ix),a
	call	zk_iy
	ld	e,ZV_PPARSE(iy)
	ld	d,ZV_PPARSE+1(iy)
	call	zc_rdb
	ret	c
	ld	5(ix),a
	; parse + 2 + 4 x capacity > static: EBOUNDS
	ld	l,a
	ld	h,#0
	add	hl,hl
	add	hl,hl
	inc	hl
	inc	hl
	add	hl,de
	jr	c,1$			; past 64 KiB
	ex	de,hl
	ld	hl,(zc_static)
	or	a
	sbc	hl,de
	jr	nc,2$
1$:	ld	a,#E_BOUNDS
	scf
	ret
2$:	ld	6(ix),#0
	ld	7(ix),#1
	call	zk_iy
	ld	e,ZV_PTEXT(iy)
	ld	d,ZV_PTEXT+1(iy)
	ld	b,#0
	inc	de
	ld	a,d
	or	e
	jr	nz,3$
	inc	b
3$:	ld	8(ix),e
	ld	9(ix),d
	ld	10(ix),b
zk_tk_loop:
	ld	a,7(ix)
	cp	4(ix)
	jp	nc,zk_tk_done
	call	zk_tk_char
	ret	c
	or	a
	jp	z,zk_tk_done
	ld	c,a
	call	zk_issep
	ret	c
	push	af			; Z = separator
	ld	a,c
	cp	#0x20
	jr	nz,1$
	pop	af
	call	zk_tk_adv
	jr	zk_tk_loop
1$:	ld	a,7(ix)
	ld	11(ix),a		; start
	pop	af
	jr	nz,2$
	; a separator is a word of its own
	ld	a,c
	ld	(zc_tc),a
	ld	12(ix),#1
	call	zk_tk_adv
	jr	4$
2$:	ld	12(ix),#0
	ld	13(ix),#0
3$:	ld	a,7(ix)
	cp	4(ix)
	jr	nc,4$
	call	zk_tk_char
	ret	c
	or	a
	jr	z,4$
	cp	#0x20
	jr	z,4$
	ld	c,a
	call	zk_issep
	ret	c
	jr	z,4$
	ld	a,13(ix)
	cp	#6
	jr	nc,5$
	ld	e,a
	ld	d,#0
	ld	hl,#zc_tc
	add	hl,de
	ld	a,c
	cp	#0x41
	jr	c,6$
	cp	#0x5B
	jr	nc,6$
	add	a,#0x20
6$:	ld	(hl),a
	inc	13(ix)
5$:	ld	a,12(ix)
	inc	a
	jr	z,7$
	ld	12(ix),a
7$:	call	zk_tk_adv
	jr	3$
4$:	call	zk_lookup		; DE = dictionary entry
	ret	c
	ld	a,6(ix)
	cp	5(ix)
	jp	nc,zk_tk_loop
	; parse + 2 + 4 x count
	push	de
	ld	l,a
	ld	h,#0
	add	hl,hl
	add	hl,hl
	inc	hl
	inc	hl
	call	zk_iy
	ld	e,ZV_PPARSE(iy)
	ld	d,ZV_PPARSE+1(iy)
	add	hl,de
	ex	de,hl
	ld	b,#0
	jr	nc,8$
	inc	b
8$:	pop	hl			; the entry
	ld	a,h
	call	zk_tk_put
	ret	c
	ld	a,l
	call	zk_tk_put
	ret	c
	ld	a,12(ix)
	call	zk_tk_put
	ret	c
	ld	a,11(ix)
	call	zk_tk_put
	ret	c
	inc	6(ix)
	jp	zk_tk_loop
zk_tk_done:
	call	zk_iy
	ld	e,ZV_PPARSE(iy)
	ld	d,ZV_PPARSE+1(iy)
	ld	b,#0
	inc	de
	ld	a,d
	or	e
	jr	nz,1$
	inc	b
1$:	ld	a,6(ix)
	jp	zc_wrb3

; Write A at B:DE and step.  Keeps HL.
zk_tk_put:
	push	hl
	call	zc_wrb3
	pop	hl
	ret	c
	inc	e
	ret	nz
	inc	d
	ret	nz
	inc	b
	or	a
	ret

; A = the character at the cursor.
zk_tk_char:
	ld	e,8(ix)
	ld	d,9(ix)
	ld	c,10(ix)
	jp	zc_rdb3

; cursor + 1, pos + 1.
zk_tk_adv:
	inc	7(ix)
	inc	8(ix)
	ret	nz
	inc	9(ix)
	ret	nz
	inc	10(ix)
	ret

; Dictionary key of the word at zc_tc (12(ix) characters): the six
; Z-characters at 16(ix), the key (4 bytes, big-endian) at 26(ix).
zk_encode:
	ld	b,#6
	push	ix
	pop	hl
	ld	de,#16
	add	hl,de
1$:	ld	(hl),#5
	inc	hl
	djnz	1$
	ld	c,#0			; Z-characters so far
	ld	b,#0			; characters read
2$:	ld	a,b
	cp	12(ix)
	jp	nc,9$
	ld	a,c
	cp	#6
	jp	nc,9$
	ld	e,b
	ld	d,#0
	ld	hl,#zc_tc
	add	hl,de
	ld	a,(hl)
	; its Z-characters at 22(ix), their count in 30(ix)
	cp	#0x61
	jr	c,3$
	cp	#0x7B
	jr	nc,3$
	sub	#0x61-6
	ld	22(ix),a
	ld	a,#1
	jr	8$
3$:	cp	#0x41
	jr	c,4$
	cp	#0x5B
	jr	nc,4$
	sub	#0x41-6
	ld	23(ix),a
	ld	22(ix),#4
	ld	a,#2
	jr	8$
4$:	cp	#0x20
	jr	nz,5$
	ld	22(ix),#0
	ld	a,#1
	jr	8$
5$:	; the A2 row: code j + 7 for its j-th character
	push	bc
	ld	hl,#zk_a2
	ld	bc,#25
	cpir
	pop	bc
	jr	nz,6$
	ld	de,#zk_a2+1
	or	a
	sbc	hl,de			; j - 1 ... HL = (match + 1) - (zk_a2 + 1) = j
	ld	a,l
	add	a,#7
	ld	23(ix),a
	ld	22(ix),#5
	ld	a,#2
	jr	8$
6$:	ld	e,a
	ld	22(ix),#5
	ld	23(ix),#6
	rlca
	rlca
	rlca
	and	#7
	ld	24(ix),a
	ld	a,e
	and	#0x1F
	ld	25(ix),a
	ld	a,#4
8$:	ld	30(ix),a
	; a character that does not fit stops the key
	add	a,c
	cp	#7
	jr	nc,9$
	push	bc
	push	ix
	pop	hl
	ld	de,#16
	add	hl,de
	ld	e,c
	add	hl,de			; destination
	push	ix
	pop	de
	ld	a,e
	add	a,#22
	ld	e,a
	jr	nc,10$
	inc	d
10$:	ex	de,hl			; HL = source, DE = destination
	ld	c,30(ix)
	ld	b,#0
	ldir
	pop	bc
	ld	a,c
	add	a,30(ix)
	ld	c,a
	inc	b
	jp	2$
9$:	; two words of three, the second with bit 15
	push	ix
	pop	hl
	ld	de,#16
	add	hl,de
	call	zk_pack3
	ld	26(ix),e
	ld	27(ix),d
	call	zk_pack3
	set	7,e
	ld	28(ix),e
	ld	29(ix),d
	ret

; E = high, D = low byte of the word of the three Z-characters at HL;
; HL advances.
zk_pack3:
	ld	a,(hl)
	inc	hl
	add	a,a
	add	a,a
	ld	e,a
	ld	a,(hl)
	rrca
	rrca
	rrca
	ld	c,a
	and	#3
	or	e
	ld	e,a
	ld	a,c
	and	#0xE0
	inc	hl
	or	(hl)
	inc	hl
	ld	d,a
	ret

; The A2 row from code 7 on: index 0 (newline) never matches, the j-th
; character's code is j + 7.
zk_a2:	.db	0x00,0x30,0x31,0x32,0x33,0x34,0x35,0x36,0x37,0x38,0x39
	.db	0x2E,0x2C,0x21,0x3F,0x5F,0x23,0x27,0x22,0x2F,0x5C
	.db	0x2D,0x3A,0x28,0x29

; Dictionary lookup of the word: DE = the entry address (16 bits) or 0.
; IX frame 14-15 and zc_flog/zc_tend hold scratch; C:HL math in place.
zk_lookup:
	call	zk_encode
	call	zk_iy
	ld	e,ZV_DICT(iy)
	ld	d,ZV_DICT+1(iy)
	ld	a,d
	or	e
	ret	z			; DE = 0, NC
	push	de
	call	zc_rdb			; separator count
	pop	hl
	ret	c
	; dict + 1 + sep + 3 > size: EHEADER
	ld	e,a
	ld	d,#0
	add	hl,de			; dict + sep
	ld	(zc_a0),hl
	ld	a,#0
	adc	a,#0
	ld	(zc_a1),a		; bit 16 of dict + sep
	ld	de,#3
	add	hl,de
	ex	de,hl
	ld	c,a
	jr	nc,1$
	inc	c
1$:	call	zc_lt_size
	ld	a,#E_HEADER
	ccf
	ret	c
	; entry length at dict + sep + 1
	ld	a,#1
	call	zk_dsep
	call	zc_rdb3
	ret	c
	cp	#4
	ld	b,a
	ld	a,#E_HEADER
	ret	c
	ld	a,b
	ld	(zc_a2),a		; entry length
	; count at dict + sep + 2
	ld	a,#2
	call	zk_dsep
	call	zc_rdw3
	ret	c
	ld	(zc_a3),de		; raw count
	bit	7,d
	jr	z,2$
	sub	a
	sub	e
	ld	e,a
	ld	a,#0
	sbc	a,d
	ld	d,a
2$:	ld	14(ix),e		; count
	ld	15(ix),d
	; base = dict + sep + 4; base + count x length > size: EHEADER
	ld	a,(zc_a2)
	call	zk_mul8			; C:HL = DE x A
	ld	a,#4
	push	bc
	push	hl
	call	zk_dsep			; C:DE = base
	pop	hl
	add	hl,de
	ex	de,hl
	pop	hl			; L = span bits 16+
	ld	a,c
	adc	a,l
	ld	c,a
	; base + span <= size  <=>  base + span - 1 < size
	ld	a,d
	or	e
	jr	nz,3$
	dec	c
3$:	dec	de
	ld	a,(zc_a3+1)		; (count 0: span 0, base <= size)
	call	zc_lt_size
	ld	a,#E_HEADER
	ccf
	ret	c
	; the raw count again (libzvm reads it twice)
	ld	a,#2
	call	zk_dsep
	call	zc_rdw3
	ret	c
	bit	7,d
	jp	nz,zk_lk_linear
	; binary search: lo (zc_tend), hi (zc_flog)
	ld	hl,#0
	ld	(zc_tend),hl
	ld	l,14(ix)
	ld	h,15(ix)
	ld	(zc_flog),hl
zk_lk_bin:
	ld	de,(zc_tend)
	ld	hl,(zc_flog)
	or	a
	sbc	hl,de
	jr	z,zk_lk_none
	jr	c,zk_lk_none
	srl	h
	rr	l
	add	hl,de			; mid
	push	hl
	ex	de,hl
	call	zk_lk_cmp		; CF: error; A = 0 equal, 1 key below, 2 above
	pop	hl
	ret	c
	or	a
	jr	z,zk_lk_found
	dec	a
	jr	nz,1$
	ld	(zc_flog),hl		; key[b] < x: hi = mid
	jr	zk_lk_bin
1$:	inc	hl
	ld	(zc_tend),hl
	jr	zk_lk_bin
zk_lk_none:
	ld	de,#0
	or	a
	ret
zk_lk_found:
	ld	e,30(ix)
	ld	d,31(ix)
	or	a
	ret
zk_lk_linear:
	ld	de,#0
1$:	ld	l,14(ix)
	ld	h,15(ix)
	or	a
	sbc	hl,de
	jr	z,zk_lk_none
	push	de
	call	zk_lk_cmp
	pop	de
	ret	c
	or	a
	jr	z,zk_lk_found
	inc	de
	jr	1$

; Compare the key with entry DE (base + DE x length; its address to
; 30(ix)).  CF: error A; else A = 0 equal, 1 key below, 2 key above.
zk_lk_cmp:
	ld	a,(zc_a2)
	call	zk_mul8			; C:HL = DE x length
	push	bc
	push	hl
	ld	a,#4
	call	zk_dsep			; C:DE = base
	pop	hl
	add	hl,de
	ex	de,hl
	pop	hl
	ld	a,c
	adc	a,l
	ld	c,a			; C:DE = entry
	ld	30(ix),e
	ld	31(ix),d
	ld	b,#0
1$:	push	bc
	call	zc_rdb3
	pop	bc
	ret	c
	push	de
	ld	e,a			; x
	push	ix
	pop	hl
	ld	a,b
	add	a,#26
	add	a,l
	ld	l,a
	jr	nc,2$
	inc	h
2$:	ld	a,(hl)			; key[b]
	cp	e
	pop	de
	jr	nz,5$
	inc	b
	ld	a,b
	cp	#4
	jr	z,6$
	inc	e
	jr	nz,1$
	inc	d
	jr	nz,1$
	inc	c
	jr	1$
6$:	sub	a
	ret
5$:	ld	a,#2
	jr	nc,7$
	dec	a			; key[b] < x
7$:	or	a
	ret

; C:DE = dict + sep + A (the saved dict + sep in zc_a0, bit 16 in zc_a1).
zk_dsep:
	ld	hl,(zc_a0)
	ld	e,a
	ld	d,#0
	add	hl,de
	ex	de,hl
	ld	a,(zc_a1)
	adc	a,#0
	ld	c,a
	ret

; C:HL = DE x A (24-bit).  Keeps DE.
zk_mul8:
	ld	hl,#0
	ld	c,#0
	ld	b,#8
1$:	add	hl,hl
	rl	c
	rla
	jr	nc,2$
	add	hl,de
	jr	nc,2$
	inc	c
2$:	djnz	1$
	ret

; ---------------------------------------------------------------------------
; The rare opcodes (zh_cold in zcore.asm): their handlers in full.  Entry:
; operands in zc_a0..zc_a3, the PC after them in zc_pc.  Return: carry
; with A = the error (after the operands), or A = 0 continue, 1 store DE,
; 2 branch on D, 3 leave with status E.
; ---------------------------------------------------------------------------
_zv_op::
	ld	a,(zc_cidx)
	add	a,a
	ld	e,a
	ld	d,#0
	ld	hl,#zv_optab
	add	hl,de
	ld	a,(hl)
	inc	hl
	ld	h,(hl)
	ld	l,a
	jp	(hl)

zv_optab:
	; 2OP 0-31
	.dw	0, 0, 0, 0, 0, 0, 0, zo_test
	.dw	zo_or, 0, 0, 0, 0, 0, zo_insert, 0
	.dw	0, 0, 0, 0, 0, 0, 0, zo_div
	.dw	zo_mod, 0, 0, 0, 0, 0, 0, 0
	; 1OP 128-143
	.dw	0, 0, 0, 0, 0, 0, 0, 0
	.dw	0, zo_remove, 0, 0, 0, 0, zo_load, zo_not
	; 0OP 176-191
	.dw	0, 0, 0, 0, 0, zo_save, zo_save, zo_restart
	.dw	0, zo_pop, zo_quit, 0, zo_show_status, zo_verify, 0, 0
	; VAR 224-233
	.dw	0, 0, 0, zo_put_prop, 0, zo_print_char, zo_print_num, zo_random
	.dw	zo_push, zo_pull

; Store DE (after its store byte), or the error: for the handlers whose
; work touches no story data (the others fetch the store byte first, while
; the window shows the PC's region).
zo_stored:
	ret	c
	push	de
	call	zc_cgetstore
	pop	de
	jp	zo_store

zo_test:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	ld	a,h
	and	b
	ld	h,a
	ld	a,l
	and	c
	ld	l,a
	or	a
	sbc	hl,bc
	ld	a,#0
	jp	nz,zo_branch
	inc	a
	jp	zo_branch
zo_or:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	ld	a,h
	or	b
	ld	d,a
	ld	a,l
	or	c
	ld	e,a
	or	a
	jr	zo_stored
zo_not:
	ld	hl,(zc_a0)
	ld	a,h
	cpl
	ld	d,a
	ld	a,l
	cpl
	ld	e,a
	or	a
	jr	zo_stored
zo_insert:
	call	zv_insert_obj
	ret	c
	jp	zo_next
zo_remove:
	call	zv_remove_obj
	ret	c
	jp	zo_next
zo_div:
	call	zv_div
	jp	zo_stored
zo_mod:
	call	zv_mod
	jp	zo_stored
zo_load:
	ld	a,(zc_a0)
	call	zc_rdvi
	jp	zo_stored
zo_save:
	sub	a
	jp	zo_branch
zo_restart:
	ld	a,#E_UNSUP
	scf
	ret
zo_pop:
	sub	a
	call	zc_rdv
	ret	c
	jp	zo_next
zo_quit:
	ld	e,#S_FINISHED
	ld	a,#3
	or	a
	ret
zo_show_status:
	call	zv_status_update
	ret	c
	jp	zo_next
zo_verify:
	call	zv_verify
	jp	zo_branch
zo_put_prop:
	ld	a,#3
	call	zo_argc
	call	zv_put_prop
	ret	c
	jp	zo_next
zo_print_char:
	ld	a,#1
	call	zo_argc
	ld	a,(zc_a0)
	cp	#13
	jr	nz,1$
	ld	a,#10
	jr	3$
1$:	cp	#32
	jr	c,2$
	cp	#127
	jr	c,3$
2$:	ld	a,#0x3F
3$:	ld	b,a
	sub	a
	ld	(zc_chan),a
	ld	a,b
	call	zc_outb
	ret	c
	jp	zo_next
zo_print_num:
	ld	a,#1
	call	zo_argc
	call	zv_print_num
	ret	c
	jp	zo_next
zo_random:
	ld	a,#1
	call	zo_argc
	call	zv_random
	jp	zo_stored
zo_push:
	ld	a,#1
	call	zo_argc
	ld	de,(zc_a0)
	sub	a
	call	zc_wrv
	ret	c
	jp	zo_next
zo_pull:
	ld	a,#1
	call	zo_argc
	sub	a
	call	zc_rdv
	ret	c
	ld	a,(zc_a0)
	call	zc_wrvi
	ret	c
	jp	zo_next

; ---------------------------------------------------------------------------
; Handlers of the rare opcodes.  Operands in zc_a0..zc_a3.
; ---------------------------------------------------------------------------
; div / mod: DE = result.
zv_div:
	call	zk_divmod
	ret	c
	ld	a,(zc_a0+1)
	ld	b,a
	ld	a,(zc_a1+1)
	xor	b
	jr	zk_negq
zv_mod:
	call	zk_divmod
	ret	c
	ex	de,hl			; remainder
	ld	a,(zc_a0+1)
zk_negq:
	ex	de,hl
	rla
	ret	nc
	; negate DE
	sub	a
	sub	e
	ld	e,a
	ld	a,#0
	sbc	a,d
	ld	d,a
	or	a
	ret
; HL = |a0| / |a1|, DE = |a0| % |a1|; EDIVZERO for a1 = 0.
zk_divmod:
	ld	de,(zc_a1)
	ld	a,d
	or	e
	ld	a,#E_DIVZERO
	scf
	ret	z
	call	zk_mag
	ex	de,hl			; HL = |a1|
	push	hl
	ld	de,(zc_a0)
	call	zk_mag			; DE = |a0|
	pop	bc			; BC = divisor
	; restoring division: DE / BC -> DE quotient, HL remainder
	ld	hl,#0
	ld	a,#16
1$:	sla	e
	rl	d
	adc	hl,hl
	or	a
	sbc	hl,bc
	jr	nc,2$
	add	hl,bc
	jr	3$
2$:	inc	e
3$:	dec	a
	jr	nz,1$
	ex	de,hl			; HL = quotient, DE = remainder
	or	a
	ret
; DE = |DE| (8000h stays 8000h).
zk_mag:
	bit	7,d
	ret	z
	sub	a
	sub	e
	ld	e,a
	ld	a,#0
	sbc	a,d
	ld	d,a
	ret

; random: DE = result.
zv_random:
	call	zk_iy
	ld	de,(zc_a0)
	bit	7,d
	jr	z,1$
	call	zk_mag
	ld	ZV_RAND(iy),e
	ld	ZV_RAND+1(iy),d
	ld	de,#0
	or	a
	ret
1$:	ld	a,d
	or	e
	jr	nz,2$
	call	zk_step
	; state = step x 25173 + 13849; 0 -> 1
	ld	bc,#25173
	call	zk_mul16
	ld	de,#13849
	add	hl,de
	ld	a,h
	or	l
	jr	nz,3$
	inc	l
3$:	call	zk_iy
	ld	ZV_RAND(iy),l
	ld	ZV_RAND+1(iy),h
	ld	de,#0
	or	a
	ret
2$:	call	zk_step			; HL = x
	ld	bc,(zc_a0)
	; HL mod BC, + 1
	ex	de,hl
	ld	hl,#0
	ld	a,#16
4$:	sla	e
	rl	d
	adc	hl,hl
	or	a
	sbc	hl,bc
	jr	nc,5$
	add	hl,bc
5$:	dec	a
	jr	nz,4$
	inc	hl
	ex	de,hl
	or	a
	ret
; HL = the next xorshift state.
zk_step:
	call	zk_iy
	ld	l,ZV_RAND(iy)
	ld	h,ZV_RAND+1(iy)
	ld	a,h
	or	l
	jr	nz,1$
	ld	hl,#0xACE1
1$:	; x ^= x << 7
	ld	d,h
	ld	e,l
	ld	a,e
	rra				; low bit into CF (A's value unused)
	ld	a,d
	rra
	ld	d,e			; x << 8 ...
	ld	e,#0
	rr	d
	rr	e			; ... >> 1 = x << 7 (low bit from x bit 0)
	ld	a,h
	xor	d
	ld	h,a
	ld	a,l
	xor	e
	ld	l,a
	; x ^= x >> 9
	ld	a,h
	srl	a
	xor	l
	ld	l,a
	; x ^= x << 8
	ld	a,l
	xor	h
	ld	h,a
	ld	a,h
	or	l
	jr	nz,2$
	ld	hl,#0xACE1
2$:	ld	ZV_RAND(iy),l
	ld	ZV_RAND+1(iy),h
	ret
; HL = HL x BC (low 16 bits).
zk_mul16:
	ex	de,hl
	ld	hl,#0
	ld	a,#16
1$:	add	hl,hl
	sla	e
	rl	d
	jr	nc,2$
	add	hl,bc
2$:	dec	a
	jr	nz,1$
	ret

; print_num: '-' and the magnitude's digits.
zv_print_num:
	sub	a
	ld	(zc_chan),a
	ld	de,(zc_a0)
	bit	7,d
	jr	z,1$
	ld	a,#0x2D
	call	zc_outb
	ret	c
	call	zk_mag
1$:	ld	b,#0
2$:	; DE / 10
	ld	hl,#0
	ld	a,#16
3$:	sla	e
	rl	d
	adc	hl,hl
	push	bc
	ld	bc,#10
	or	a
	sbc	hl,bc
	jr	nc,4$
	add	hl,bc
	pop	bc
	jr	5$
4$:	pop	bc
	inc	e
5$:	dec	a
	jr	nz,3$
	ld	a,l
	add	a,#0x30
	push	af
	inc	b
	ld	a,d
	or	e
	jr	nz,2$
6$:	pop	af
	call	zc_outb
	jr	c,7$
	djnz	6$
	or	a
	ret
7$:	; drop the digits not printed
	dec	b
	jr	z,8$
	pop	de
	jr	7$
8$:	scf
	ret

; verify: A = 1 when a checksum is known and matches the header's.
zv_verify:
	call	zk_iy
	ld	a,ZV_CKV(iy)
	or	a
	ret	z
	ld	a,ZV_CKSUM(iy)
	cp	ZV_HCK(iy)
	ld	a,#0
	ret	nz
	ld	a,ZV_CKSUM+1(iy)
	cp	ZV_HCK+1(iy)
	ld	a,#0
	ret	nz
	inc	a
	ret

zk_cinval:
	ld	a,#E_INVAL
	scf
	ret

; put_prop: the property's 1 or 2 bytes.
zv_put_prop:
	ld	a,(zc_a0)
	ld	b,a
	ld	a,(zc_a1)
	call	zc_prop_addr
	ret	c
	ld	b,a
	ld	a,c
	or	d
	or	e
	jp	z,zk_cinval
	ld	a,b
	dec	a
	jr	nz,1$
	ld	b,c
	ld	a,(zc_a2)
	jp	zc_wrb3
1$:	dec	a
	jp	nz,zk_cinval
	ld	bc,(zc_a2)
	jp	zc_wrw			; libzvm keeps the address's low 16 bits

; remove_obj / insert_obj.
zv_remove_obj:
	ld	a,(zc_a0)
	jp	zk_remove
zv_insert_obj:
	ld	a,(zc_a0)
	ld	b,a
	ld	a,(zc_a1)
	ld	c,a
	jp	zk_insert

; Remove object A.  IX frame: 0-2 p, 3-5 pp, 6-8 cp, 9 object,
; 10 parent, 11 sibling, 12 cur, 13 prev, 14 n.
zk_remove:
	or	a
	ret	z
	ENTERF
	ld	9(ix),a
	call	zc_entry
	jp	c,zk_leavef
	ld	0(ix),e
	ld	1(ix),d
	ld	2(ix),c
	ld	a,9(ix)
	call	zc_links
	jp	c,zk_leavef
	ld	10(ix),b
	ld	11(ix),c
	ld	a,b
	or	a
	jp	z,zk_leavef		; no parent (NC)
	call	zc_entry
	jp	c,zk_leavef
	ld	3(ix),e
	ld	4(ix),d
	ld	5(ix),c
	ld	a,#6
	call	zk_add3
	call	zc_rdb3
	jp	c,zk_leavef
	ld	12(ix),a
	ld	13(ix),#0
	ld	14(ix),#0
1$:	ld	a,12(ix)
	or	a
	jr	z,9$
	ld	a,14(ix)
	inc	a
	jr	z,9$
	ld	14(ix),a
	ld	a,12(ix)
	call	zc_entry
	jp	c,zk_leavef
	ld	6(ix),e
	ld	7(ix),d
	ld	8(ix),c
	ld	a,12(ix)
	cp	9(ix)
	jr	z,3$
	ld	13(ix),a
	ld	a,#5
	call	zk_add3
	call	zc_rdb3
	jp	c,zk_leavef
	ld	12(ix),a
	jr	1$
3$:	ld	a,13(ix)
	or	a
	jr	z,4$
	call	zc_entry
	jp	c,zk_leavef
	ld	a,#5
	jr	5$
4$:	ld	e,3(ix)
	ld	d,4(ix)
	ld	c,5(ix)
	ld	a,#6
5$:	call	zk_add3
	ld	b,c
	ld	a,11(ix)
	call	zc_wrb3
	jp	c,zk_leavef
	ld	e,0(ix)
	ld	d,1(ix)
	ld	b,2(ix)
	ld	a,#4
	call	zk_add3b
	sub	a
	call	zc_wrb3
	jp	c,zk_leavef
	call	zk_inc3b
	sub	a
	call	zc_wrb3
	jp	zk_leavef
9$:	ld	a,#E_INVAL
	scf
	jp	zk_leavef

; C:DE += A ; B:DE += A ; B:DE + 1.
zk_add3:
	add	a,e
	ld	e,a
	ret	nc
	inc	d
	ret	nz
	inc	c
	ret
zk_add3b:
	add	a,e
	ld	e,a
	ret	nc
zk_inc3b0:
	inc	d
	ret	nz
	inc	b
	ret
zk_inc3b:
	inc	e
	ret	nz
	jr	zk_inc3b0

; Insert object B into C.  IX frame: 0-2 op, 3-5 dp, 9 object, 10 dest,
; 12 walk, 14 n.
zk_insert:
	ld	a,b
	or	a
	ret	z
	ld	a,c
	or	a
	jp	z,zk_cinval
	cp	b
	jp	z,zk_cinval
	ENTERF
	ld	9(ix),b
	ld	10(ix),c
	ld	a,b
	call	zc_entry
	jp	c,zk_leavef
	ld	0(ix),e
	ld	1(ix),d
	ld	2(ix),c
	ld	a,10(ix)
	call	zc_entry
	jp	c,zk_leavef
	ld	3(ix),e
	ld	4(ix),d
	ld	5(ix),c
	ld	a,10(ix)
	ld	12(ix),a
	ld	14(ix),#0
1$:	ld	a,12(ix)
	or	a
	jr	z,3$
	ld	a,14(ix)
	inc	a
	jr	z,2$
	ld	14(ix),a
	ld	a,12(ix)
	cp	9(ix)
	jr	z,2$
	call	zc_links
	jp	c,zk_leavef
	ld	12(ix),b
	jr	1$
2$:	ld	a,#E_INVAL
	scf
	jp	zk_leavef
3$:	ld	a,9(ix)
	push	ix
	call	zk_remove
	pop	ix
	jp	c,zk_leavef
	ld	e,3(ix)
	ld	d,4(ix)
	ld	c,5(ix)
	ld	a,#6
	call	zk_add3
	call	zc_rdb3			; dest's first child
	jp	c,zk_leavef
	ld	12(ix),a
	ld	e,0(ix)
	ld	d,1(ix)
	ld	b,2(ix)
	ld	a,#4
	call	zk_add3b
	ld	a,10(ix)
	call	zc_wrb3
	jp	c,zk_leavef
	call	zk_inc3b
	ld	a,12(ix)
	call	zc_wrb3
	jp	c,zk_leavef
	ld	e,3(ix)
	ld	d,4(ix)
	ld	b,5(ix)
	ld	a,#6
	call	zk_add3b
	ld	a,9(ix)
	call	zc_wrb3
	jp	zk_leavef
