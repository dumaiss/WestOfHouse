; Z-machine V3 core, hot half: zvm_run, the instruction loop, decode,
; variables, story memory translation and window switches, branches,
; calls and returns, text decoding and output, objects, properties and
; the frequent handlers.  Permanent: it runs while the story zone shows a
; story region and is reached without a veneer.  The cold half
; (zcold.asm) holds initialization, input and the rare opcodes.
;
; Conventions.  HL is the native PC while an instruction is decoded and
; zc_pc across handler work; zc_pcpg is its story region.  The PC always
; reads the window: code in the resident area runs from the story's copy.
; A region is 8 KiB of story; the window shows one (zc_cur) at zc_winhi.
; The resident area (zvm_set_resident) holds the story's first bytes in a
; CODE view: zvm_run ENTERs it, and while zc_dynon a byte below it is at
; its native base plus the address; otherwise (outside a slice, in a cold
; call) such a byte goes through zc_dynrw.  The
; low-level routines return carry clear, or carry set with A = the
; error; the fault exits pick libzvm's PC rule.  B' holds the low byte of
; the work counter and C' is 0 when the next instruction start takes the
; slow path; host calls save BC' on the stack.  zvm_run saves IX for
; the cold half's frames.
;
; Patched code (the core is permanent RAM code): the global jumps of the
; decode read, zc_wrv and the store (zrd_gjp, zwv_gjp, zst_gjp) take
; zc_dyn1's fast targets while the resident area is shown and holds every
; global at an even address (zc_gall), and zc_dyn0's checked targets
; otherwise (outside a slice, in a cold call); the page callback and its
; user (zsh_cb, zsh_us), the output callback, its user, channel and the
; generation byte (zob_cl, zob_us, zc_chan, zob_gen) are set when bound.
	.module zcore

	.globl zc_loc, zc_nloc, zc_a0, zc_a1, zc_a2, zc_a3, zc_argc, zc_svar
	.globl zc_pc, zc_pcpg, zc_pcwin, zc_pchi, zc_cur, zc_curhi, zc_winhi
	.globl zc_work, zc_raw, zc_istart, zc_ipg, zc_iprev, zc_ppg, zc_ilog
	.globl zc_plog, zc_badpc, zc_opend, zc_flog, zc_sp, zc_sbase, zc_fc, zc_nlim, zc_gall
	.globl zc_frame, zc_stk, zc_frames, zc_glob, zc_vmax, zc_globals
	.globl zc_objects, zc_abbr, zc_static, zc_size, zc_small, zc_flat
	.globl zc_flathi, zc_vm, zc_valid
	.globl zt_adr, zt_w, zt_i, zt_md, zt_eh, zt_dep, zt_ac, zt_left, zt_np, zt_stk
	.globl zc_tkind, zc_tpend, zc_tfl, zc_tcont, zc_smode
	.globl zc_runsp, zc_tmp, zc_rdcb, zc_wrcb, zc_muser, zc_pgcb
	.globl zc_gen, zc_outcb, zc_ouser, zc_status, zc_error
	.globl zc_brs, zc_bro, zc_tc, zc_tend, zc_mode
	.globl zc_reshi, zc_resbase, zc_resview, zc_cookie, zc_dynon, zc_vmaxr
	.globl zc_ltag

	; the cold half: its entry points and segment ordinal, set at bind
	.globl zc_coldb, zc_coldtab, ___sdcc_bcall_ehl

	.globl _zvm_run
	.globl zc_rdb, zc_rdb3, zc_rdw, zc_rdw3, zc_wrb, zc_wrb3, zc_wrw
	.globl zc_lt_size, zc_setpc, zc_pclog, zc_regen, zc_show
	.globl zc_rdv, zc_wrv, zc_print, zc_outb, zc_chan, zc_prop
	.globl zc_logical, zc_calliy, zc_wrb3n, zc_cidx, zc_cgetstore
	.globl zc_cgetbranch, zc_rdvi, zc_wrvi, zc_brdo, zc_ebounds
	.globl zc_entry, zc_links, zc_attr, zc_prop_addr, zv_status_update
	.globl zo_next, zo_store, zo_branch, zo_argc
	.globl zc_lend, zob_nul, zob_cl, zob_us, zob_gen, zsh_us, zsh_cb, zc_ffb

E_INVAL		= 1
E_HEADER	= 3
E_BOUNDS	= 4
E_READONLY	= 5
E_STACK		= 6
E_STATE		= 7
E_UNSUP		= 8
E_FRAME		= 10

; The bound zvm_t (zcold.asm ZV_*): the pending input, the status callback
; and the resident line buffer.
ZV_PTEXT	= 9
ZV_PPARSE	= 11
ZV_INPEND	= 13
ZV_STCB		= 14
ZV_SUSER	= 16
ZV_LINE		= 864		; 128 bytes after the frame records

S_READY		= 0
S_INPUT		= 1
S_YIELD		= 4
S_FINISHED	= 5
S_FAULT		= 6

PG_BAD		= 0xFE		; zc_pcpg: logical PC in zc_badpc, outside the story
PG_LOG		= 0xFD		; zc_pcpg: logical PC in zc_badpc, not translated yet

	.area _DATA
zc_shreg:	.ds 1		; region being shown
zc_prop:	.ds 1		; property searched
zc_cidx:	.ds 1		; handler index of a cold opcode
zc_vdst:	.ds 2		; variable form: the next operand's slot
zc_cargs:	.ds 1		; call: argument count; return: the record's flags
zc_clocs:	.ds 1		; call: local count

	.area _CODE

