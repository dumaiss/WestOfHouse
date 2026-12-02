/* The VM's execution scope over the mapped story.  Its own module: it
 * calls zvm_run, and the story callbacks (mapped_story.c) are permanent
 * with their whole call closure, which must not take the VM.  The shown
 * story page is closed before the caller resumes. */
#include "mapped_story.h"
#include "kos.h"

/* The scope's end: the shown page closes, the identity is invalid. */
void mapped_story_release(mapped_story_t *m)
{
	m->held_slot = MAPPED_STORY_NONE;
	if (m->held)
		(void)vclose(&m->views[m->shown]);
	m->held = m->active = 0;
}

zvm_status_t mapped_story_run(mapped_story_t *m, zvm_t *vm, uint16_t budget)
{
	zvm_status_t status;
	if (m->active) return ZVM_FAULT;
	m->active = 1;
	m->held = 0;
	m->held_slot = MAPPED_STORY_NONE;
	status = zvm_run(vm, budget);
	mapped_story_release(m);
	return status;
}
