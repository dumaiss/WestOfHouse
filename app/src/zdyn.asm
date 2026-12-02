; The story's resident area (zvm_set_resident): a data-only CODE segment
; over the exec zone.  The story setup fills its 16 KiB with the story's
; first 16 KiB; the VM shows it with RST 28h ENTER of the segment's view.
	.module zdyn
	.globl _zdyn

	.area _DATA
_zdyn::
	.ds	0x4000