; A cold-half routine, number k of its table, through the SDK's banked
; adapter (it shows the cold half's code segment for the call).  The
; table is filled when a context is bound; the placer sees no reference
; from this permanent code to the segment.  Clobbers BC, DE, HL; results
; in A, F and DE.
	.macro	COLD	k
	ld	hl,(zc_coldtab+2*k)
	ld	a,(zc_coldb)
	ld	e,a
	call	___sdcc_bcall_ehl
	.endm

; One instruction-stream byte: A = (HL++), the line routine on a wrap.
; FETCH inline on the decode path, `call zc_fb` elsewhere.
zc_fb:
	ld	a,(hl)
	inc	l
	ret	nz
	jp	zc_line
	.macro	FETCH
	ld	a,(hl)
	inc	l
	call	z,zc_line
	.endm

; ---------------------------------------------------------------------------
; zvm_status_t zvm_run(zvm_t *vm, uint16_t budget)   HL = vm, DE = budget
; ---------------------------------------------------------------------------
_zvm_run::
	ld	a,h
	or	l
	jr	z,zr_fault
	ld	bc,(zc_vm)
	or	a
	sbc	hl,bc
	jr	nz,zr_fault		; not the bound context (or none bound)
	ld	a,(zc_valid)
	or	a
	jr	z,zr_fault
	ld	a,(zc_status)
	cp	#S_YIELD
	jr	z,1$
	or	a
	ret	nz			; NEED_INPUT, FINISHED, FAULT: no progress
1$:	ld	a,(zc_flat)
	or	a
	jr	nz,2$
	ld	hl,(zc_pgcb)
	ld	a,h
	or	l
	jr	nz,2$
	; a byte-callback backend without page access does not execute
	ld	a,#E_UNSUP
	ld	(zc_error),a
	ld	a,#S_FAULT
	ld	(zc_status),a
	ret
2$:	sub	a
	ld	(zc_status),a
	inc	a
	call	zc_lend
	ld	a,d
	or	e
	jr	nz,3$
	ld	a,#S_YIELD
	ld	(zc_status),a
	ret
3$:	push	ix
	ld	(zc_runsp),sp
	push	de
	call	zc_dynenter
	pop	de
	jr	nc,5$
	ld	(zc_error),a
	ld	a,#S_FAULT
	jr	zc_exit_nopc
5$:
	; work counter: B' low byte (0 counts 256 after a borrow), zc_work high
	ld	a,e
	or	a
	jr	nz,4$
	dec	d
4$:	ld	a,d
	ld	(zc_work),a
	ld	a,e
	exx
	ld	b,a
	ld	c,#0			; C': the instruction start is checked
	exx
	call	zc_regen
	ld	a,(zc_tpend)
	or	a
	jp	nz,zt_resume		; a yielded text first
	ld	hl,(zc_pc)
	jp	zc_first
zr_fault:
	ld	a,#S_FAULT
	ret

; Leave the loop: A = status, HL = native PC.
zc_exit:
	ld	(zc_pc),hl
	push	af
	call	zc_rawfix
	pop	af
zc_exit_nopc:
	ld	(zc_status),a
	ld	sp,(zc_runsp)
	call	zc_dynleave
	ld	a,(zc_status)
	pop	ix
	ret

; ---------------------------------------------------------------------------
; The resident area.
; ---------------------------------------------------------------------------
; ENTER its view (none bound: nothing).  CF: refused, A = E_STATE.
zc_dynenter:
	ld	a,(zc_reshi)
	or	a
	ret	z
	ld	a,(zc_resview)
	ld	l,a
	ld	h,#3
	rst	0x28
	ld	a,#E_STATE
	ret	c
	ld	a,l
	ld	(zc_cookie),a
; Shown: direct access, the line stale.  Keeps BC, DE, HL.
zc_dyn1:
	ld	a,(zc_cookie)
	or	a
	ret	z
	ld	a,(zc_reshi)
	ld	(zc_dynon),a
	ld	a,(zc_vmaxr)
	ld	(zc_vmax),a
	ld	a,#0xFF
	ld	(zc_ltag),a
	ld	a,(zc_gall)
	or	a
	ret	z
	push	hl
	ld	hl,#zrd_gfast
	ld	(zrd_gjp+1),hl
	ld	hl,#zwv_gfast
	ld	(zwv_gjp+1),hl
	ld	hl,#zst_gfast
	ld	(zst_gjp+1),hl
	pop	hl
	ret
; Hidden by a cold call: resident bytes through zc_dynrw.  Keeps BC, DE, HL.
zc_dyn0:
	ld	a,(zc_cookie)
	or	a
	ret	z
	sub	a
	ld	(zc_dynon),a
	ld	(zc_vmax),a
	push	hl
	ld	hl,#zrd_gslow
	ld	(zrd_gjp+1),hl
	ld	hl,#zwv_gslow
	ld	(zwv_gjp+1),hl
	ld	hl,#zst_gslow
	ld	(zst_gjp+1),hl
	pop	hl
	ret
; LEAVE the activation, if any.
zc_dynleave:
	call	zc_dyn0
	ld	a,(zc_cookie)
	or	a
	ret	z
	ld	l,a
	sub	a
	ld	(zc_cookie),a
	ld	h,#4
	rst	0x28
	ret

; Copy BC bytes from HL to DE while the resident area is shown (ENTER,
; LDIR, LEAVE): the area's bytes to or from permanent memory outside a
; slice.  CF: the ENTER was refused, A = E_STATE.
zc_dynrw:
	push	bc
	push	de
	push	hl
	ld	a,(zc_resview)
	ld	l,a
	ld	h,#3
	rst	0x28
	ld	a,l
	pop	hl
	pop	de
	pop	bc
	jr	c,1$
	ldir
	ld	l,a
	ld	h,#4
	rst	0x28
	or	a
	ret
1$:	ld	a,#E_STATE
	ret

; A = the 128-byte line of DE (resident address).  HL = its byte in the
; context's line buffer.  Keeps BC, DE.
zc_lptr:
	push	bc
	ld	a,e
	and	#0x7F
	ld	hl,(zc_vm)
	ld	bc,#ZV_LINE
	add	hl,bc
	ld	c,a
	ld	b,#0
	add	hl,bc
	pop	bc
	ld	a,e
	rla
	ld	a,d
	rla
	ret

; A = resident byte DE outside a slice: from the line, filled first when
; it holds another.  Keeps BC, DE.
zc_dynrd:
	call	zc_lptr
	push	hl
	ld	hl,#zc_ltag
	cp	(hl)
	jr	z,1$
	push	bc
	push	de
	ld	(hl),#0xFF
	push	af
	rra
	and	#0x7F
	ld	d,a
	ld	a,(zc_resbase)
	add	a,d
	ld	h,a
	pop	af
	push	af
	rrca
	and	#0x80
	ld	l,a			; the line's native address
	ld	de,(zc_vm)
	ex	de,hl
	ld	bc,#ZV_LINE
	add	hl,bc
	ex	de,hl
	ld	bc,#128
	call	zc_dynrw
	pop	bc			; B = the line
	pop	de
	jr	c,2$
	ld	a,b
	ld	(zc_ltag),a
	pop	bc
1$:	pop	hl
	ld	a,(hl)
	or	a
	ret
2$:	pop	bc
	pop	hl
	scf
	ret

; Write C at resident DE outside a slice: through to the area, and into
; the line when it holds it.  Keeps BC, DE.
zc_dynwr:
	push	bc
	push	de
	ld	a,c
	ld	(zc_tmp),a
	ld	a,(zc_resbase)
	add	a,d
	ld	d,a
	ld	hl,#zc_tmp
	ld	bc,#1
	call	zc_dynrw
	pop	de
	pop	bc
	ret	c
	call	zc_lptr
	push	hl
	ld	hl,#zc_ltag
	cp	(hl)
	pop	hl
	jr	nz,1$
	ld	(hl),c
1$:	or	a
	ret

; ---------------------------------------------------------------------------
; The loop.  Every handler ends at zc_next with HL = PC.
; ---------------------------------------------------------------------------
_zvm_core_next::
zc_next:
	exx
	dec	b
	jr	z,zc_nlow
zc_ftest:
	inc	c			; C' = 0: the slow start
	dec	c
	exx
	jp	z,zc_slow
zc_go:
	ld	de,(zc_istart)
	ld	(zc_iprev),de
	ld	(zc_istart),hl
zc_fetchop:
	FETCH
	or	a
	jp	p,zc_long		; the long form leaves zc_raw to zc_rawfix
	ld	(zc_raw),a
	cp	#0xC0
	jp	nc,zc_varf
	jp	zc_short

zc_nlow:
	exx
zc_worklow:
	ld	a,(zc_work)
	or	a
	jr	z,1$
	dec	a
	ld	(zc_work),a
	jr	zc_first
1$:	ld	a,#S_YIELD
	jp	zc_exit
zc_first:
	exx
	jr	zc_ftest

; The slow start: PC outside the story or not translated, the window
; moved, or the region of this or the previous instruction changed.
_zvm_core_slow::
zc_slow:
	ld	a,(zc_pcpg)
	cp	#PG_LOG
	jr	nz,1$
	ld	de,(zc_badpc)
	ld	a,(zc_badpc+2)
	ld	c,a
	call	zc_setpc
	ld	a,(zc_pcpg)
1$:	cp	#PG_BAD
	jr	nc,2$			; outside the story: nothing to show
	ld	b,a
	ld	a,(zc_flat)
	or	a
	jr	nz,2$
	ld	a,(zc_cur)
	cp	b
	jr	z,2$
	ld	a,b
	push	hl
	call	zc_show
	pop	hl
	jr	nc,2$
	; the backend refused the PC's region
	call	zc_pclog
	call	zc_markbad
2$:	ld	a,(zc_ipg)
	ld	(zc_ppg),a
	cp	#PG_BAD
	jr	nz,3$
	ld	de,(zc_ilog)
	ld	(zc_plog),de
	ld	a,(zc_ilog+2)
	ld	(zc_plog+2),a
3$:	ld	a,(zc_pcpg)
	ld	(zc_ipg),a
	cp	#PG_BAD
	jr	z,zc_badstart
	ld	b,a
	ld	a,(zc_ppg)
	cp	b
	ld	a,#0
	jr	nz,4$
	inc	a
4$:	exx
	ld	c,a
	exx
	jp	zc_go

; An instruction starts outside the story: the fetch faults there (the
; regions rotated, zc_ipg = PG_BAD).
zc_badstart:
	ld	de,(zc_istart)
	ld	(zc_iprev),de
	ld	de,(zc_badpc)
	ld	(zc_ilog),de
	ld	a,(zc_badpc+2)
	ld	(zc_ilog+2),a
	ld	c,a
	ld	a,#E_BOUNDS
	jp	zc_fault_log

; zc_pcpg := PG_BAD at logical C:DE (HL kept as a harmless pointer).
zc_markbad:
	ld	(zc_badpc),de
	ld	a,c
	ld	(zc_badpc+2),a
	ld	a,#PG_BAD
	ld	(zc_pcpg),a
	sub	a
	ld	(zc_pchi),a
	exx
	ld	c,a
	exx
	ret

; ---------------------------------------------------------------------------
; Decode.  Operands go to zc_a0..zc_a3; the dispatch passes the PC in DE.
; ---------------------------------------------------------------------------
_zvm_core_long::
zc_long:
	ld	b,a			; raw opcode
	FETCH
	bit	6,b
	jr	nz,1$
	ld	(zc_a0),a
	sub	a
	ld	(zc_a0+1),a
	jr	3$
1$:	; variable: the raw number for dec_chk (4), inc_chk (5) and store (13)
	bit	2,b
	jr	z,5$
	ld	c,a
	ld	a,b
	and	#0x1F
	cp	#4
	jr	z,2$
	cp	#5
	jr	z,2$
	cp	#13
	jr	z,2$
	ld	a,c
5$:	call	zc_rdvd
	ld	(zc_a0),de
	jr	3$
2$:	ld	a,c
	ld	(zc_a0),a
	sub	a
	ld	(zc_a0+1),a
3$:	FETCH
	bit	5,b
	jr	nz,4$
	ld	(zc_a1),a
	sub	a
	ld	(zc_a1+1),a
	ld	a,b
	and	#0x1F
	jp	zc_dispatch
4$:	call	zc_rdvd
	ld	(zc_a1),de
	ld	a,b
	and	#0x1F
	jp	zc_dispatch

_zvm_core_short::
zc_short:
	ld	b,a
	and	#0x30
	cp	#0x30
	jr	z,zc_zop
	cp	#0x10
	jr	z,1$
	jr	c,2$
	; variable operand; inc, dec and load take the raw number
	FETCH
	ld	c,a
	ld	a,b
	and	#0x0F
	cp	#14
	jr	z,3$
	cp	#5
	jr	z,3$
	cp	#6
	jr	z,3$
	ld	a,c
	call	zc_rdvd
	ld	(zc_a0),de
	jr	4$
3$:	ld	a,c
	ld	(zc_a0),a
	sub	a
	ld	(zc_a0+1),a
	jr	4$
1$:	FETCH
	ld	(zc_a0),a
	sub	a
	ld	(zc_a0+1),a
	jr	4$
2$:	FETCH
	ld	(zc_a0+1),a
	FETCH
	ld	(zc_a0),a
4$:	ld	a,b
	and	#0x0F
	add	a,#32
	jp	zc_dispatch
zc_zop:
	ld	a,b
	and	#0x0F
	add	a,#48
	jp	zc_dispatch

_zvm_core_var::
zc_varf:
	ld	b,a
	FETCH
	ld	c,a			; operand types, two bits each from the top
	ld	a,b
	cp	#0xE9
	jp	z,zc_vpull
	bit	7,c
	jr	nz,zc_v0h
	bit	6,c
	jr	nz,zc_v0s
	FETCH				; large
	ld	(zc_a0+1),a
	FETCH
	ld	(zc_a0),a
	jr	zc_v1
zc_v0s:
	FETCH				; small
	ld	(zc_a0),a
	sub	a
	ld	(zc_a0+1),a
	jr	zc_v1
zc_v0h:
	bit	6,c
	jr	nz,zc_v0o
	FETCH				; variable
	call	zc_rdvd
	ld	(zc_a0),de
	jr	zc_v1
zc_v0o:
	ld	a,c			; omitted: so is every later operand
	or	#0x00
	inc	a
	jp	nz,zc_vbad
	ld	a,#0
	jp	zc_vgo
zc_v1:
	bit	5,c
	jr	nz,zc_v1h
	bit	4,c
	jr	nz,zc_v1s
	FETCH				; large
	ld	(zc_a1+1),a
	FETCH
	ld	(zc_a1),a
	jr	zc_v2
zc_v1s:
	FETCH				; small
	ld	(zc_a1),a
	sub	a
	ld	(zc_a1+1),a
	jr	zc_v2
zc_v1h:
	bit	4,c
	jr	nz,zc_v1o
	FETCH				; variable
	call	zc_rdvd
	ld	(zc_a1),de
	jr	zc_v2
zc_v1o:
	ld	a,c			; omitted: so is every later operand
	or	#0xC0
	inc	a
	jp	nz,zc_vbad
	ld	a,#1
	jp	zc_vgo
zc_v2:
	bit	3,c
	jr	nz,zc_v2h
	bit	2,c
	jr	nz,zc_v2s
	FETCH				; large
	ld	(zc_a2+1),a
	FETCH
	ld	(zc_a2),a
	jr	zc_v3
zc_v2s:
	FETCH				; small
	ld	(zc_a2),a
	sub	a
	ld	(zc_a2+1),a
	jr	zc_v3
zc_v2h:
	bit	2,c
	jr	nz,zc_v2o
	FETCH				; variable
	call	zc_rdvd
	ld	(zc_a2),de
	jr	zc_v3
zc_v2o:
	ld	a,c			; omitted: so is every later operand
	or	#0xF0
	inc	a
	jp	nz,zc_vbad
	ld	a,#2
	jp	zc_vgo
zc_v3:
	bit	1,c
	jr	nz,zc_v3h
	bit	0,c
	jr	nz,zc_v3s
	FETCH				; large
	ld	(zc_a3+1),a
	FETCH
	ld	(zc_a3),a
	jr	zc_v4
zc_v3s:
	FETCH				; small
	ld	(zc_a3),a
	sub	a
	ld	(zc_a3+1),a
	jr	zc_v4
zc_v3h:
	bit	0,c
	jr	nz,zc_v3o
	FETCH				; variable
	call	zc_rdvd
	ld	(zc_a3),de
	jr	zc_v4
zc_v3o:
	ld	a,c			; omitted: so is every later operand
	or	#0xFC
	inc	a
	jp	nz,zc_vbad
	ld	a,#3
	jp	zc_vgo
zc_v4:
	ld	a,#4
	jp	zc_vgo

; pull: the loop; its first variable operand is the raw number.
zc_vpull:
	ld	b,#0			; operands so far
	ld	de,#zc_a0
	ld	(zc_vdst),de
zc_vop:
	ld	a,c
	and	#0xC0
	cp	#0xC0
	jr	z,zc_vend
	or	a
	jr	nz,1$
	FETCH				; large
	ld	d,a
	FETCH
	ld	e,a
	jr	3$
1$:	cp	#0x40
	jr	nz,2$
	FETCH				; small
	ld	e,a
	ld	d,#0
	jr	3$
2$:	FETCH				; variable; the first is the raw number
	ld	e,a
	ld	d,#0
	inc	b
	dec	b
	jr	z,3$
	call	zc_rdvd
3$:	push	hl
	ld	hl,(zc_vdst)
	ld	(hl),e
	inc	hl
	ld	(hl),d
	inc	hl
	ld	(zc_vdst),hl
	pop	hl
	sla	c
	sla	c
	inc	b
	ld	a,b
	cp	#4
	jr	nz,zc_vop
	jr	zc_vgo
zc_vend:
	; every pair after the first 11 must be 11
	ld	e,b
5$:	ld	a,c
	and	#0xC0
	cp	#0xC0
	jr	nz,zc_vbad
	sla	c
	sla	c
	inc	e
	ld	a,e
	cp	#4
	jr	nz,5$
	ld	a,b
; A = operand count.
zc_vgo:
	ld	(zc_argc),a
	ld	c,a
	ld	a,(zc_raw)
	bit	5,a
	jr	z,1$
	and	#0x1F
	cp	#10			; the VAR table ends at pull
	jr	nc,zc_vunsup
	add	a,#64
	jp	zc_dispatch
1$:	; 2OP in the variable form: je takes 2-4 operands, the rest 2
	and	#0x1F
	cp	#1
	jr	z,2$
	ld	b,a
	ld	a,c
	cp	#2
	ld	a,b
	jp	z,zc_dispatch
	jr	zc_vinval
2$:	ld	a,c
	cp	#2
	jr	c,zc_vinval
	ld	a,#74			; je with 2-4 operands
	jp	zc_dispatch
zc_vbad:
	ld	a,#E_INVAL
	jp	zc_fault_hl
zc_vunsup:
	ld	(zc_opend),hl
	ld	(zc_pc),hl
	ld	a,#E_UNSUP
	jp	zc_fault_op
zc_vinval:
	ld	(zc_opend),hl
	ld	(zc_pc),hl
	ld	a,#E_INVAL
	jp	zc_fault_op

; A = handler index, HL = PC after the operands.  Handlers get DE = PC,
; C = the index.
zc_dispatch:
	ld	(zc_opend),hl
	ex	de,hl
	ld	c,a			; the index, for zh_cold
	add	a,a
	add	a,#<zc_disp
	ld	l,a
	ld	a,#>zc_disp
	adc	a,#0
	ld	h,a
	ld	a,(hl)
	inc	hl
	ld	h,(hl)
	ld	l,a
	jp	(hl)

zc_disp:
	; 2OP 0-31
	.dw	zh_unsup, zh_je, zh_jl, zh_jg, zh_dec_chk, zh_inc_chk, zo_jin, zh_cold
	.dw	zh_cold, zh_and, zo_test_attr, zo_set_attr, zo_clear_attr, zh_store, zh_cold, zh_loadw
	.dw	zh_loadb, zo_get_prop, zo_prop_addr, zo_next_prop, zh_add, zh_sub, zh_mul, zh_cold
	.dw	zh_cold, zh_call2, zh_unsup, zh_unsup, zh_unsup, zh_unsup, zh_unsup, zh_unsup
	; 1OP 128-143
	.dw	zh_jz, zo_sibling, zo_child, zo_parent, zo_prop_len, zh_inc, zh_dec, zo_print_addr
	.dw	zh_call1, zh_cold, zo_print_obj, zh_ret, zh_jump, zo_print_paddr, zh_cold, zh_cold
	; 0OP 176-191
	.dw	zh_rtrue, zh_rfalse, zh_print, zh_print_ret, zh_nop, zh_cold, zh_cold, zh_cold
	.dw	zh_ret_popped, zh_cold, zh_cold, zh_new_line, zh_cold, zh_cold, zh_unsup, zh_inval
	; VAR 224-233
	.dw	zh_call, zh_storew, zh_storeb, zh_cold, zo_sread, zh_cold, zh_cold, zh_cold
	.dw	zh_cold, zh_cold
	; je with 2-4 operands
	.dw	zh_je_var

; ---------------------------------------------------------------------------
; The instruction stream crossed a 256-byte line (L wrapped to 0).
; Every register but F is kept; H moves to the next line.
; ---------------------------------------------------------------------------
_zvm_core_line::
zc_line:
	push	af
	push	bc
	push	de
	inc	h
	ld	a,(zc_pcpg)
	cp	#PG_LOG
	jr	nc,zl_special
	ld	b,a
	ld	a,(zc_pcwin)
	ld	c,a
	ld	a,h
	sub	c
	cp	#0x20
	jr	nc,zl_region
	; same region: the line must start inside the story
	ld	d,a
	ld	a,b
	rrca
	rrca
	rrca
	ld	c,a
	and	#0xE0
	or	d
	ld	d,a
	ld	a,c
	and	#1
	ld	c,a
	ld	e,#0
	push	hl
	call	zc_lt_size
	pop	hl
	call	nc,zc_markbad
zl_done:
	pop	de
	pop	bc
	pop	af
	ret
zl_region:
	ld	a,b
	inc	a
	ld	d,a
	rrca
	rrca
	rrca
	ld	c,a
	and	#0xE0
	ld	d,a
	ld	a,c
	and	#1
	ld	c,a
	ld	e,#0
	call	zc_setpc
	jr	zl_done
zl_special:
	jr	zl_done			; outside the story: harmless reads

; ---------------------------------------------------------------------------
; PC translation.
; ---------------------------------------------------------------------------
; CF = 1 iff C:DE < story size.  Clobbers A, HL.
zc_lt_size:
	ld	hl,#zc_size
	ld	a,e
	sub	(hl)
	inc	hl
	ld	a,d
	sbc	a,(hl)
	inc	hl
	ld	a,c
	sbc	a,(hl)
	ret

; HL = native PC of logical C:DE; zc_pcpg, zc_pcwin set, C' = 0.
; Outside the story (or a refused region): zc_pcpg = PG_BAD.
; Keeps BC, DE.
zc_setpc:
	sub	a
	exx
	ld	c,a
	exx
	call	zc_lt_size
	jr	nc,zsp_bad
	ld	a,(zc_flat)
	or	a
	jr	nz,zsp_flat
zsp_win:
	ld	a,d
	rlca
	rlca
	rlca
	and	#7
	ld	l,a
	ld	a,c
	add	a,a
	add	a,a
	add	a,a
	or	l
	ld	(zc_pcpg),a
	call	zc_show
	jr	c,zsp_bad
	call	zc_pcspan
	ld	a,(zc_winhi)
	ld	(zc_pcwin),a
	ld	h,a
	ld	a,d
	and	#0x1F
	add	a,h
	ld	h,a
	ld	l,e
	ret
zsp_flat:
	ld	a,d
	and	#0xE0
	ld	h,a
	ld	a,(zc_flathi)
	add	a,h
	ld	(zc_pcwin),a
	ld	a,d
	rlca
	rlca
	rlca
	and	#7
	ld	(zc_pcpg),a
	call	zc_pcspan
	ld	a,(zc_flathi)
	add	a,d
	ld	h,a
	ld	l,e
	ret
; zc_pchi := the lines of region zc_pcpg inside the story: 20h, or the
; last region's whole lines.  Keeps BC, DE, HL.
zc_pcspan:
	ld	a,(zc_lastrg)
	push	hl
	ld	hl,#zc_pcpg
	cp	(hl)
	ld	a,#0x20
	jr	nz,1$
	ld	a,(hl)
	rrca
	rrca
	rrca
	and	#0xE0
	ld	l,a
	ld	a,(zc_size+1)
	sub	l
1$:	ld	(zc_pchi),a
	pop	hl
	ret
zsp_bad:
	call	zc_markbad
	ld	hl,#zc_tc		; harmless reads
	ret

; Logical C:DE of the native pointer HL, read as a PC in region zc_pcpg.
; Keeps HL, B.
zc_pclog:
	ld	a,(zc_pcpg)
; A = region (or PG_BAD, PG_LOG).
zc_logical:
	cp	#PG_LOG
	jr	c,zpl_win
	ld	de,(zc_badpc)
	ld	a,(zc_badpc+2)
	ld	c,a
	ret
zpl_win:
	ld	c,a
	ld	a,(zc_flat)
	or	a
	jr	z,1$
	ld	a,(zc_flathi)		; flat: native - buffer
	ld	d,a
	ld	a,h
	sub	d
	ld	d,a
	ld	c,#0
	ld	e,l
	ret
1$:	ld	a,(zc_pcwin)
	ld	d,a
	ld	a,h
	sub	d
	and	#0x1F
	ld	d,a
	ld	a,c
	rrca
	rrca
	rrca
	ld	c,a
	and	#0xE0
	or	d
	ld	d,a
	ld	a,c
	and	#1
	ld	c,a
	ld	e,l
	ret
; ---------------------------------------------------------------------------
; The window.
; ---------------------------------------------------------------------------
; Show region A for data or the PC.  CF = 1: refused (the backend has no
; view, or byte callbacks only).  Keeps BC, DE, HL.  A switch: the page
; callback (patched at zsh_us, zsh_cb), zc_cur and zc_curhi, C' = 0 unless
; it is the PC's region, the text decoder's direct words dropped, two work
; units.
_zvm_core_show::
zc_show:
	push	hl
	ld	hl,#zc_cur
	cp	(hl)
	jr	z,zsh_ok
	push	bc
	push	de
	ld	(zc_shreg),a
	ld	c,a
	ld	a,(zc_smode)
	or	a
	jr	nz,zsh_other
	exx
	push	bc			; B' (the work counter)
	exx
	push	af
	inc	sp			; write flag 0
	ld	a,c
	rrca
	rrca
	rrca
	ld	c,a			; bits 5-7: address bits 13-15; bit 0: 16
	and	#1
	ld	l,a
	ld	h,#0
	push	hl			; address bits 16-31
	ld	a,c
	and	#0xE0
	ld	h,a
	ld	l,#0
	push	hl			; address bits 0-15
zsh_us:
	ld	hl,#0			; patched: the user
zsh_cb:
	call	0			; patched: the page callback
	exx
	pop	bc
	exx
	ld	a,d
	or	e
	jr	z,zsh_no
	ld	a,d
	ld	(zc_winhi),a
	ld	a,(zc_shreg)
	ld	(zc_cur),a
	ld	hl,#zc_pcpg
	cp	(hl)
	jr	z,1$
	exx
	ld	c,#0
	exx
1$:	cp	#8
	jr	nc,2$
	rrca
	rrca
	rrca
	jr	3$
2$:	ld	a,#1
3$:	ld	(zc_curhi),a
	sub	a
	ld	(zt_left),a
	exx				; two work units
	ld	a,b
	cp	#3
	jr	c,4$
	dec	b
	dec	b
	exx
	jr	zsh_done
4$:	exx
	call	zc_charge
	call	zc_charge
zsh_done:
	pop	de
	pop	bc
zsh_ok:
	pop	hl
	or	a
	ret
zsh_no:
	pop	de
	pop	bc
	pop	hl
	scf
	ret
zsh_other:
	dec	a
	jr	nz,zsh_no
	ld	a,c			; flat
	ld	(zc_cur),a
	add	a,a
	add	a,a
	add	a,a
	add	a,a
	add	a,a
	ld	(zc_curhi),a
	ld	h,a
	ld	a,(zc_flathi)
	add	a,h
	ld	(zc_winhi),a
	jr	zsh_done

zc_calliy:
	jp	(iy)

; zc_smode for windowed bytes: A != 0 lends them through the page
; callback (when set), A = 0 reads them through the byte callbacks.
; Keeps BC, DE, HL.
zc_lend:
	push	hl
	ld	hl,(zc_pgcb)
	or	a
	jr	z,1$
	ld	a,h
	or	l
	ld	a,#0
	jr	nz,2$
1$:	ld	a,#2
2$:	ld	hl,#zc_flat
	bit	0,(hl)
	jr	z,3$
	ld	a,#1
3$:	ld	(zc_smode),a
	pop	hl
	ret

; zc_cur := A (a region the window shows), zc_curhi; C' = 0 unless it is
; the PC's region; the text decoder's direct words dropped.  Keeps BC, DE,
; HL.
zc_setcur:
	ld	(zc_cur),a
	push	bc
	ld	b,a
	cp	#8
	ld	a,#1
	jr	nc,1$
	ld	a,b
	add	a,a
	add	a,a
	add	a,a
	add	a,a
	add	a,a
1$:	ld	(zc_curhi),a
	sub	a
	ld	(zt_left),a
	ld	a,(zc_pcpg)
	cp	b
	jr	z,2$
	exx
	ld	c,#0
	exx
2$:	pop	bc
	ret

; After a host call: the window is the generation byte's region.
; Keeps BC, DE, HL and A.
zc_regen:
	push	af
	ld	a,(zc_flat)
	or	a
	jr	nz,1$
	push	hl
	ld	hl,(zc_gen)
	ld	a,h
	or	l
	ld	a,#0xFF
	jr	z,2$
	ld	a,(zc_winhi)
	or	a
	ld	a,#0xFF
	jr	z,2$
	ld	a,(hl)
2$:	pop	hl
	push	hl
	ld	hl,#zc_cur
	cp	(hl)
	pop	hl
	jr	z,1$
	call	zc_setcur
	exx
	ld	c,#0
	exx
1$:	pop	af
	ret

; One more work unit, at least one left.  Keeps everything but F.
zc_charge:
	exx
	dec	b
	exx
	ret	nz
	push	af
	ld	a,(zc_work)
	or	a
	jr	z,1$
	dec	a
	ld	(zc_work),a
	pop	af
	ret
1$:	exx
	inc	b
	exx
	pop	af
	ret

; ---------------------------------------------------------------------------
; Story data.  16-bit addresses in DE; C:DE for 17 bits.
; ---------------------------------------------------------------------------
; HL = native pointer of DE (16-bit, in bounds): the resident area while
; it is shown, or the window showing DE's region.  CF = 1: refused (a
; resident byte outside a slice included).  Keeps BC, DE.
zc_xl:
	ld	a,d
	ld	hl,#zc_dynon
	cp	(hl)
	jr	c,4$
	inc	hl			; zc_reshi
	cp	(hl)
	ret	c			; resident, not shown: refused
	and	#0xE0
	ld	hl,#zc_curhi
	cp	(hl)
	jr	nz,3$
