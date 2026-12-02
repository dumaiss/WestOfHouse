#include "kos.h"
#include "kos/gfx.h"
#include "kos/timer.h"
#include "render.h"
#include "scene_cache.h"
#include <assert.h>
uint8_t fixture_hit(uint16_t x, uint16_t y);
void fixture_menu(menu_t *menu);
static uint8_t scene[40704], vram[512][256], saved[40704];
static unsigned int upload_at, upload_end, upload_calls, uploaded, closed, clock_closed, pointer_calls, flips;
static int shown_page = -1;
static struct { unsigned int x,y; char text[64]; uint8_t fg,bg; } calls[32];
static unsigned int texts;
int gfx_open(void) { return 0; }
void gfx_close(void) { ++closed; }
int gfx_set_mode(enum gfx_mode m) { assert(m==GFX_MODE_256x212_YJK_YAE || m==GFX_MODE_256x212_YJK); return 0; }
int gfx_set_palette(uint8_t first,uint8_t count,const struct gfx_rgb *colors)
{ assert(first==0 && count==7 && colors[4].r==255); return 0; }
int gfx_clear(gfx_color_t c) { assert(c<16); memset(vram,(c<<4)|8,sizeof(vram)); return 0; }
int gfx_font_set_glyph(enum gfx_font f,uint8_t code,const uint8_t *rows)
{ (void)code; assert(f==GFX_FONT_6X8 && rows[7]<=63); return 0; }
int gfx_fill_rect(uint16_t x,uint16_t y,uint16_t w,uint16_t h,gfx_color_t c,enum gfx_op op)
{
 unsigned int row; assert(c<16); assert(x+w<=256 && y+h<=512 && op==GFX_OP_COPY);
 for(row=y;row<y+h;++row) memset(&vram[row][x],(c<<4)|8,w);
 return 0;
}
int gfx_copy_rect(uint16_t x,uint16_t y,uint16_t dx,uint16_t dy,uint16_t w,uint16_t h)
{
 unsigned int row; assert(!(x%4) && !(dx%4) && !(w%4)); assert(x+w<=256 && dx+w<=256 && y+h<=512 && dy+h<=512);
 for(row=0;row<h;++row) memmove(&vram[dy+row][dx],&vram[y+row][x],w);
 return 0;
}
/* Whole-row uploads only. */
int gfx_upload_begin(uint16_t x,uint16_t y,uint16_t w,uint16_t h)
{ assert(!x && w==256 && h && y+h<=512); upload_at=y*256u; upload_end=upload_at+h*256u; ++upload_calls; return 0; }
int gfx_upload_write(const void *data,uint16_t length)
{ assert(upload_at+length<=upload_end); memcpy((uint8_t *)vram+upload_at,data,length); upload_at+=length; uploaded+=length; return length; }
int gfx_upload_end(void) { assert(upload_at==upload_end); return 0; }
int gfx_show_page(uint8_t page) { assert(page<2); shown_page=page; ++flips; return 0; }
/* The glyph pattern depends on the character, so an erased column shows.
 * In YJK+YAE opaque text writes whole bytes: the cell is widened to its
 * outer four-pixel group edges, the widening in the background colour,
 * except with GFX_TEXT_CELL (the glyph cells only). */
