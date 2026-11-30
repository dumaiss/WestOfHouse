/* The host model's zones.h: the data zone `story` is host_zone
 * (tests/host/views.c), at an address below 4 GiB (-no-pie). */
#ifndef WOH_HOST_ZONES_H
#define WOH_HOST_ZONES_H
#include <stdint.h>
extern unsigned char host_zone[8192];
#define ZONE_STORY      1u
#define ZONE_STORY_BASE ((unsigned int)(uintptr_t)host_zone)
#define ZONE_STORY_SIZE 0x2000u
#endif