2$:	ld	a,d
	and	#0x1F
	ld	hl,#zc_winhi
	add	a,(hl)
	ld	h,a
	ld	l,e
	ret
3$:	ld	a,d
	rlca
	rlca
	rlca
	and	#7
	call	zc_show
	jr	nc,2$
	ret
4$:	ld	a,(zc_resbase)
	add	a,d
	ld	h,a
	ld	l,e
	ret

; CF = 1 iff DE >= story size (stories below 10000h).  Clobbers A, HL.
zc_ge16:
	ld	a,(zc_small)
	or	a
	ret	z
	ld	hl,(zc_size)
	ld	a,e
	sub	l
	ld	a,d
	sbc	a,h
	ccf
	ret

; A = byte at DE.  Keeps BC, DE.
_zvm_core_rdb::
zc_rdb:
	call	zc_ge16
	jr	c,zc_ebounds
zc_rdb_in:
	call	zc_xl
	jr	c,1$
	ld	a,(hl)
	ret
1$:	push	bc
	ld	c,#0
	call	zc_cbread
	pop	bc
	ret
zc_ebounds:
	ld	a,#E_BOUNDS
	scf
	ret

; A = byte at C:DE.  Keeps BC, DE.
zc_rdb3:
	ld	a,c
	or	a
	jr	z,zc_rdb
	call	zc_lt_size
	jr	nc,zc_ebounds
	ld	a,d
	rlca
	rlca
	rlca
	and	#7
	or	#8
	push	af
	ld	hl,#zc_cur
	cp	(hl)
	jr	z,1$
	call	zc_show
	jr	c,2$
1$:	pop	af
	ld	a,d
	and	#0x1F
	ld	hl,#zc_winhi
	add	a,(hl)
	ld	h,a
	ld	l,e
	ld	a,(hl)
	or	a
	ld	a,(hl)
	ret
2$:	pop	af
	jp	zc_cbread

; DE = word at DE (16-bit address; the low byte may be at 10000h).
; Keeps BC.
_zvm_core_rdw::
zc_rdw:
	ld	a,(zc_small)
	or	a
	jr	z,1$
	push	de
	inc	de
	call	zc_ge16			; DE + 1 must be in the story too
	pop	de
	jr	c,zc_ebounds
	ld	a,d
	and	e
	inc	a
	jr	z,zc_ebounds		; FFFFh: the second byte is 10000h
1$:	ld	a,e
	inc	a
	jr	z,2$
	call	zc_xl
	jr	c,2$
	ld	d,(hl)
	inc	hl
	ld	e,(hl)
	ret
2$:	push	bc
	ld	c,#0
	jr	zc_rdw3_2

; DE = word at C:DE (17-bit).  Keeps BC.
zc_rdw3:
	push	bc
zc_rdw3_2:
	call	zc_rdb3
	jr	c,1$
	ld	b,a
	inc	e
	jr	nz,2$
	inc	d
	jr	nz,2$
	inc	c
2$:	push	bc
	call	zc_rdb3
	pop	bc
	jr	c,1$
	ld	e,a
	ld	d,b
	pop	bc
	ret
1$:	pop	bc
	ret

; Write C at DE (16-bit).  Keeps BC, DE.
_zvm_core_wrb::
zc_wrb:
	ld	hl,(zc_static)
	ld	a,e
	sub	l
	ld	a,d
	sbc	a,h
	jr	nc,zc_wrb_ro
	call	zc_xl
	jr	c,1$
	ld	(hl),c
	ret
1$:	push	bc
	ld	b,#0
	call	zc_cbwrite
	pop	bc
	ret
zc_wrb_ro:
	call	zc_ge16
	jp	c,zc_ebounds
