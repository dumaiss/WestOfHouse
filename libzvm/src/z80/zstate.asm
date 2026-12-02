; Z-machine core state: the fixed block the hot core addresses directly.
; Everything here is zeroed storage; the bind (zvm_init/zvm_init_memory)
; sets it; zvm_set_resident sets the resident area's fields.
	.module zstate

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
	.globl zc_brs, zc_bro, zc_tc, zc_tend, zc_end, zc_mode
	.globl zc_coldb, zc_coldtab, zc_reshi, zc_resbase, zc_resview
	.globl zc_cookie, zc_dynon, zc_vmaxr, zc_ltag

	.area _DATA
zc_loc:				; locals: local v at zc_loc + 2v (v = 1..15), native order
zc_nlim:	.ds 2		; the current frame's local count + 1 (local 0's slot)
		.ds 30
zc_nloc:	.ds 1		; the current frame's local count
zc_a0:		.ds 2		; operand values, native order
zc_a1:		.ds 2
zc_a2:		.ds 2
zc_a3:		.ds 2
zc_argc:	.ds 1		; operand count (variable form)
zc_svar:	.ds 1		; store variable of the current instruction
zc_pc:		.ds 2		; native PC between instructions / across handler work
zc_pcpg:	.ds 1		; region of the PC; FEh outside the story
zc_pcwin:	.ds 1		; native high byte of the PC region's base
zc_pchi:	.ds 1		; its lines a branch reaches directly (0: none), after zc_pcwin
zc_cur:		.ds 1		; region the window shows (FFh none)
zc_curhi:	.ds 1		; zc_cur << 5 for a 16-bit address (01h: none / >= 10000h)
zc_winhi:	.ds 1		; native high byte of the shown window's base
zc_work:	.ds 1		; work counter, high byte (low byte in B')
zc_raw:		.ds 1		; opcode byte of the current instruction
zc_istart:	.ds 2		; native start of this instruction
zc_ipg:		.ds 1		; its region (FEh: logical address in zc_ilog)
zc_iprev:	.ds 2		; native start of the previous instruction
zc_ppg:		.ds 1		; its region (FEh: zc_plog)
zc_ilog:	.ds 3
zc_plog:	.ds 3
zc_badpc:	.ds 3		; logical PC when zc_pcpg = FEh
zc_opend:	.ds 2		; native end of the operands
zc_flog:	.ds 3		; call's fault PC: native address, region
zc_sp:		.ds 2		; evaluation stack: native address of the next free word
zc_sbase:	.ds 2		; the current frame's stack base (native)
zc_fc:		.ds 1		; frame count, the root included
zc_frame:	.ds 2		; the current frame's record (frame count >= 2)
zc_stk:		.ds 2		; evaluation stack (bound zvm_t)
zc_frames:	.ds 2		; frame records (bound zvm_t)
zc_glob:	.ds 2		; native address of global v's word minus 2v
zc_vmax:	.ds 1		; first global not read or written through zc_glob
zc_gall:	.ds 1		; 1: globals 16-255 all at zc_glob (even), writable
zc_globals:	.ds 2		; logical addresses from the header
zc_objects:	.ds 2
zc_abbr:	.ds 2
zc_static:	.ds 2
zc_size:	.ds 3		; story size (17 bits)
zc_small:	.ds 1		; 1: the story is below 10000h
zc_flat:	.ds 1		; 1: flat story buffer
zc_flathi:	.ds 1		; its high byte (the buffer is 256-byte aligned)
zc_vm:		.ds 2		; the bound context
zc_valid:	.ds 1		; 1: the bound context passed header validation
zc_runsp:	.ds 2		; SP at zvm_run entry
zc_tmp:		.ds 2		; byte callback result
zc_rdcb:	.ds 2		; byte callbacks, their user, the page callback
zc_wrcb:	.ds 2
zc_muser:	.ds 2
zc_pgcb:	.ds 2
zc_gen:		.ds 2		; the generation byte (page mode)
zc_outcb:	.ds 2		; output callback and its user
zc_ouser:	.ds 2
zc_status:	.ds 1
zc_error:	.ds 1
zc_mode:	.ds 1		; fault PC rule of a nested error
zc_brs:		.ds 1		; branch byte (sense in bit 7)
zc_bro:		.ds 2		; branch offset
zc_tc:				; text decoder (scratch for others between texts: 10 bytes)
zt_adr:		.ds 3		; the next word's address
zt_w:		.ds 2		; the current word, native order
zt_i:		.ds 1		; its next Z-character (0-2; 3: the next word)
zt_md:		.ds 1		; 0-2 alphabet, 3/4 escape first/second, 5 abbreviation
zt_eh:		.ds 1		; escape high bits / abbreviation table (1-3)
zt_dep:		.ds 1		; abbreviation depth
zt_ac:		.ds 1		; abbreviation character
zt_left:	.ds 1		; words readable at zt_np (0: read through the window)
zt_np:		.ds 2		; native address of the next word
zt_stk:		.ds 24		; the outer strings: 4 x (address 3, word 2, index 1)
zc_tkind:	.ds 1		; text instruction: 0 none (status line), 1 print, 2 print_ret, 3 other; bit 7 yielded
zc_tpend:	.ds 1		; 1: a yielded text resumes at the next zvm_run
zc_tfl:		.ds 3		; yielded text: its fault PC (logical)
zc_tcont:	.ds 3		; yielded text of kind 3: the PC after it (logical)
zc_smode:	.ds 1		; zc_show: 0 page callback, 1 flat buffer, 2 refused
zc_tend:	.ds 3		; text end address (print, print_ret)
zc_coldb:	.ds 1		; the cold half's code segment ordinal
zc_coldtab:	.ds 2		; its routine the hot half calls (zv_op)
zc_dynon:	.ds 1		; zc_reshi while the resident area is shown (a slice), else 0
zc_reshi:	.ds 1		; resident area: its length's high byte (0: none); after zc_dynon
zc_resbase:	.ds 1		; its native base's high byte
zc_resview:	.ds 1		; the CODE view that shows it
zc_cookie:	.ds 1		; the activation of that view during a slice
zc_vmaxr:	.ds 1		; zc_vmax while zc_dynon
zc_ltag:	.ds 1		; resident line in the context's line buffer (FFh none)
zc_end:
