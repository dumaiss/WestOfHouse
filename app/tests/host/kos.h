#ifndef WOH_HOST_KOS_H
#define WOH_HOST_KOS_H
#include <stdio.h>
#include <string.h>
/* The model is of the Zephyr-80 Mk2 target (its segment record). */
#ifndef KOS_BOARD_MK2
#define KOS_BOARD_MK2 1
#endif
#include "kos/types.h"
#include "kos/errno.h"
#include "kos/fs.h"
#include "kos/xmem.h"
#include "kos/seg.h"
int open(const char *, unsigned char);
int close(unsigned int);
int blob(unsigned int);
int xread(unsigned int, unsigned long, void *, unsigned int);
int xwrite(unsigned int, unsigned long, const void *, unsigned int);
int xalloc(unsigned int, unsigned int);
int xfree(unsigned int);
int seginfo(unsigned int segment, struct kos_seg_info *out);
/* The SDK's views (user/sdk/include/kos/xmem.h, whose guard this
 * model takes), modelled by tests/host/views.c. */
#define KOS_SDK_XMEM_H
struct kview {
	unsigned char id;
	unsigned char zone;
	void *ptr;
	unsigned int length;
};
int xview(unsigned int handle, unsigned long offset, unsigned int length,
	  unsigned char zone, struct kview *v);
int vopen(const struct kview *v);
int vclose(const struct kview *v);
int vreplace(const struct kview *top, const struct kview *v);
int vfree(struct kview *v);
#endif