zc_ero:
	ld	a,#E_READONLY
	scf
	ret

; Write A at B:DE (17-bit, B = 0 or 1).  Keeps BC, DE.
zc_wrb3:
	ld	c,a
zc_wrb3n:
	ld	a,b
	or	a
	jr	z,zc_wrb
	push	bc
	ld	c,b
	call	zc_lt_size
	pop	bc
	jp	nc,zc_ebounds
	jr	zc_ero

; Write the word BC at DE (B high).  Keeps DE.
_zvm_core_wrw::
zc_wrw:
	; libzvm's word rule: address + 1 must be below static memory
	push	de
	inc	de
	ld	hl,(zc_static)
	ld	a,d
	or	e
	jr	z,1$			; FFFFh + 1
	ld	a,e
	sub	l
	ld	a,d
	sbc	a,h
1$:	pop	de
	jr	nc,zc_ero
	ld	a,e
	inc	a
	jr	z,2$
	call	zc_xl
	jr	c,2$
	ld	(hl),b
	inc	hl
	ld	(hl),c
	ret
2$:	push	bc
	ld	c,b
	call	zc_wrb
	pop	bc
	ret	c
	inc	de
	call	zc_wrb
	dec	de
	ret

; read_byte(user, C:DE, &zc_tmp): A = the byte; a resident byte from the
; line.  Keeps BC, DE.
zc_cbread:
	ld	a,c
	or	a
	jr	nz,2$
	ld	a,d
	ld	hl,#zc_reshi
	cp	(hl)
	jp	c,zc_dynrd
2$:
	ld	hl,(zc_rdcb)
	ld	a,h
	or	l
	ld	a,#E_STATE
	scf
	ret	z
	push	bc
	push	de
	exx
	push	bc
	exx
	ld	hl,#zc_tmp
	push	hl
	ld	b,#0
	push	bc
	push	de
	ld	hl,(zc_muser)
	ld	iy,(zc_rdcb)
	call	zc_calliy
	exx
	pop	bc
	exx
	pop	de
	pop	bc
	call	zc_regen
	or	a
	jr	nz,1$
	ld	a,(zc_tmp)
	ret
1$:	scf
	ret

; write_byte(user, B:DE, C); a resident byte through zc_dynwr.  Keeps BC, DE.
zc_cbwrite:
	ld	a,b
	or	a
	jr	nz,2$
	ld	a,d
	ld	hl,#zc_reshi
	cp	(hl)
	jp	c,zc_dynwr
2$:
	ld	hl,(zc_wrcb)
	ld	a,h
	or	l
	ld	a,#E_STATE
	scf
	ret	z
	push	bc
	push	de
	exx
	push	bc
	exx
	ld	a,c
	push	af
	inc	sp
	ld	c,b
	ld	b,#0
	push	bc
	push	de
	ld	hl,(zc_muser)
	ld	iy,(zc_wrcb)
	call	zc_calliy
	exx
	pop	bc
	exx
	pop	de
	pop	bc
	call	zc_regen
	or	a
	ret	z
	scf
	ret

; ---------------------------------------------------------------------------
; Variables.  Locals: local v at zc_nlim + 2v, zc_nlim = the count + 1.
; The evaluation stack: zc_sp (native, the next free word) above zc_sbase
; (the frame's base); 128 words from zc_stk.  Globals: global v's word at
; zc_glob + 2v (high byte first); the decode read and zc_wrv take it
; there without a bound check while zc_dyn1 has patched their jumps
; (zrd_gjp, zwv_gjp), else through zc_vmax and the story.
;
; zc_rdvd, the decode read: A = variable, HL = PC after its byte; DE =
; value; keeps BC and HL; an empty stack or a local beyond the count
; faults there.
; ---------------------------------------------------------------------------
zc_rdvd:
	cp	#16
zrd_gjp:
	jp	nc,zrd_gslow		; patched: zrd_gfast
	ex	de,hl
	ld	hl,#zc_nlim
	cp	(hl)
	jr	nc,zrd_inval
	add	a,a
	jr	z,zrd_pop
	add	a,l
	ld	l,a
	jr	c,zrd_lc
zrd_lr:
	ld	a,(hl)
	inc	hl
	ld	h,(hl)
	ld	l,a
	ex	de,hl
	ret
zrd_lc:
	inc	h
	jr	zrd_lr
zrd_pop:
	ld	hl,(zc_sp)
	ld	a,(zc_sbase)
	cp	l
	jr	z,zrd_pchk
zrd_pp:
	dec	hl
	ld	a,(hl)
	dec	hl
	ld	(zc_sp),hl
	ld	l,(hl)
	ld	h,a
	ex	de,hl
	ret
zrd_pchk:
	ld	a,(zc_sbase+1)
	cp	h
	jr	nz,zrd_pp		; 128 words above the base
	ld	a,#E_STACK
	jr	zrd_fault
zrd_inval:
	ld	a,#E_INVAL
zrd_fault:
	ex	de,hl
	jp	zc_fault_hl
; The whole table at zc_glob, at an even address.
zrd_gfast:
	ex	de,hl
	ld	hl,(zc_glob)
	add	a,a
	jr	c,zrd_gh
	add	a,l
	ld	l,a
	jr	c,zrd_gc
zrd_gr:
	ld	a,(hl)
	inc	l
	ld	l,(hl)
	ld	h,a
	ex	de,hl
	ret
zrd_gh:
	inc	h
	add	a,l
	ld	l,a
	jr	nc,zrd_gr
zrd_gc:
	inc	h
	jr	zrd_gr
zrd_gslow:
	call	zc_rdv
	ret	nc
	jp	zc_fault_hl

; zc_rdv: A = variable; DE = value; keeps BC and HL; CF: A = error.  It
; shows the PC's region again if a global moved the window.
_zvm_core_rdv::
zc_rdv:
	cp	#16
	jr	nc,zrv_glob
	push	hl
	ld	hl,#zc_nlim
	cp	(hl)
	jr	nc,zrv_inval
	add	a,a
	jr	z,zrv_pop
	add	a,l
	ld	l,a
	jr	nc,1$
	inc	h
1$:	ld	e,(hl)
	inc	hl
	ld	d,(hl)
	pop	hl
	or	a
	ret
zrv_inval:
	pop	hl
	ld	a,#E_INVAL
	scf
	ret
zrv_pop:
	call	zrv_top
	jr	z,zrv_stack
	dec	hl
	ld	d,(hl)
	dec	hl
	ld	e,(hl)
	ld	(zc_sp),hl
	pop	hl
	or	a
	ret
zrv_stack:
	pop	hl
	ld	a,#E_STACK
	scf
	ret
zrv_glob:
	push	hl
	ld	hl,#zc_vmax
	cp	(hl)
	jr	nc,zrv_gslow
	ld	l,a
	ld	h,#0
	add	hl,hl
	ld	de,(zc_glob)
	add	hl,de
	ld	d,(hl)
	inc	hl
	ld	e,(hl)
	pop	hl
	or	a
	ret
zrv_gslow:
	push	bc
	call	zc_gaddr
	call	zc_rdw3
	pop	bc
	jr	zc_varfix

; HL = zc_sp; Z: the frame's stack is empty.  Keeps BC, DE.
zrv_top:
	ld	hl,(zc_sp)
	ld	a,(zc_sbase)
	cp	l
	ret	nz
	ld	a,(zc_sbase+1)
	cp	h
	ret

; C:DE = logical address of global A (A >= 16).
zc_gaddr:
	sub	#16
	ld	l,a
	ld	h,#0
	add	hl,hl
	ld	de,(zc_globals)
	add	hl,de
	ex	de,hl
	ld	c,#0
	ret	nc
	inc	c
	ret

; End of a slow global: HL (pushed) back, the PC's region shown again.
zc_varfix:
	pop	hl
	push	af
	jr	c,1$
	call	zc_pcfix
1$:	pop	af
	ret

; The window shows the PC's region again.  Keeps BC, DE, HL.
zc_pcfix:
	ld	a,(zc_flat)
	or	a
	ret	nz
	ld	a,(zc_pcpg)
	cp	#PG_LOG
	ret	nc
	push	hl
	ld	hl,#zc_cur
	cp	(hl)
	pop	hl
	ret	z
	call	zc_show
	ret	nc
	; refused: the PC leaves the story
	push	bc
	push	de
	ld	hl,(zc_pc)
	call	zc_pclog
	call	zc_markbad
	pop	de
	pop	bc
	ret

; Indirect read: variable 0 peeks.
zc_rdvi:
	or	a
	jp	nz,zc_rdv
	push	hl
	call	zrv_top
	jr	z,zrv_stack
	dec	hl
	ld	d,(hl)
	dec	hl
	ld	e,(hl)
	pop	hl
	or	a
	ret

; Write DE to variable A.  CF: A = error.  Clobbers BC, DE, HL.
_zvm_core_wrv::
zc_wrv:
	or	a
	jr	z,zwv_push
	ld	hl,#zc_nlim
	cp	(hl)
	jr	nc,zwv_hi
	add	a,a
	add	a,l
	ld	l,a
	jr	c,zwv_lc
zwv_lw:
	ld	(hl),e
	inc	hl
	ld	(hl),d
	ret
zwv_lc:
	inc	h
	or	a
	jr	zwv_lw
zwv_push:
	ld	hl,(zc_sp)
	ld	a,(zc_stk)
	cp	l
	jr	z,zwv_pchk
zwv_pw:
	ld	(hl),e
	inc	hl
	ld	(hl),d
	inc	hl
	ld	(zc_sp),hl
	or	a
	ret
zwv_pchk:
	ld	a,(zc_stk+1)
	cp	h
	jr	z,zwv_pw		; empty; else 128 words
zwv_stack:
	ld	a,#E_STACK
	scf
	ret
zwv_hi:
	cp	#16
zwv_gjp:
	jp	nc,zwv_gslow		; patched: zwv_gfast
	ld	a,#E_INVAL
	scf
	ret
; The whole table at zc_glob, at an even address.
zwv_gfast:
	ld	hl,(zc_glob)
	add	a,a
	jr	c,zwv_gh
	add	a,l
	ld	l,a
	jr	c,zwv_gc
zwv_gw:
	ld	(hl),d
	inc	l
	ld	(hl),e
	ret
zwv_gh:
	inc	h
	add	a,l
	ld	l,a
	jr	nc,zwv_gw
zwv_gc:
	inc	h
	or	a
	jr	zwv_gw
zwv_gslow:
	ld	hl,#zc_vmax
	cp	(hl)
	jr	nc,zwv_gstory
	ld	l,a
	ld	h,#0
	add	hl,hl
	ld	bc,(zc_glob)
	add	hl,bc
	ld	(hl),d
	inc	hl
	ld	(hl),e
	or	a
	ret
zwv_gstory:
	; libzvm writes the two bytes one by one, each checked
	push	hl
	push	bc
	push	de
	call	zc_gaddr		; C:DE = address
	ld	b,c
	pop	hl			; value
	push	hl
	ld	a,h
	call	zc_wrb3
	jr	c,1$
	inc	e
	jr	nz,2$
	inc	d
	jr	nz,2$
	inc	b
2$:	pop	hl
	push	hl
	ld	a,l
	call	zc_wrb3
1$:	pop	de
	pop	bc
	jp	zc_varfix

; Indirect write: variable 0 replaces the top.
zc_wrvi:
	or	a
	jp	nz,zc_wrv
	call	zrv_top
	jr	z,zwv_stack
	dec	hl
	ld	(hl),d
	dec	hl
	ld	(hl),e
	or	a
	ret

; The stack base at word offset A (a frame record's), and back.  Keep BC,
; DE, HL.
zc_setbase:
	push	hl
	push	de
	ld	l,a
	ld	h,#0
	add	hl,hl
	ld	de,(zc_stk)
	add	hl,de
	ld	(zc_sbase),hl
	pop	de
	pop	hl
	ret
zc_getbase:
	push	hl
	push	de
	ld	hl,(zc_sbase)
	ld	de,(zc_stk)
	or	a
	sbc	hl,de
	srl	h
	rr	l
	ld	a,l
	pop	de
	pop	hl
	ret

; ---------------------------------------------------------------------------
; Faults.  A = error.
; ---------------------------------------------------------------------------
; After the failing byte: HL = PC.
zc_fault_hl:
	ld	(zc_pc),hl
; At zc_pc.
zc_fault_pc:
	push	af
	ld	hl,(zc_pc)
	call	zc_pclog
	pop	af
	jr	zc_fault_log
; After the operands.
zc_fault_op:
	push	af
	call	zc_oplog
	pop	af
	jr	zc_fault_log
; After the store byte.
zc_fault_st:
	push	af
	call	zc_oplog
	inc	e
	jr	nz,1$
	inc	d
	jr	nz,1$
	inc	c
1$:	pop	af
	jr	zc_fault_log
; At zc_flog (native address, region).
zc_fault_flog:
	push	af
	ld	hl,(zc_flog)
	ld	a,(zc_flog+2)
	call	zc_logical
	pop	af
; At C:DE.
zc_fault_log:
	ld	(zc_error),a
	call	zc_markbad
	call	zc_rawfix
	ld	a,#S_FAULT
	jp	zc_exit_nopc

; zc_raw := the opcode byte of the last instruction whose opcode was
; fetched (the long form does not store it): this instruction's, or the
; previous one's when this one started outside the story.  Nothing when
; none was fetched (native 0) or the byte cannot be read.
zc_rawfix:
	ld	hl,(zc_istart)
	ld	a,(zc_ipg)
	cp	#PG_BAD
	jr	nz,1$
	ld	hl,(zc_iprev)
	ld	a,(zc_ppg)
	cp	#PG_LOG
	jr	c,1$
	ld	de,(zc_plog)
	ld	a,(zc_plog+2)
	ld	c,a
	jr	2$
1$:	ld	b,a
	ld	a,h
	or	l
	ret	z
	ld	a,b
	call	zc_logical
2$:	call	zc_rdb3
	ret	c
	ld	(zc_raw),a
	ret

; C:DE = logical address of zc_opend: zc_pc lies a few bytes after it
; (the store and branch bytes), possibly across a region edge.
zc_oplog:
	ld	hl,(zc_pc)
	call	zc_pclog		; C:DE = PC, HL kept
	push	bc
	ld	bc,(zc_opend)
	or	a
	sbc	hl,bc
	ld	a,h
	and	#0x1F
	ld	h,a			; distance
	ex	de,hl
	or	a
	sbc	hl,de
	ex	de,hl
	pop	bc
	ret	nc
	dec	c
	ret

; ---------------------------------------------------------------------------
; Stores and branches.
; ---------------------------------------------------------------------------
; Store DE in zc_svar (the store byte fetched before); continue at zc_pc.
zc_stsv:
	ld	a,(zc_svar)
	ld	hl,(zc_pc)
	jr	zc_stv
; Store DE through the next instruction byte (HL = PC); continue.
zc_store:
	FETCH
; Store DE in variable A, HL = PC after the store byte; continue there.
; A fault reports the PC after the store byte (zc_fault_st).
zc_stv:
	ld	b,h
	ld	c,l
	or	a
	jr	z,zst_push
	ld	hl,#zc_nlim
	cp	(hl)
	jr	nc,zst_hi
	add	a,a
	add	a,l
	ld	l,a
	jr	nc,1$
	inc	h
1$:	ld	(hl),e
	inc	hl
	ld	(hl),d
	ld	h,b
	ld	l,c
	jp	zc_next
zst_push:
	ld	hl,(zc_sp)
	ld	a,(zc_stk)
	cp	l
	jr	z,zst_pchk
zst_pw:
	ld	(hl),e
	inc	hl
	ld	(hl),d
	inc	hl
	ld	(zc_sp),hl
	ld	h,b
	ld	l,c
	jp	zc_next
zst_pchk:
	ld	a,(zc_stk+1)
	cp	h
	jr	z,zst_pw		; empty; else 128 words
	ld	a,#E_STACK
	jr	zst_fault
zst_hi:
	cp	#16
zst_gjp:
	jp	nc,zst_gslow		; patched: zst_gfast
	ld	a,#E_INVAL
zst_fault:
	ld	h,b
	ld	l,c
	ld	(zc_pc),hl
	jp	zc_fault_st
; The whole table at zc_glob, at an even address.
zst_gfast:
	ld	hl,(zc_glob)
	add	a,a
	jr	nc,1$
	inc	h
1$:	add	a,l
	ld	l,a
	jr	nc,2$
	inc	h
2$:	ld	(hl),d
	inc	l
	ld	(hl),e
	ld	h,b
	ld	l,c
	jp	zc_next
zst_gslow:
	ld	h,b
	ld	l,c
	ld	(zc_pc),hl
	call	zwv_gslow
	jp	c,zc_fault_st
	ld	hl,(zc_pc)
	jp	zc_next

; Fetch the store byte into zc_svar.
	.macro	GETSTORE
	call	zc_fb
	ld	(zc_svar),a
	.endm

; Condition true / false; the branch bytes follow at HL.
_zvm_core_branch::
zc_brT:
	call	zc_fb
	or	a
	jp	p,zbr_skip
	jr	zbr_take
zc_brF:
	call	zc_fb
	or	a
	jp	m,zbr_skip
zbr_take:
	bit	6,a
	jr	z,zbr_long
	and	#0x3F
	cp	#2
	jr	c,zbr_ret
	ld	e,a
	ld	d,#0
	jr	zbr_go
zbr_long:
	and	#0x3F
	ld	d,a
	call	zc_fb
	ld	e,a
	bit	5,d
	jr	z,1$
	ld	a,d
	or	#0xC0
	ld	d,a
	jr	zbr_go
1$:	ld	a,d
	or	a
	jr	nz,zbr_go
	ld	a,e
	cp	#2
	jr	c,zbr_ret
zbr_go:
	dec	de
	dec	de
; HL = PC, DE = displacement: PC + DE.  A target in the PC region's
; whole lines inside the story (zc_pcwin, zc_pchi) continues directly.
zc_relative:
	add	hl,de
	ld	bc,(zc_pcwin)
	ld	a,h
	sub	c
	cp	b
	jp	c,zc_next
	or	a
	sbc	hl,de
zrl_slow:
	ld	(zc_pc),hl
	push	de
	call	zc_pclog		; C:DE = PC
	pop	hl
	ld	b,#0
	bit	7,h
	jr	z,zrl_add
	dec	b
zrl_add:
	add	hl,de
	ex	de,hl
	ld	a,c
	adc	a,b
	ld	c,a
	bit	7,a
	jr	nz,zrl_neg
	call	zc_setpc
	jp	zc_next
zrl_neg:
	ld	a,#E_BOUNDS
	jp	zc_fault_pc
; jump by 8000h or 8001h: the displacement (offset - 2) is below -8000h.
zrl_far:
	ld	(zc_pc),hl
	push	de
	call	zc_pclog
	pop	hl
	ld	b,#0xFF
	jr	zrl_add
zbr_ret:
	ld	(zc_pc),hl
	ld	e,a
	ld	d,#0
	ld	a,#1
	ld	(zc_mode),a
	jp	zc_return
zbr_skip:
	bit	6,a
	jp	nz,zc_next
	call	zc_fb
	jp	zc_next

; Fetch the branch bytes before the handler's data work: zc_brs (bit 7
; sense, bit 6 short form) and zc_bro (offset).
zc_brget:
	call	zc_fb
	ld	(zc_brs),a
	bit	6,a
	jr	z,1$
	and	#0x3F
	ld	(zc_bro),a
	sub	a
	ld	(zc_bro+1),a
	ret
1$:	and	#0x3F
	bit	5,a
	jr	z,2$
	or	#0xC0
2$:	ld	(zc_bro+1),a
	call	zc_fb
	ld	(zc_bro),a
	ret

; Decide the fetched branch: A = condition (0/1); PC at zc_pc.
zc_brdo:
	rrca				; condition to bit 7
	ld	hl,#zc_brs
	xor	(hl)
	ld	hl,(zc_pc)
	jp	m,zc_next		; condition differs from the sense
	ld	de,(zc_bro)
	ld	a,d
	or	a
	jr	nz,1$
	ld	a,e
	cp	#2
	jr	nc,1$
	ld	(zc_pc),hl
	ld	a,#1
	ld	(zc_mode),a
	jp	zc_return
1$:	dec	de
	dec	de
	jp	zc_relative

; ---------------------------------------------------------------------------
; Calls and returns.  A frame record: return PC (3), the caller's stack
; base, the caller's local count, store variable, flags (bit 7 store,
; bits 0-1 argument count), the caller's locals (30), a pad byte.
; ---------------------------------------------------------------------------
FR_SIZE = 38

