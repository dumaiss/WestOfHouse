; The cold half's code segment ordinal for the hot half's calls (COLD k in
; zcore.asm).  zcold.asm defines b_zcold; the placer sets it to the
; ordinal of zcold's code segment, and only a reference from another
; module sees the placed value.
	.module zcoldb
	.globl b_zcold, zc_coldb, zk_ordinal

	.area _CODE
zk_ordinal::
	ld	a,#b_zcold
	ld	(zc_coldb),a
	ret