int gfx_text_n(uint16_t x,uint16_t y,const char *s,uint16_t n,const struct gfx_text_style *style)
{
 unsigned int row,col,end=x+n*6u,cell=style->flags&GFX_TEXT_CELL,left=cell?x:x&~3u,right=cell?end:(end+3u)&~3u;
 assert(style->fg<16 && style->bg<16); assert(end<=256 && y+8<=512);
 assert(texts<32); calls[texts].x=x; calls[texts].y=y;
 memcpy(calls[texts].text,s,n); calls[texts].text[n]=0;
 calls[texts].fg=style->fg; calls[texts].bg=style->bg; ++texts;
 for(row=y;row<y+8u;++row) for(col=left;col<right;++col) {
  uint8_t on=0;
  if(col>=x && col<end) { unsigned int k=(col-x)/6u,j=(col-x)%6u; uint8_t ch=(uint8_t)s[k]; on=ch!=' ' && (((ch>>(j%3u))^(row-y+j))&1u); }
  vram[row][col]=(uint8_t)(((on?style->fg:style->bg)<<4)|8);
 }
 return 0;
}
int gfx_text(uint16_t x,uint16_t y,const char *s,const struct gfx_text_style *style)
{ return gfx_text_n(x,y,s,(uint16_t)strlen(s),style); }
int gfx_rect(uint16_t x,uint16_t y,uint16_t w,uint16_t h,gfx_color_t c,enum gfx_op op)
{ return gfx_fill_rect(x,y,w,h,c,op); }
int gfx_line(uint16_t x,uint16_t y,uint16_t dx,uint16_t dy,gfx_color_t c,enum gfx_op op)
{ (void)x;(void)y;(void)dx;(void)dy;(void)c;(void)op; return 0; }
int gfx_display_enable(uint8_t enabled) { assert(enabled==1); return 0; }
int gfx_wait(void) { return 0; }
int gfx_pointer_bordered(int x,int y) { assert(x>=0 && x<256 && y>=0 && y<212); ++pointer_calls; return 0; }
int gfx_pointer_hide(void) { return 0; }
int timer_open(void) { return 7; }
int timer_now(int handle,uint32_t *now) { static uint32_t clock; assert(handle==7); *now=clock++; return 0; }
uint32_t timer_us(uint32_t n) { return n; }
int close(unsigned int handle) { assert(handle==7); ++clock_closed; return 0; }
static unsigned int resource_offset, resource_size, steps;
static unsigned int feeds;
/* The music's feed (main.c), called after each upload step. */
void woh_music_feed(void) { ++feeds; }
/* The scene cache: every new pair is read (scene_change's cold path). */
static unsigned int scene_flips;
int scene_change(uint16_t room,uint16_t state,uint16_t base)
{ (void)base; resource_offset=0; resource_size=40704; return room==180 && state==1 ? SCENE_COLD : SCENE_NONE; }
void scene_cold_done(uint8_t complete) { assert(complete); }
void scene_flip(void) { ++scene_flips; }
int resources_title(void) { resource_offset=0; resource_size=0; return 0; }
int resources_step(uint8_t *buffer,uint16_t max,const uint8_t **data)
{
 unsigned int n=resource_size-resource_offset; (void)buffer;
 if(n>max)n=max;
 *data=scene+resource_offset; resource_offset+=n; if(n)++steps; return (int)n;
}
void resources_step_done(void) {}
static int saw(const char *s,unsigned int x,unsigned int y)
{
 unsigned int i;
 for(i=0;i<texts;++i) if(!strcmp(calls[i].text,s) && calls[i].x==x && calls[i].y==y) return 1;
 return 0;
}
/* The prompt line after a render_prompt, against a whole redraw of the
 * same state: every row of the line equal, pixel for pixel. */