; Return DE.  zc_mode: 0 = the fault PC is after the operands, 1 = zc_pc.
zc_return:
	ld	a,(zc_fc)
	cp	#2
	jr	c,zrt_root
	push	de
	ld	hl,(zc_sbase)
	ld	(zc_sp),hl
	ld	hl,(zc_frame)
	ld	e,(hl)
	inc	hl
	ld	d,(hl)
	inc	hl
	ld	c,(hl)			; C:DE = the return PC
	inc	hl
	ld	a,(hl)			; the caller's stack base (words)
	inc	hl
	push	de
	ex	de,hl
	ld	l,a
	ld	h,#0
	add	hl,hl
	ld	a,c
	ld	bc,(zc_stk)
	add	hl,bc
	ld	(zc_sbase),hl
	ld	c,a
	ex	de,hl
	ld	b,(hl)			; the caller's local count
	inc	hl
	ld	a,(hl)
	inc	hl
	ld	(zc_svar),a
	ld	a,(hl)			; flags
	inc	hl
	ld	(zc_cargs),a
	ld	a,b
	ld	(zc_nloc),a
	inc	a
	ld	(zc_nlim),a
	ld	a,b
	add	a,a
	jr	z,1$
	ld	de,#zc_loc+2
	push	bc
	ld	c,a
	ld	b,#0
	ldir
	pop	bc
1$:	ld	hl,#zc_fc
	dec	(hl)
	ld	hl,(zc_frame)
	ld	de,#-FR_SIZE
	add	hl,de
	ld	(zc_frame),hl
	pop	de
	call	zc_setpc
	pop	de
	ld	a,(zc_cargs)
	rla
	jp	nc,zc_next
	ld	(zc_pc),hl
	ld	a,(zc_svar)
	call	zc_wrv
	jp	c,zc_fault_pc
	ld	hl,(zc_pc)
	jp	zc_next
zrt_root:
	ld	a,(zc_mode)
	or	a
	ld	a,#E_STATE
	jp	z,zc_fault_op
	jp	zc_fault_pc

; Call: zc_a0 = packed address, zc_a1.. arguments, A = argument count;
; HL = PC at the store byte.  Every error reports the PC after the store
; byte, kept native in zc_flog (address, region).
zc_call:
	ld	(zc_cargs),a
	FETCH
	ld	(zc_svar),a
	ld	(zc_pc),hl
	ld	(zc_flog),hl
	ld	a,(zc_pcpg)
	ld	(zc_flog+2),a
	ld	hl,(zc_a0)
	ld	a,h
	or	l
	jr	nz,1$
	ld	de,#0			; packed 0: store 0, no frame
	jp	zc_stsv
1$:	ld	a,(zc_fc)
	cp	#16
	ld	a,#E_FRAME
	jp	nc,zc_fault_flog
	ld	c,#0
	add	hl,hl
	rl	c
	ex	de,hl			; C:DE = routine address
	call	zc_setpc		; HL = native routine header
	ld	a,(zc_pcpg)
	cp	#PG_BAD
	ld	a,#E_BOUNDS
	jp	z,zc_fault_flog
	FETCH				; local count
	cp	#16
	jr	c,2$
	ld	a,#E_INVAL
	jp	zc_fault_flog
2$:	ld	(zc_clocs),a
	push	hl
	; the first instruction (address + 1 + 2 x locals) must not pass the end
	ld	l,a
	ld	h,#0
	add	hl,hl
	add	hl,de
	ex	de,hl
	jr	nc,3$
	inc	c
3$:	call	zc_lt_size
	ld	a,#E_BOUNDS
	jp	nc,zc_fault_flogp
	; the record: frames + 38 x (frame count - 1), written in order
	ld	hl,(zc_flog)
	ld	a,(zc_flog+2)
	call	zc_logical		; C:DE = the return PC
	ld	a,(zc_fc)
	dec	a
	ld	hl,(zc_frames)
	jr	z,4$
	ld	hl,(zc_frame)
	ld	a,#FR_SIZE
	add	a,l
	ld	l,a
	jr	nc,4$
	inc	h
4$:	ld	(zc_frame),hl
	ld	(hl),e
	inc	hl
	ld	(hl),d
	inc	hl
	ld	(hl),c
	inc	hl
	ex	de,hl
	ld	hl,(zc_sbase)		; the stack base in words
	ld	bc,(zc_stk)
	or	a
	sbc	hl,bc
	srl	h
	rr	l
	ex	de,hl
	ld	(hl),e
	inc	hl
	ld	a,(zc_nloc)
	ld	(hl),a
	inc	hl
	ld	a,(zc_svar)
	ld	(hl),a
	inc	hl
	ld	a,(zc_cargs)
	or	#0x80
	ld	(hl),a
	inc	hl
	ld	a,(zc_nloc)		; the caller's locals
	add	a,a
	jr	z,5$
	ex	de,hl
	ld	c,a
	ld	b,#0
	ld	hl,#zc_loc+2
	ldir
5$:	ld	hl,#zc_fc
	inc	(hl)
	ld	hl,(zc_sp)
	ld	(zc_sbase),hl
	ld	a,(zc_clocs)
	ld	(zc_nloc),a
	ld	b,a
	inc	a
	ld	(zc_nlim),a
	pop	hl			; native PC at the first default
	dec	a
	jp	z,zc_next
	; the header's defaults straight into the locals: directly when they
	; end inside the PC's line
	ld	de,#zc_loc+2
	add	a,a
	add	a,l
	jr	c,6$
	ld	c,b
	ld	b,#0
8$:	ld	a,(hl)
	inc	hl
	ldi
	ld	(de),a
	inc	de
	jp	pe,8$
	jr	9$
6$:	FETCH
	inc	de
	ld	(de),a
	dec	de
	FETCH
	ld	(de),a
	inc	de
	inc	de
	djnz	6$
9$:
	; then the arguments over the first of them
	ld	a,(zc_cargs)
	or	a
	jp	z,zc_next
	ld	c,a
	ld	a,(zc_clocs)
	cp	c
	jr	nc,7$
	ld	c,a
7$:	ld	a,c
	add	a,a
	ld	c,a
	ld	b,#0
	push	hl
	ld	hl,#zc_a1
	ld	de,#zc_loc+2
	ldir
	pop	hl
	jp	zc_next
zc_fault_flogp:
	pop	hl
	jp	zc_fault_flog

