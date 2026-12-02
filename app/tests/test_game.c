/* Actual story and the C VM over the mapped story's byte callbacks. Models
 * the story object's views (tests/host/views.c) and allocation/read
 * failures, not OS timing, interrupts, or physical decoding. */
#include "kos.h"
#include "game.h"
#include "probe.h"
#include "zvm_internal.h"
#include "views.h"
#include <assert.h>
#include <stdint.h>
static uint8_t source[131070], original[131070];
static uint32_t source_size;
static unsigned int source_calls;
static int file_open, missing, source_failure, staging_failure;
woh_probe_t woh_probe;
static panel_t panel;
extern game_t game;
/* The host's C core takes the 512-byte page contract; the target page
 * callback (src/mapped_story_page.asm, the region contract) has no host
 * build: here the page callback refuses and the core uses the byte
 * callbacks. */
uint8_t *mapped_story_page(void *user, uint32_t address, uint8_t write)
{ (void)user; (void)address; (void)write; return 0; }
int open(const char *path, unsigned char flags)
{ (void)path; (void)flags; if (missing) return -KOS_ENOENT; assert(!file_open); file_open=1; return 1; }
int close(unsigned int handle) { assert(handle==1 && file_open); file_open=0; return 0; }
static int read_at(void *context, uint32_t offset, void *out, uint16_t n)
{
 (void)context; ++source_calls;
 if (source_failure || (staging_failure && source_calls>1)) return -KOS_EIO;
 assert(offset+n<=source_size); memcpy(out,source+offset,n); return n;
}
int kos_reader_from_handle(kos_reader_t *reader, kos_handle_source_t *handle)
{ reader->context=handle; reader->read_at=read_at; reader->size=source_size; return 0; }
static void reset(void)
{
 assert(!file_open && !host_objects && !host_open_views());
 source_calls=host_maps=0;
 missing=host_alloc_failure=host_view_failure=source_failure=staging_failure=0;
 memcpy(source,original,source_size);
 panel_init(&panel); panel_begin(&panel,0);
}
static zvm_status_t advance(void)
{
 for (unsigned int n=0;n<10000;++n) {
  zvm_status_t status=game_step(&game);
  assert(!host_open_views() && !game.mapped.active);
  if (status!=ZVM_YIELDED) return status;
 }
 assert(!"instruction budget exceeded"); return ZVM_FAULT;
}
int main(int argc, char **argv)
{
 FILE *file;
 unsigned int preload_reads;
 assert(argc==2 && (uintptr_t)host_zone<=UINT32_MAX);
 file=fopen(argv[1],"rb"); assert(file);
 source_size=(uint32_t)fread(original,1,sizeof(original),file); fclose(file); assert(source_size>64);
 reset(); missing=1; assert(game_open(&game,"story",&panel)==-1); game_close(&game);
 reset(); source_failure=1; assert(game_open(&game,"story",&panel)==-2); game_close(&game);
 reset(); source[2]^=1; assert(game_open(&game,"story",&panel)==-3); game_close(&game);
 reset(); host_alloc_failure=1; assert(game_open(&game,"story",&panel)==-7); game_close(&game);
 reset(); staging_failure=1; assert(game_open(&game,"story",&panel)==-7); game_close(&game);
 reset(); host_view_failure=1; assert(game_open(&game,"story",&panel)==-7); game_close(&game);
 reset(); assert(game_open(&game,"story",&panel)==0);
 assert(host_objects==1 && host_object_pages==(source_size+8191)/8192);
 /* The resident area holds the story's first 16 KiB. */
 assert(!memcmp(host_zdyn,original,source_size<sizeof(host_zdyn)?source_size:sizeof(host_zdyn)));
 /* Every page has its view: the last byte reads through the callbacks. */
 {
  uint8_t value;
  uint32_t last=source_size-1;
  assert(mapped_story_read(&game.mapped,last,&value)==ZVM_OK && value==original[last] &&
         !host_open_views());
 }
 preload_reads=source_calls;
 assert(advance()==ZVM_NEED_INPUT && game_observe(&game)==0 && game.here==180 && game.state==1);
 game_output_finish(&panel); panel_finish(&panel); panel_begin(&panel,"north");
 assert(game_submit(&game,"north")==ZVM_OK);
 assert(!host_open_views() && !game.mapped.active && game.mapped.held_slot==MAPPED_STORY_NONE);
 game.mapped.active=1; assert(game_submit(&game,"north")==ZVM_ESTATE); game.mapped.active=0;
 assert(advance()==ZVM_NEED_INPUT && game_observe(&game)==0 && game.here==81 && game.state==1);
 assert(source_calls==preload_reads && !memcmp(source,original,source_size));
 game_output_finish(&panel); game_close(&game);
 reset(); assert(game_open(&game,"story",&panel)==0);
 ZVM_STATE(&game.vm)->pc=source_size;
 assert(advance()==ZVM_FAULT && zvm_error(&game.vm)==ZVM_EBOUNDS); game_close(&game);
 reset(); assert(!strcmp(game_load_error(-7),"story page preload failed"));
 puts("game integration: PASS (real story/movement, no runtime source reads, mapped scope restoration, resident area filled, preload and view failures, VM fault, cleanup)");
 return 0;
}