static void same_as_whole(const panel_t *p,uint8_t active)
{
 static uint8_t line[10][256]; unsigned int r;
 texts=0; assert(render_prompt(p,active)==0);
 for(r=0;r<10;++r) memcpy(line[r],vram[202+r],256);
 assert(render_game_screen()==0 && render_prompt(p,active)==0);
 for(r=0;r<10;++r) assert(!memcmp(line[r],vram[202+r],256));
}
int main(int argc,char **argv)
{
 FILE *file;
 panel_t p;
 menu_t menu;
 unsigned int a;
 assert(argc==2); file=fopen(argv[1],"rb"); assert(file);
 assert(!fseek(file,16,SEEK_SET));
 assert(fread(scene,1,sizeof(scene),file)==sizeof(scene)); fclose(file);
 assert(render_open()==0 && render_game_screen()==0);
 assert(render_present()==0 && !flips);
 /* A new scene: 8-row steps on the hidden page; the shown page untouched
  * until the flip, the UI on the target page. */
 memcpy(saved,vram,sizeof(saved));
 assert(render_scene(180,1)==0 && steps==20 && upload_calls==20 && uploaded==40704 && feeds==20);
 assert(!memcmp(scene,vram[256],sizeof(scene)) && !memcmp(saved,vram,sizeof(saved)) && !flips);
 panel_init(&p); panel_begin(&p,0); panel_finish(&p);
 texts=0; assert(render_panel(&p,0)==0 && render_prompt(&p,0)==0 && saw("> ",2,459));
 assert(!memcmp(saved,vram,sizeof(saved)) && !flips);
 assert(render_present()==0 && flips==1 && shown_page==1 && scene_flips==1);
 /* The same pair: no upload, no flip; the UI on the shown page. */
 assert(render_scene(180,1)==0 && upload_calls==20);
 texts=0; assert(render_prompt(&p,1)==0 && render_present()==0 && flips==1);
 /* No artwork: the hidden page's scene is background; page 1 keeps 180/1. */
 texts=0; assert(render_scene(79,0)==0 && upload_calls==20);
 for(a=0;a<sizeof(scene);++a) assert(((uint8_t *)vram)[a]==0x18);
 assert(!memcmp(scene,vram[256],sizeof(scene)));
 texts=0; assert(render_panel(&p,0)==0 && render_prompt(&p,0)==0 && saw("> ",2,203));
 assert(render_present()==0 && flips==2 && shown_page==0);
 memcpy(saved,vram,sizeof(saved));
 assert(render_pointer(70,140,1)==0 && pointer_calls==1 && !memcmp(saved,vram,sizeof(saved)));
 /* The menu: a save-under at page 0's (0, 212), restored on close; a
  * hover redraw keeps it. */
 fixture_menu(&menu); texts=0; assert(render_menu(&menu)==0);
 assert(memcmp(saved,vram,sizeof(saved)));
 menu.selected=1; assert(render_menu(&menu)==0);
 assert(render_menu_close(&menu)==0 && !memcmp(saved,vram,sizeof(saved)));
 /* On page 1 too: the menu over the scene there, restored. */
 assert(render_scene(180,1)==0 && render_present()==0 && shown_page==1 && upload_calls==40);
 memcpy(saved,vram[256],sizeof(saved));
 assert(render_menu(&menu)==0 && memcmp(saved,vram[256],sizeof(saved)));
 assert(render_menu_close(&menu)==0 && !memcmp(saved,vram[256],sizeof(saved)));
 assert(render_game_screen()==0);
 panel_init(&p); panel_begin(&p,0);
 for(a=0;a<PANEL_ROWS+1u;++a) { panel_byte(&p,'a'); panel_byte(&p,'\n'); }
 panel_finish(&p); texts=0;
 assert(render_panel(&p,0)==0 && saw("[...]",14,193));
 texts=0; assert(render_prompt(&p,1)==0);
 assert(saw("> ",2,203) && saw("(PgUp/PgDn)",158,203) && saw("\037",242,203));
 for(a=0;a<40;++a) panel_insert(&p,'x');
 texts=0; assert(render_prompt(&p,1)==0);
 assert(!saw("(PgUp/PgDn)",158,203) && !saw("\037",242,203));
 /* Incremental: a keystroke draws only the changed cells and the cursor,
  * and the line equals a whole redraw. */
 { static uint8_t line[10][256]; unsigned int r;
   assert(panel_backspace(&p)); assert(panel_backspace(&p));
   texts=0; assert(render_prompt(&p,1)==0);
   assert(texts==1 && !saw("> ",2,203));
   for(r=0;r<10;++r) memcpy(line[r],vram[202+r],256);
   assert(render_game_screen()==0); texts=0; assert(render_prompt(&p,1)==0 && saw("> ",2,203));
   for(r=0;r<10;++r) assert(!memcmp(line[r],vram[202+r],256)); }
 /* Typing and editing a command one key at a time: after every key the
  * line equals a whole redraw (each run writes its own cells), with
  * the hint (24 cells), the arrows (36: none, down, both, up) and a
  * scrolled line (40). */
 { unsigned int v,i,n;
   for(v=0;v<4;++v) { const char *typed="open mailbox then take all from the sack and read the leaflet carefully now ok";
   const char *edit="mw";
   p.count=v==0 ? 1 : 3; p.view=v==3 ? 2 : v==2 ? 1 : 0; p.hint=v!=1;
   while(panel_backspace(&p)) {}
   while(panel_delete(&p)) {}
   assert(render_game_screen()==0 && render_prompt(&p,1)==0);
   for(i=0;typed[i];++i) { assert(panel_insert(&p,(uint8_t)typed[i])); same_as_whole(&p,1); }
   for(n=0;n<45;++n) { --p.cursor; same_as_whole(&p,1); }
   for(i=0;edit[i];++i) { assert(panel_insert(&p,(uint8_t)edit[i])); same_as_whole(&p,1); }
   for(n=0;n<5;++n) { assert(panel_backspace(&p)); same_as_whole(&p,1); }
   for(n=0;n<5;++n) { assert(panel_delete(&p)); same_as_whole(&p,1); }
   same_as_whole(&p,0); same_as_whole(&p,1);
   for(p.cursor=0,n=0;n<p.command_length;++n) { ++p.cursor; same_as_whole(&p,1); }
   while(panel_backspace(&p)) same_as_whole(&p,1); }
   /* A cell changed away from the cursor, even and odd. */
   while(panel_backspace(&p)) {}
   for(i=0;i<20;++i) assert(panel_insert(&p,'a'));
   same_as_whole(&p,1);
   for(i=2;i<10;++i) { p.command[i]='Z'; same_as_whole(&p,1); }
   while(panel_backspace(&p)) {}
   /* The arrows change under a cursor at the line's last cells. */
   p.hint=0; assert(render_game_screen()==0 && render_prompt(&p,1)==0);
   for(i=0;i<35;++i) assert(panel_insert(&p,'a'));
   for(p.cursor=35;p.cursor>32;--p.cursor) for(n=0;n<5;++n) { p.view=(uint8_t)("\0\2\1\0\2"[n]); same_as_whole(&p,1); } }
 render_close(); assert(closed==1 && clock_closed==1);
 puts("render contract tests passed: stepped scene on the hidden page, flip, missing scene, geometry, history, prompt (incremental), menu save-under on both pages");
 return 0;
}