; ---------------------------------------------------------------------------
; Text.  The decoder's state is at fixed addresses (zt_*, zc_tc): no
; frame, no recursion; an abbreviation pushes the outer string on zt_stk.
; Words are read directly at zt_np while zt_left counts them (a line of
; the shown region, the resident area or the flat buffer; dropped when
; the window switches), else through zc_rdw3.  A text instruction (zc_tkind
; 1-3) yields when an output byte exhausts the work counter: the PC reads
; as the instruction's start, zc_tpend makes the next zvm_run resume the
; decoder, and a fault there reports zc_tfl.  zc_tend = the address after
; the final word, set when the outermost string ends.
; ---------------------------------------------------------------------------
; Print the string at C:DE on channel zc_chan (the status line: no yield).
; CF: A = error.
_zvm_core_print::
zc_print:
	sub	a
	ld	(zc_tkind),a
; Start the string at C:DE.
zt_start:
	ld	(zt_adr),de
	ld	a,c
	ld	(zt_adr+2),a
	sub	a
	ld	(zt_md),a
	ld	(zt_dep),a
	ld	(zt_left),a
	ld	h,a
	ld	l,a
	ld	(zt_w),hl
; The next word: directly while zt_left counts, else through the window.
zt_word:
	ld	hl,#zt_left
	dec	(hl)
	jp	m,zt_wslow
	ld	hl,(zt_np)
	ld	d,(hl)
	inc	hl
	ld	e,(hl)
	inc	hl
	ld	(zt_np),hl
	ld	(zt_w),de
	ld	a,(zt_adr)
	add	a,#2
	ld	(zt_adr),a
	call	c,zt_adrc
; Three characters a word; a plain lower-case letter goes straight out.
zt_c0:
	ld	a,(zt_md)
	or	a
	jr	nz,zt_s0
	ld	a,(zt_w+1)
	rrca
	rrca
	and	#0x1F
	cp	#6
	jr	c,zt_s0
	add	a,#0x61-6
	call	zob
	jr	c,zt_err
	jr	z,zt_y1
zt_c1:
	ld	a,(zt_md)
	or	a
	jr	nz,zt_s1
	ld	hl,(zt_w)
	add	hl,hl
	add	hl,hl
	add	hl,hl
	ld	a,h
	and	#0x1F
	cp	#6
	jr	c,zt_s1
	add	a,#0x61-6
	call	zob
	jr	c,zt_err
	jr	z,zt_y2
zt_c2:
	ld	a,(zt_md)
	or	a
	jr	nz,zt_s2
	ld	a,(zt_w)
	and	#0x1F
	cp	#6
	jr	c,zt_s2
	add	a,#0x61-6
	call	zob
	jr	c,zt_err
	jr	z,zt_y3
zt_wend:
	ld	a,(zt_w+1)
	rla
	jr	nc,zt_word
	jp	zt_send
zt_s0:
	ld	a,(zt_w+1)
	rrca
	rrca
	and	#0x1F
	call	zt_spec
	jr	nc,zt_c1
	ld	b,#1
	jr	zt_x
zt_s1:
	ld	hl,(zt_w)
	add	hl,hl
	add	hl,hl
	add	hl,hl
	ld	a,h
	and	#0x1F
	call	zt_spec
	jr	nc,zt_c2
	ld	b,#2
	jr	zt_x
zt_s2:
	ld	a,(zt_w)
	and	#0x1F
	call	zt_spec
	jr	nc,zt_wend
	ld	b,#3
	jr	zt_x
zt_y1:
	ld	b,#1
	jr	zt_exh
zt_y2:
	ld	b,#2
	jr	zt_exh
zt_y3:
	ld	b,#3
	jr	zt_exh
zt_err:
	scf
	ret
; zt_spec's CF: A = 0 exhausted, FFh an abbreviation, else an error.
zt_x:
	or	a
	jr	z,zt_exh
	inc	a
	jp	z,zt_abbr
	dec	a
	scf
	ret
; The counter is exhausted before character B: a text instruction yields.
zt_exh:
	ld	a,b
	ld	(zt_i),a
	ld	a,(zc_tkind)
	or	a
	jp	nz,zt_yield
; Continue at character zt_i.
zt_cont:
	ld	a,(zt_i)
	or	a
	jp	z,zt_c0
	dec	a
	jp	z,zt_c1
	dec	a
	jp	z,zt_c2
	jp	zt_wend
; The address's bytes 1-2 after a carry.
zt_adrc:
	ld	hl,#zt_adr+1
	inc	(hl)
	ret	nz
	inc	hl
	inc	(hl)
	ret

; A word through zc_rdw3, then the direct words of its line.
zt_wslow:
	ld	de,(zt_adr)
	ld	a,(zt_adr+2)
	ld	c,a
	call	zc_rdw3
	jr	c,zt_err
	ld	(zt_w),de
	ld	hl,(zt_adr)
	ld	a,(zt_adr+2)
	ld	bc,#2
	add	hl,bc
	adc	a,#0
	ld	(zt_adr),hl
	ld	(zt_adr+2),a
	ex	de,hl
	ld	c,a			; C:DE = the next word
	ld	b,#0			; words left
	or	a
	jr	nz,2$
	ld	hl,#zc_dynon
	ld	a,d
	cp	(hl)
	jr	nc,2$
	ld	a,(zc_resbase)		; the resident area
	add	a,d
	jr	4$
2$:	ld	a,(zc_flat)
	or	a
	jr	z,3$
	ld	a,(zc_flathi)		; the flat buffer
	add	a,d
	jr	4$
3$:	ld	a,d			; the window, when it shows the region
	rlca
	rlca
	rlca
	and	#7
	ld	l,a
	ld	a,c
	add	a,a
	add	a,a
	add	a,a
	or	l
	ld	hl,#zc_cur
	cp	(hl)
	jr	nz,7$
	ld	a,d
	and	#0x1F
	ld	hl,#zc_winhi
	add	a,(hl)
4$:	ld	h,a
	ld	l,e
	ld	(zt_np),hl
	; the line's words, or those before the story's end in its last line
	ld	a,e
	cpl
	srl	a
	ld	b,a
	ld	hl,(zc_size+1)
	ld	a,d
	cp	l
	ld	a,c
	sbc	a,h
	jr	c,7$			; below the last line
	ld	b,#0
	jr	nz,7$			; past it
	ld	a,d
	cp	l
	jr	nz,7$
	ld	a,(zc_size)
	sub	e
	jr	c,7$
	srl	a
	ld	b,a
7$:	ld	a,b
	ld	(zt_left),a
	jp	zt_c0

; Z-character A outside the plain lower-case path.  NC: go on; CF: A = 0
; exhausted, FFh an abbreviation (zt_eh, zt_ac), else an error.
zt_spec:
	ld	c,a
	ld	a,(zt_md)
	cp	#3
	jr	nc,zt_sesc
	ld	b,a			; alphabet
	ld	a,c
	or	a
	jr	z,zt_sspc
	cp	#4
	jr	c,zt_sab
	cp	#6
	jr	nc,zt_sch
	sub	#3			; 4, 5: shift
	ld	(zt_md),a
	or	a
	ret
zt_sab:
	ld	(zt_eh),a		; 1-3: an abbreviation
	ld	a,#5
	ld	(zt_md),a
	or	a
	ret
zt_sspc:
	ld	a,#0x20
	jr	zt_semit
zt_sch:
	djnz	1$
	add	a,#0x41-6
	jr	zt_semit
1$:	cp	#7
	jr	nz,2$
	ld	a,#10
	jr	zt_semit
2$:	cp	#6
	jr	nz,3$
	ld	a,#3			; an escape
	ld	(zt_md),a
	or	a
	ret
3$:	ld	hl,#zc_a2tab-8
	add	a,l
	ld	l,a
	jr	nc,4$
	inc	h
4$:	ld	a,(hl)
zt_semit:
	ld	c,a
	sub	a
	ld	(zt_md),a
	ld	a,c
zt_sout:
	call	zob
	ret	c
	ret	nz
	sub	a
	scf
	ret
zt_sesc:
	jr	nz,1$
	ld	a,c			; escape: the high bits
	rrca
	rrca
	rrca
	and	#0xE0
	ld	(zt_eh),a
	ld	a,#4
	ld	(zt_md),a
	or	a
	ret
1$:	cp	#5
	jr	z,2$
	ld	a,(zt_eh)		; escape: the byte, mapped
	or	c
	ld	c,a
	sub	a
	ld	(zt_md),a
	ld	a,c
	or	a
	ret	z			; 0: dropped
	cp	#13
	jr	nz,3$
	ld	a,#10
3$:	cp	#127
	jr	c,zt_sout
	ld	a,#0x3F
	jr	zt_sout
2$:	ld	a,c
	ld	(zt_ac),a
	ld	a,#0xFF
	scf
	ret

; Abbreviation zt_eh/zt_ac before character B: push the string, start it.
zt_abbr:
	ld	a,(zt_dep)
	cp	#4
	jr	nc,zt_inval
	ld	a,b
	ld	(zt_i),a
	call	zt_slot
	ex	de,hl
	ld	hl,#zt_adr
	ld	bc,#6
	ldir
	ld	a,(zt_eh)
	dec	a
	rrca
	rrca
	ld	l,a
	ld	h,#0
	ld	a,(zt_ac)
	add	a,a
	ld	e,a
	ld	d,h
	add	hl,de
	ld	de,(zc_abbr)
	add	hl,de
	ex	de,hl
	ld	c,#0
	jr	nc,1$
	inc	c
1$:	call	zc_rdw3
	jp	c,zt_err
	ex	de,hl
	sub	a
	add	hl,hl
	rla
	ld	(zt_adr),hl
	ld	(zt_adr+2),a
	ld	hl,#zt_dep
	inc	(hl)
	sub	a
	ld	(zt_md),a
	ld	(zt_left),a
	jp	zt_word
zt_inval:
	ld	a,#E_INVAL
	scf
	ret
; HL = zt_stk slot zt_dep.
zt_slot:
	ld	a,(zt_dep)
	ld	l,a
	add	a,a
	add	a,l
	add	a,a
	ld	l,a
	ld	h,#0
	ld	de,#zt_stk
	add	hl,de
	ret

; The string ended: an abbreviation still wanting its character is out of
; bounds; an inner string returns to the outer one.
zt_send:
	ld	a,(zt_md)
	cp	#5
	jr	z,zt_ebounds
	ld	a,(zt_dep)
	or	a
	jr	z,1$
	dec	a
	ld	(zt_dep),a
	call	zt_slot
	ld	de,#zt_adr
	ld	bc,#6
	ldir
	sub	a
	ld	(zt_md),a
	ld	(zt_left),a
	jp	zt_cont
1$:	ld	hl,(zt_adr)
	ld	(zc_tend),hl
	ld	a,(zt_adr+2)
	ld	(zc_tend+2),a
	or	a
	ret
zt_ebounds:
	ld	a,#E_BOUNDS
	scf
	ret

; Yield inside a text instruction.  The first time: its fault PC and (kind
; 3) the PC after it made logical; the PC reads as the instruction's start.
zt_yield:
	ld	hl,#zc_tkind
	bit	7,(hl)
	jr	nz,1$
	set	7,(hl)
	call	zc_oplog
	ld	(zc_tfl),de
	ld	a,c
	ld	(zc_tfl+2),a
	ld	a,(zc_tkind)
	cp	#0x83
	jr	nz,1$
	ld	hl,(zc_pc)
	call	zc_pclog
	ld	(zc_tcont),de
	ld	a,c
	ld	(zc_tcont+2),a
1$:	ld	a,#1
	ld	(zc_tpend),a
	ld	a,(zc_ipg)
	ld	(zc_pcpg),a
	sub	a
	ld	(zc_pchi),a
	ld	hl,(zc_istart)
	ld	a,#S_YIELD
	jp	zc_exit
; zvm_run: the yielded text goes on.
zt_resume:
	sub	a
	ld	(zc_tpend),a
	ld	(zt_left),a
	call	zt_cont
	jr	nc,zt_after
	push	af
	ld	de,(zc_tfl)
	ld	a,(zc_tfl+2)
	ld	c,a
	pop	af
	jp	zc_fault_log
; After the text: print, print_ret at zc_tend; kind 3 at zc_pc, or at
; zc_tcont after a yield.
zt_after:
	ld	a,(zc_tkind)
	cp	#3
	jr	z,2$
	cp	#0x83
	jr	z,3$
	ld	de,(zc_tend)
	ld	a,(zc_tend+2)
	ld	c,a
	call	zc_setpc
	ld	a,(zc_tkind)
	and	#0x7F
	cp	#2
	jp	nz,zc_next
	ld	(zc_pc),hl		; print_ret: a new line, return true
	ld	a,#10
	call	zc_outb
	jp	c,zc_fault_pc
	ld	a,#1
	ld	(zc_mode),a
	ld	de,#1
	jp	zc_return
2$:	ld	hl,(zc_pc)
	jp	zc_next
3$:	ld	de,(zc_tcont)
	ld	a,(zc_tcont+2)
	ld	c,a
	call	zc_setpc
	jp	zc_next

zc_a2tab:	.db	0x30,0x31,0x32,0x33,0x34,0x35,0x36,0x37,0x38,0x39
	.db	0x2E,0x2C,0x21,0x3F,0x5F,0x23,0x27,0x22,0x2F,0x5C
	.db	0x2D,0x3A,0x28,0x29
zc_ffb:		.db	0xFF		; the generation byte without one

; Output A on channel zc_chan: 0 dropped, CR as LF, past 126 as '?'.
; CF = 1: the callback's error.  Keeps BC, DE, HL, IX.
_zvm_core_outb::
zc_outb:
	or	a
	ret	z
	cp	#13
	jr	nz,1$
	ld	a,#10
1$:	cp	#127
	jr	c,2$
	ld	a,#0x3F
