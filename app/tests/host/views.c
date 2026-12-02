/* Host model of the Mk2 objects and views the story backend uses: one
 * data zone of one 8 KiB page (host_zone), objects of 8 KiB pages, and the
 * view rules of the kernel's RST 28h operations (kernel/memory/mk2/
 * view_ops.asm, kernel/syscall/xmem.c kos_view_prepare/kos_view_release):
 * a zone's open views stack; OPEN of an open view is EBUSY; CLOSE of a
 * view that is not the top is EBUSY, of a closed one EINVAL; REPLACE needs
 * the replaced view on top; RELEASE of an open view is EBUSY.  The zone
 * shows the top view's object page, else the program's own page; the
 * model copies the shown page in and out.  Not modelled: timing, IRQs,
 * other zones, generations of stale ids.  The data-only segment zdyn is
 * host_zdyn (handle 2, CODE view HOST_ZDYN_VIEW); its ENTER is the VM's
 * and is not modelled (the host's C core reads the story through the
 * byte callbacks). */
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include "kos.h"
#include "zones.h"
#include "zvm.h"
#include "views.h"

unsigned char host_zone[8192];
unsigned char host_zdyn[16384];
unsigned char host_own[8192];
unsigned char host_pages[HOST_OBJECT_PAGES][8192];
unsigned int host_object_pages, host_objects, host_maps, host_prepares;
int host_alloc_failure, host_view_failure;
static struct { unsigned char used, open, page; } views[16];
static unsigned char stack[16], depth;

static unsigned char *backing(void)
{
	return depth ? host_pages[views[stack[depth - 1]].page] : host_own;
}

static void show(void (*change)(unsigned char), unsigned char id)
{
	memcpy(backing(), host_zone, sizeof(host_zone));
	change(id);
	memcpy(host_zone, backing(), sizeof(host_zone));
	++host_maps;
}

static void push(unsigned char id) { views[id].open = 1; stack[depth++] = id; }
static void pop(unsigned char id) { (void)id; views[stack[--depth]].open = 0; }

int xalloc(unsigned int size, unsigned int flags)
{
	assert(flags == KOS_XMEM_FLAG_UNITS && size && size <= HOST_OBJECT_PAGES);
	if (host_alloc_failure || host_objects) return -KOS_ENOSPC;
	host_object_pages = size;
	host_objects = 1;
	return 1;
}

int xfree(unsigned int h)
{
	unsigned int i;
	assert(h == 1 && host_objects == 1);
	for (i = 0; i < 16; ++i) assert(!views[i].open);
	memset(views, 0, sizeof(views));
	host_objects = 0;
	return 0;
}

int seginfo(unsigned int segment, struct kos_seg_info *out)
{
	assert(segment == SEG_ZDYN && out);
	memset(out, 0, sizeof(*out));
	out->size = sizeof(host_zdyn);
	out->kind = KOS_SEG_KIND_CODE;
	out->handle = 2;
	out->zone = ZONE_EXEC;
	out->view = HOST_ZDYN_VIEW;
	out->base = ZONE_EXEC_BASE;
	return 0;
}

/* The target core's binding (zvm.h); the host's C core has none. */
zvm_error_t zvm_set_resident(zvm_t *vm, uint8_t view, uint8_t *base, uint16_t length)
{
	assert(vm && view == HOST_ZDYN_VIEW && (uintptr_t)base == ZONE_EXEC_BASE &&
	       length && length <= sizeof(host_zdyn));
	return ZVM_OK;
}

int xwrite(unsigned int h, unsigned long offset, const void *data, unsigned int n)
{
	if (h == 2) {
		assert(offset + n <= sizeof(host_zdyn));
		memcpy(host_zdyn + offset, data, n);
		return (int)n;
	}
	assert(h == 1 && host_objects && offset + n <= host_object_pages * 8192ul);
	assert(!depth);
	memcpy(host_pages[offset / 8192] + (offset & 8191), data, n);
	return (int)n;
}

int xview(unsigned int handle, unsigned long offset, unsigned int length,
	  unsigned char zone, struct kview *v)
{
	unsigned char id;
	assert(handle == 1 && zone == 1 && (offset & 8191) == 0 && length == 8192);
	if (host_view_failure || offset / 8192 >= host_object_pages) return -KOS_EINVAL;
	for (id = 1; id < 16 && views[id].used; ++id) {}
	if (id == 16) return -KOS_ENOSPC;
	views[id].used = 1;
	views[id].page = (unsigned char)(offset / 8192);
	v->id = id; v->zone = zone;
	v->ptr = host_zone; v->length = 8192;
	++host_prepares;
	return 0;
}

int vopen(const struct kview *v)
{
	if (!v->id || v->id >= 16 || !views[v->id].used) return -KOS_EINVAL;
	if (views[v->id].open) return -KOS_EBUSY;
	show(push, v->id);
	return 0;
}

int vclose(const struct kview *v)
{
	if (!v->id || v->id >= 16 || !views[v->id].used || !views[v->id].open)
		return -KOS_EINVAL;
	if (stack[depth - 1] != v->id) return -KOS_EBUSY;
	show(pop, v->id);
	return 0;
}

static void swap_top(unsigned char id)
{
	views[stack[depth - 1]].open = 0;
	stack[depth - 1] = id;
	views[id].open = 1;
}

int vreplace(const struct kview *top, const struct kview *v)
{
	if (!v->id || v->id >= 16 || !views[v->id].used) return -KOS_EINVAL;
	if (views[v->id].open) return -KOS_EBUSY;
	if (!depth) return -KOS_EINVAL;
	if (stack[depth - 1] != top->id) return -KOS_EBUSY;
	show(swap_top, v->id);
	return 0;
}

int vfree(struct kview *v)
{
	if (!v->id || v->id >= 16 || !views[v->id].used) return -KOS_EINVAL;
	if (views[v->id].open) return -KOS_EBUSY;
	views[v->id].used = 0;
	v->id = 0;
	return 0;
}

unsigned int host_open_views(void) { return depth; }
unsigned int host_prepared_views(void)
{
	unsigned int i, n = 0;
	for (i = 0; i < 16; ++i) n += views[i].used;
	return n;
}
