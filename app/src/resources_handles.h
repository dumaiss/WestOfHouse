#ifndef WOH_RESOURCES_HANDLES_H
#define WOH_RESOURCES_HANDLES_H
#include "kos/kres.h"
/* The KRES descriptors whose addresses leave the resource code: the story
 * and music readers keep their kres_resource as context, and each resource
 * points at its container.  They are permanent storage (resources_handles.c),
 * visible whichever segment the CODE zone shows; resources.c's other state
 * is private to its segment. */
extern kres_container resources_archive;
/* The music streams through a container of its own: its own file handle,
 * so its reads never move the story's and scenes' file position. */
extern kres_container resources_music_archive;
extern kres_resource resources_story_res;
extern kres_resource resources_music_res;
extern char resources_origin_path[KOS_PATH_MAX];
#endif