2$:	push	hl
	push	bc
	push	de
	call	zob
	pop	de
	pop	bc
	pop	hl
	ret

; Output the mapped byte A: the callback (patched at zob_us, zob_cl; zob_nul
; without one: nothing written or charged), the window back to the
; generation byte's region (patched at zob_gen), two work units.  Clobbers
; BC, DE, HL.  NC NZ: written; NC Z: written, the counter exhausted; CF: A
; = the callback's error.
zob:
	ld	h,a
zob_ch:
	ld	l,#0			; zc_chan
	exx
	push	bc			; B' (the work counter)
	exx
	push	hl
zob_us:
	ld	hl,#0			; patched: the user
zob_cl:
	call	zob_nul			; patched: the callback
	or	a
	jr	nz,zob_err
zob_gen:
	ld	a,(zc_ffb)		; patched: the generation byte
	ld	hl,#zc_cur
	cp	(hl)
	call	nz,zc_regen
	exx
	pop	bc
	ld	a,b
	cp	#4
	jr	c,zob_low
	dec	b
	dec	b
	exx
	ret
zob_low:
	exx
	call	zc_charge
	call	zc_charge
	exx
	ld	a,b
	exx
	dec	a
	jr	z,1$
	or	a
	ret
1$:	ld	a,(zc_work)
	or	a
	ret
zob_err:
	ld	e,a
	call	zc_regen
	exx
	pop	bc
	exx
	call	zc_charge
	call	zc_charge
	ld	a,e
	scf
	ret
zob_nul:
	pop	hl
	pop	hl
	exx
	pop	bc
	exx
	or	#1
	ret
zc_chan = zob_ch + 1

; ---------------------------------------------------------------------------
; Handlers.  Entry: DE = PC after the operands (zc_opend), operands in
; zc_a0..zc_a3.
; ---------------------------------------------------------------------------
; The rare opcodes: the cold half's zv_op runs the handler of index C
; (zc_cidx), the resident area hidden.  The object, property, print and
; sread handlers (zo_*, below) return the same way.  A = 0: continue at
; zc_pc; 1: store DE; 2: branch on D (branch bytes fetched); 3: leave with
; status E; 4: store DE, then branch on DE != 0.  Carry: fault A after the
; operands.
zh_cold:
	ld	(zc_pc),de
	ld	a,c
	ld	(zc_cidx),a
	call	zc_dyn0
	COLD	0
	push	af
	call	zc_dyn1
	pop	af
zh_result:
	jp	c,zc_fault_op
	or	a
	jr	z,1$
	dec	a
	jp	z,zc_stsv
	dec	a
	jr	nz,2$
	ld	a,d
	jp	zc_brdo
1$:	ld	hl,(zc_pc)
	jp	zc_next
2$:	dec	a
	jr	nz,3$
	ld	a,e
	ld	hl,(zc_pc)
	jp	zc_exit
3$:	; store DE, then branch on DE != 0
	push	de
	ld	a,(zc_svar)
	call	zc_wrv
	jp	c,zc_fault_st
	pop	de
	ld	a,d
	or	e
	jr	z,4$
	ld	a,#1
4$:	jp	zc_brdo

; The first call of a handler of this module with the cold protocol (the
; zo_* entries in zc_disp): zc_pc = DE, its return goes to zh_result.
zh_enter:
	ld	(zc_pc),de
	pop	hl
	ld	de,#zh_result
	push	de
	jp	(hl)

; For the cold handlers: the store byte at zc_pc into zc_svar; the branch
; bytes at zc_pc (zc_brget).
zc_cgetstore:
	ld	hl,(zc_pc)
	call	zc_fb
	ld	(zc_svar),a
	ld	(zc_pc),hl
	ret
zc_cgetbranch:
	ld	hl,(zc_pc)
	call	zc_brget
	ld	(zc_pc),hl
	ret

zh_unsup:
	ld	(zc_pc),de
	ld	a,#E_UNSUP
	jp	zc_fault_op
zh_inval:
	ld	(zc_pc),de
	ld	a,#E_INVAL
	jp	zc_fault_op

zh_je:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	or	a
	sbc	hl,bc
	ex	de,hl
	jp	z,zc_brT
	jp	zc_brF

zh_je_var:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	or	a
	sbc	hl,bc
	jr	z,1$
	ld	a,(zc_argc)
	cp	#3
	jr	c,2$
	ld	hl,(zc_a0)
	ld	bc,(zc_a2)
	or	a
	sbc	hl,bc
	jr	z,1$
	ld	a,(zc_argc)
	cp	#4
	jr	c,2$
	ld	hl,(zc_a0)
	ld	bc,(zc_a3)
	or	a
	sbc	hl,bc
	jr	z,1$
2$:	ex	de,hl
	jp	zc_brF
1$:	ex	de,hl
	jp	zc_brT

; CF = (signed) zc_a0 < zc_a1 for jl; swapped for jg.
zh_jl:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	jr	zh_less
zh_jg:
	ld	hl,(zc_a1)
	ld	bc,(zc_a0)
zh_less:
	ld	a,h
	xor	#0x80
	ld	h,a
	ld	a,b
	xor	#0x80
	ld	b,a
	or	a
	sbc	hl,bc
	ex	de,hl
	jp	c,zc_brT
	jp	zc_brF

zh_dec_chk:
	ld	(zc_pc),de
	ld	a,(zc_a0)
	call	zc_rdvi
	jp	c,zc_fault_op
	dec	de
	push	de
	ld	a,(zc_a0)
	call	zc_wrvi
	pop	hl
	jp	c,zc_fault_op
	ld	bc,(zc_a1)		; new < a1
	jr	zh_chk
zh_inc_chk:
	ld	(zc_pc),de
	ld	a,(zc_a0)
	call	zc_rdvi
	jp	c,zc_fault_op
	inc	de
	push	de
	ld	a,(zc_a0)
	call	zc_wrvi
	pop	bc
	jp	c,zc_fault_op
	ld	hl,(zc_a1)		; a1 < new
zh_chk:
	ld	a,h
	xor	#0x80
	ld	h,a
	ld	a,b
	xor	#0x80
	ld	b,a
	or	a
	sbc	hl,bc
	ld	hl,(zc_pc)
	jp	c,zc_brT
	jp	zc_brF

zh_and:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	ld	a,h
	and	b
	ld	b,a
	ld	a,l
	and	c
	ld	c,a
	ex	de,hl
	ld	d,b
	ld	e,c
	jp	zc_store

zh_store:
	ld	(zc_pc),de
	ld	a,(zc_a0)
	ld	de,(zc_a1)
	call	zc_wrvi
	jp	c,zc_fault_op
	ld	hl,(zc_pc)
	jp	zc_next

zh_loadw:
	ex	de,hl
	GETSTORE
	ld	(zc_pc),hl
	ld	hl,(zc_a1)
	add	hl,hl
	ld	de,(zc_a0)
	add	hl,de
	ex	de,hl
	call	zc_rdw
	jp	c,zc_fault_op
	jp	zc_stsv

zh_loadb:
	ex	de,hl
	GETSTORE
	ld	(zc_pc),hl
	ld	hl,(zc_a1)
	ld	de,(zc_a0)
	add	hl,de
	ex	de,hl
	call	zc_rdb
	jp	c,zc_fault_op
	ld	e,a
	ld	d,#0
	jp	zc_stsv

zh_add:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	add	hl,bc
	ex	de,hl
	jp	zc_store
zh_sub:
	ld	hl,(zc_a0)
	ld	bc,(zc_a1)
	or	a
	sbc	hl,bc
	ex	de,hl
	jp	zc_store
zh_mul:
	push	de
	ld	bc,(zc_a0)
	ld	de,(zc_a1)
	; the smaller operand drives the loop
	ld	h,b
	ld	l,c
	or	a
	sbc	hl,de
	jr	c,1$
	ld	h,b
	ld	l,c
	ld	b,d
	ld	c,e
	ex	de,hl
1$:	; DE x BC, BC the smaller
	ld	hl,#0
	ld	a,b
	or	c
	jr	z,3$
2$:	srl	b
	rr	c
	jr	nc,4$
	add	hl,de
4$:	ex	de,hl
	add	hl,hl
	ex	de,hl
	ld	a,b
	or	c
	jr	nz,2$
3$:	ex	de,hl
	pop	hl
	jp	zc_store

zh_call2:
	ex	de,hl
	ld	a,#1
	jp	zc_call
zh_call1:
	ex	de,hl
	sub	a
	jp	zc_call
zh_call:
	ex	de,hl
	ld	a,(zc_argc)
	or	a
	jr	z,1$
	dec	a
	jp	zc_call
1$:	ld	(zc_pc),hl
	ld	a,#E_INVAL
	jp	zc_fault_op

zh_jz:
	ld	hl,(zc_a0)
	ld	a,h
	or	l
	ex	de,hl
	jp	z,zc_brT
	jp	zc_brF

zh_inc:
	ld	bc,#1
	jr	zh_incdec
zh_dec:
	ld	bc,#-1
zh_incdec:
	ld	(zc_pc),de
	push	bc
	ld	a,(zc_a0)
	call	zc_rdvi
	pop	hl
	jp	c,zc_fault_op
	add	hl,de
	ex	de,hl
	ld	a,(zc_a0)
	call	zc_wrvi
	jp	c,zc_fault_op
	ld	hl,(zc_pc)
	jp	zc_next

zh_ret:
	ld	(zc_pc),de
	sub	a
	ld	(zc_mode),a
	ld	de,(zc_a0)
	jp	zc_return

zh_jump:
	ex	de,hl
	ld	de,(zc_a0)
	ld	(zc_pc),hl
	ld	a,d
	dec	de
	dec	de
	and	#0x80
	jp	z,zc_relative
	bit	7,d
	jp	nz,zc_relative
	jp	zrl_far

zh_rtrue:
	ld	(zc_pc),de
	ld	de,#1
	jr	zh_rconst
zh_rfalse:
	ld	(zc_pc),de
	ld	de,#0
zh_rconst:
	sub	a
	ld	(zc_mode),a
	jp	zc_return

zh_print:
	ld	a,#1
	jr	zh_text
zh_print_ret:
	ld	a,#2
zh_text:
	ld	(zc_pc),de
	ld	(zc_tkind),a
	ex	de,hl
	call	zc_pclog
	sub	a
	ld	(zc_chan),a
	call	zt_start
	jp	c,zc_fault_op
	jp	zt_after

zh_nop:
	ex	de,hl
	jp	zc_next

zh_ret_popped:
	ld	(zc_pc),de
	sub	a
	ld	(zc_mode),a
	call	zh_popv
	jp	zc_return
zh_popv:
	sub	a
	call	zc_rdv
	ret	nc
	pop	hl
	jp	zc_fault_op

zh_new_line:
	ld	(zc_pc),de
	sub	a
	ld	(zc_chan),a
	ld	a,#10
	call	zc_outb
	jp	c,zc_fault_op
	ld	hl,(zc_pc)
	jp	zc_next

zh_storew:
	ld	(zc_pc),de
	ld	a,(zc_argc)
	cp	#3
	jr	nz,zh_badn
	ld	hl,(zc_a1)
	add	hl,hl
	ld	de,(zc_a0)
	add	hl,de
	ex	de,hl
	ld	bc,(zc_a2)
	call	zc_wrw
	jp	c,zc_fault_op
	ld	hl,(zc_pc)
	jp	zc_next
zh_badn:
	ld	a,#E_INVAL
	jp	zc_fault_op

zh_storeb:
	ld	(zc_pc),de
	ld	a,(zc_argc)
	cp	#3
	jr	nz,zh_badn
	ld	hl,(zc_a1)
	ld	de,(zc_a0)
	add	hl,de
	ex	de,hl
	ld	a,(zc_a2)
	ld	c,a
	call	zc_wrb
	jp	c,zc_fault_op
	ld	hl,(zc_pc)
	jp	zc_next

; ---------------------------------------------------------------------------
; Objects.  A = object; addresses as C:DE.
; ---------------------------------------------------------------------------
; C:DE = entry address of object A (nonzero): objects + 62 + 9(A - 1).
; EBOUNDS when the entry passes the story end.  Keeps B.
_zvm_core_entry::
zc_entry:
	or	a
	jr	z,9$
	dec	a
	ld	l,a
	ld	h,#0
	ld	e,l
	ld	d,h
	add	hl,hl
	add	hl,hl
	add	hl,hl
	add	hl,de
	ld	de,#62
	add	hl,de
	ld	de,(zc_objects)
	add	hl,de
	ex	de,hl
	ld	c,#0
	jr	nc,1$
	inc	c
1$:	; entry + 9 <= size  <=>  entry + 8 < size
	push	bc
	push	de
	ld	hl,#8
	add	hl,de
	ex	de,hl
	jr	nc,2$
	inc	c
2$:	call	zc_lt_size
	pop	de
	pop	bc
	jr	nc,8$
	or	a
	ret
8$:	ld	a,#E_BOUNDS
	scf
	ret
9$:	ld	a,#E_INVAL
	scf
	ret

; Add A to C:DE.
zc_add3:
	add	a,e
	ld	e,a
	ret	nc
	inc	d
	ret	nz
	inc	c
	ret

; Links of object A: B = parent, C = sibling, D = child.  Object 0: zeros.
_zvm_core_links::
zc_links:
	or	a
	jr	nz,1$
	ld	bc,#0
	ld	d,b
	ret
