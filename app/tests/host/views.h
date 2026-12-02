/* tests/host/views.c: the host model's state. */
#ifndef WOH_HOST_VIEWS_H
#define WOH_HOST_VIEWS_H
#define HOST_OBJECT_PAGES 16u
#define HOST_ZDYN_VIEW 15u
extern unsigned char host_zone[8192], host_own[8192], host_zdyn[16384];
extern unsigned char host_pages[HOST_OBJECT_PAGES][8192];
extern unsigned int host_object_pages, host_objects, host_maps, host_prepares;
extern int host_alloc_failure, host_view_failure;
unsigned int host_open_views(void);
unsigned int host_prepared_views(void);
#endif