1$:	call	zc_entry
	ret	c
	ld	a,#4
	call	zc_add3
	call	zc_rdb3
	jr	c,2$
	ld	b,a
	inc	e
	call	z,zc_inc3
	push	bc
	call	zc_rdb3
	pop	bc
	jr	c,2$
	push	af
	inc	e
	call	z,zc_inc3
	push	bc
	call	zc_rdb3
	pop	bc
	jr	c,3$
	ld	d,a
	pop	af
	ld	c,a
	or	a
	ret
3$:	pop	af
2$:	ld	a,#E_BOUNDS
	scf
	ret

zc_inc3:
	inc	d
	ret	nz
	inc	c
	ret

; Attribute: A = object, B = attribute, zc_mode: 0 test, 1 set, 2 clear.
; A = 0/1 (set before the change).
zc_attr:
	ld	l,a
	ld	a,b
	cp	#32
	jr	nc,1$
	ld	a,l
	or	a
	jr	z,1$
	call	zc_entry
	ret	c
	ld	a,b
	rrca
	rrca
	rrca
	and	#3
	call	zc_add3
	ld	a,b
	and	#7
	ld	b,#0x80
	jr	z,3$
2$:	srl	b
	dec	a
	jr	nz,2$
3$:	push	bc
	call	zc_rdb3
	pop	hl			; H = mask
	ret	c
	ld	l,a
	and	h
	ld	a,#0
	jr	z,4$
	inc	a
4$:	push	af
	ld	a,(zc_mode)
	or	a
	jr	z,6$
	dec	a
	ld	a,l
	jr	nz,5$
	or	h
	jr	7$
5$:	ld	a,h
	cpl
	and	l
7$:	ld	b,c
	call	zc_wrb3
	jr	c,8$
6$:	pop	af
	or	a
	ret
8$:	pop	hl
	ret
1$:	ld	a,#E_INVAL
	scf
	ret

; Property list start of object A: C:DE.  Keeps nothing.
zc_prop_table:
	call	zc_entry
	ret	c
	ld	a,#7
	call	zc_add3
	call	zc_rdw3			; DE = table (16-bit)
	ret	c
	ld	c,#0
	push	de
	call	zc_rdb			; name length in words
	pop	de
	ret	c
	ld	l,a
	ld	h,#0
	add	hl,hl
	inc	hl
	add	hl,de
	ex	de,hl
	jr	nc,1$
	inc	c
1$:	; at > size: EBOUNDS (at - 1 < size)
	push	bc
	push	de
	ld	a,e
	or	d
	jr	nz,2$
	dec	c
2$:	dec	de
	call	zc_lt_size
	pop	de
	pop	bc
	jp	nc,zc_ebounds
	or	a
	ret

; Property A of object B: C:DE = data address (0 when absent), A = length.
zc_prop_addr:
	or	a
	jr	z,9$
	cp	#32
	jr	nc,9$
	ld	(zc_prop),a
	ld	a,b
	call	zc_prop_table
	ret	c
1$:	call	zc_lt_size
	jp	nc,zc_ebounds
	call	zc_rdb3
	ret	c
	inc	e
	call	z,zc_inc3
	or	a
	jr	z,8$			; end of the list
	ld	b,a
	and	#0x1F
	ld	hl,#zc_prop
	cp	(hl)
	jr	z,3$
	jr	c,8$			; below the property: absent
	ld	a,b
	rlca
	rlca
	rlca
	and	#7
	inc	a
	call	zc_add3
	jr	1$
3$:	ld	a,b
	rlca
	rlca
	rlca
	and	#7
	inc	a
	or	a
	ret
8$:	ld	de,#0
	ld	c,d
	sub	a
	ret
9$:	ld	a,#E_INVAL
	scf
	ret

; Name of object A: C:DE = its text (the table byte read for bounds).
zc_name_addr:
	or	a
	jr	z,1$
	call	zc_entry
	ret	c
	ld	a,#7
	call	zc_add3
	call	zc_rdw3
	ret	c
	ld	c,#0
	call	zc_rdb
	ret	c
	inc	de
	ld	a,d
	or	e
	jr	nz,2$
	inc	c
2$:	or	a
	ret
1$:	ld	a,#E_INVAL
	scf
	ret


zo_next:
	sub	a
	ret
zo_store:
	ld	a,#1
	or	a
	ret
; A = condition: branch on it.
zo_branch:
	push	af
	call	zc_cgetbranch
	pop	af
	ld	d,a
	ld	a,#2
	or	a
	ret
; Exactly A operands, else EINVAL (and the caller returns).
zo_argc:
	ld	hl,#zc_argc
	cp	(hl)
	ret	z
	pop	hl
	ld	a,#E_INVAL
	scf
	ret


zo_jin:
	call	zh_enter
	call	zc_cgetbranch
	ld	a,(zc_a0)
	call	zc_links
	ret	c
	ld	a,(zc_a1+1)
	or	a
	jr	nz,1$
	ld	a,(zc_a1)
	cp	b
	jr	nz,1$
	ld	a,#1
	jr	zo_branched
1$:	sub	a
	jr	zo_branched
zo_test_attr:
	call	zh_enter
	call	zc_cgetbranch
	sub	a
	call	zo_attr
	ret	c
zo_branched:
	ld	d,a
	ld	a,#2
	or	a
	ret
zo_clear_attr:
	call	zh_enter
	ld	a,#2
	call	zo_attr
	ret	c
	jp	zo_next
; zc_attr of zc_a0, zc_a1 in mode A.
zo_attr:
	ld	(zc_mode),a
	ld	a,(zc_a1)
	ld	b,a
	ld	a,(zc_a0)
	jp	zc_attr
zo_parent:
	call	zh_enter
	call	zc_cgetstore
	ld	a,(zc_a0)
	call	zc_links
	ret	c
	ld	e,b
	ld	d,#0
	ld	a,#1
	or	a
	ret
zo_sibling:
	call	zh_enter
	ld	b,#1
	jr	zo_link
zo_child:
	call	zh_enter
	ld	b,#2
zo_link:
	push	bc
	call	zc_cgetstore
	call	zc_cgetbranch
	ld	a,(zc_a0)
	call	zc_links
	pop	hl			; H = which
	ret	c
	dec	h
	ld	e,c
	jr	z,1$
	ld	e,d
1$:	ld	d,#0
	ld	a,#4
	or	a
	ret
zo_get_prop:
	call	zh_enter
	call	zc_cgetstore
	ld	a,(zc_a0)
	ld	b,a
	ld	a,(zc_a1)
	call	zc_prop_addr
	ret	c
	ld	b,a
	ld	a,c
	or	d
	or	e
	jr	z,2$
	dec	b
	jr	nz,1$
	call	zc_rdb3
	ret	c
	ld	e,a
	ld	d,#0
	jp	zo_store
1$:	call	zc_rdw3
	ret	c
	jp	zo_store
2$:	; the default: objects + 2(p - 1)
	ld	a,(zc_a1)
	dec	a
	ld	l,a
	ld	h,#0
	add	hl,hl
	ld	de,(zc_objects)
	add	hl,de
	ex	de,hl
	ld	c,#0
	jr	nc,3$
	inc	c
3$:	call	zc_rdw3
	ret	c
	jp	zo_store
zo_set_attr:
	call	zh_enter
	ld	a,#1
	ld	(zc_mode),a
	ld	a,(zc_a1)
	ld	b,a
	ld	a,(zc_a0)
	call	zc_attr
	ret	c
	jp	zo_next
zo_prop_addr:
	call	zh_enter
	call	zc_cgetstore		; before the data: the window moves
	ld	a,(zc_a0)
	ld	b,a
	ld	a,(zc_a1)
	call	zc_prop_addr
	ret	c
	jp	zo_store
zo_next_prop:
	call	zh_enter
	call	zc_cgetstore
	call	zv_get_next_prop
	ret	c
	ld	e,a
	ld	d,#0
	jp	zo_store
zo_prop_len:
	call	zh_enter
	; address 0: 0; past the story: EBOUNDS; header byte 0: EINVAL
	call	zc_cgetstore
	ld	de,(zc_a0)
	ld	a,d
	or	e
	jp	z,zo_store
	dec	de
	ld	c,#0
	call	zc_lt_size
	ccf
	ld	a,#E_BOUNDS
	ret	c
	call	zc_rdb
	ret	c
	or	a
	jr	nz,1$
	ld	a,#E_INVAL
	scf
	ret
1$:	rlca
	rlca
	rlca
	and	#7
	inc	a
	ld	e,a
	ld	d,#0
	jp	zo_store
zo_print_addr:
	ld	(zc_pc),de
	ld	de,(zc_a0)
	ld	c,#0
zo_print_at:
	sub	a
	ld	(zc_chan),a
	ld	a,#3
	ld	(zc_tkind),a
	call	zt_start
	jp	c,zc_fault_op
	jp	zt_after
zo_print_paddr:
	ld	(zc_pc),de
	ld	hl,(zc_a0)
	ld	c,#0
	add	hl,hl
	rl	c
	ex	de,hl
	jr	zo_print_at
zo_print_obj:
	ld	(zc_pc),de
	ld	a,(zc_a0)
	call	zc_name_addr
	jp	c,zc_fault_op
	jr	zo_print_at
zo_sread:
	call	zh_enter
	ld	a,#2
	call	zo_argc
	call	zv_sread
	ret	c
	ld	e,#S_INPUT
	ld	a,#3
	or	a
	ret

; The status line: globals 0-2, the header flags, the location's name on
; channel 1, then the status callback.
zv_status_update:
	ld	iy,(zc_vm)
	ld	l,ZV_STCB(iy)
	ld	h,ZV_STCB+1(iy)
	ld	a,h
	or	l
	jr	nz,1$
	ld	hl,(zc_outcb)
	ld	a,h
	or	l
	ret	z			; NC
1$:	ld	b,#0
	call	zc_gw			; location
	ret	c
	push	de
	ld	b,#2
	call	zc_gw			; value 1
	jr	c,9$
	push	de
	ld	b,#4
	call	zc_gw			; value 2
	jr	c,8$
	push	de
	ld	de,#1
	call	zc_rdb			; flags
	jr	c,7$
	rrca
	and	#1
	push	af
	; the location's name
	ld	hl,#7
	add	hl,sp
	ld	a,(hl)			; location low byte
	dec	hl
	or	(hl)
	jr	z,2$
	ld	a,(hl)
	call	zc_name_addr
	jr	c,6$
	ld	a,#1
	ld	(zc_chan),a
	call	zc_print
	push	af
	sub	a
	ld	(zc_chan),a
	pop	af
	jr	c,6$
2$:	ld	iy,(zc_vm)
	ld	l,ZV_STCB(iy)
	ld	h,ZV_STCB+1(iy)
	ld	a,h
	or	l
	jr	z,5$
	; status(user, location, value1, value2, time mode)
	pop	af			; time mode
	pop	bc			; value 2
	pop	hl			; value 1
	pop	de			; location
	exx
	push	bc
	exx
	push	af
	inc	sp
	push	bc
	push	hl
	ld	iy,(zc_vm)
	ld	l,ZV_SUSER(iy)
	ld	h,ZV_SUSER+1(iy)
	push	hl
	ld	l,ZV_STCB(iy)
	ld	h,ZV_STCB+1(iy)
	push	hl
	pop	iy
	pop	hl
	call	zc_calliy
	exx
	pop	bc
	exx
	call	zc_regen
	or	a
	ret	z
	scf
	ret
5$:	pop	af
	pop	bc
	pop	bc
	pop	bc
	or	a
	ret
6$:	pop	bc
7$:	pop	bc
8$:	pop	bc
9$:	pop	bc
	ret

; DE = global word at globals + B (17-bit address).
zc_gw:
	ld	hl,(zc_globals)
	ld	e,b
	ld	d,#0
	add	hl,de
	ex	de,hl
	ld	c,#0
	jr	nc,1$
	inc	c
1$:	jp	zc_rdw3

; sread: the status line, then the pending buffers.
zv_sread:
	call	zv_status_update
	ret	c
	ld	iy,(zc_vm)
	ld	de,(zc_a0)
	ld	ZV_PTEXT(iy),e
	ld	ZV_PTEXT+1(iy),d
	ld	hl,(zc_a1)
	ld	ZV_PPARSE(iy),l
	ld	ZV_PPARSE+1(iy),h
	ld	ZV_INPEND(iy),#1
	or	a
	ret

; get_next_prop: A = the next property number.
zv_get_next_prop:
	ld	a,(zc_a1)
	cp	#32
	jp	nc,zc_einval
	ld	(zc_tc),a
	ld	a,(zc_a0)
	call	zc_prop_table
	ret	c
	ld	a,(zc_tc)
	or	a
	jr	nz,1$
	call	zc_rdb3
	ret	c
	and	#0x1F
	ret
1$:	call	zc_lt_size
	jp	nc,zc_ebounds
	call	zc_rdb3
	ret	c
	call	zc_inc3e
	or	a
	jp	z,zc_einval
	ld	b,a
	and	#0x1F
	ld	hl,#zc_tc
	cp	(hl)
	jr	z,2$
	jp	c,zc_einval
	call	zc_psize
	jr	1$
2$:	call	zc_psize
	call	zc_rdb3
	ret	c
	and	#0x1F
	ret
; C:DE + (B >> 5) + 1.
zc_psize:
	ld	a,b
	rlca
	rlca
	rlca
	and	#7
	inc	a
	add	a,e
	ld	e,a
	ret	nc
	inc	d
	ret	nz
	inc	c
	ret
zc_inc3e:
	inc	e
	ret	nz
	inc	d
	ret	nz
	inc	c
	ret
zc_einval:
	ld	a,#E_INVAL
	scf
	ret

	.area _DATA
zc_lastrg:	.ds 1		; region of the story's last byte
	.globl zc_lastrg
