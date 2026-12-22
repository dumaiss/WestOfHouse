# WOH application and explicit KRES resource package.
.DEFAULT_GOAL := all
KOS_SDK_ROOT ?= ../vendor/kos-sdk-0.2.0
ifneq ($(shell cat "$(KOS_SDK_ROOT)/VERSION" 2>/dev/null),0.2.0 abi 4)
$(error WestOfHouse requires KonaOS SDK 0.2.0 ABI 4)
endif
ifeq ($(shell sed -n '/^S kos_seg_start Ref/p' "$(KOS_SDK_ROOT)/lib/crt0.rel"),)
$(error WestOfHouse requires the SDK crt0)
endif
KOS_BUILD := build/target
EXE_LIB_DIR := build/lib
STORY ?= ../libzvm/build/ZORK1.Z3
BINDINGS ?= ../libzvm/build/ZORK1.WOH
SDCC ?= sdcc
SDAR ?= sdar
CC ?= cc
PYTHON ?= python3
# The VM's hot core calls the story and output callbacks through pointers.
KOS_POINTER_MEMBERS_zvm :=
include $(KOS_SDK_ROOT)/mk/kos.mk
VPATH := src:../libzvm/tests:../tools/scene-hotspots

SOURCES := src/main.c src/game.c src/mapped_story.c src/mapped_story_page.asm src/mapped_story_run.c src/mapped_story_setup.c src/game_output.c src/render.c src/panel.c src/panel_edit.c src/menu.c src/resources.c src/resources_handles.c src/scene_cache.c ../tools/scene-hotspots/consumer.c src/zdyn.asm
# Zephyr-80 Mk2 layout: permanent code, data and the stack below 8000h; a
# CODE zone over pages 4-5 holding the application, libgfx and libkres as
# overlays (the VM's cold half, the story setup and the scene cache with
# the hotspot consumer in `vm`); the story's pages shown one
# at a time in the data zone `story` (page 6).  The VM's hot core, the
# story callbacks and the output hooks are permanent: the core runs while
# the story zone shows the story, the callbacks are reached through
# function pointers; libgfx's mode member stays permanent for speed.  The
# data-only segment `zdyn` in the exec zone holds the story's first 16 KiB
# (the VM's resident area, shown while the VM runs).  resources.c's own
# tables and buffers are private to `kres`, scene_cache.c's (the slots and
# both hotspot tables) to `vm`; the KRES descriptors readers hold
# (resources_handles.c) are permanent.  `seginfo` goes with its
# callers into `home`; libgfx's upload from XMEM goes with its one caller,
# the scene cache, into `vm`.
$(eval $(call exe_program,woh,.,$(SOURCES),STACK=768,STACK_TOP=0x8000,LIBS=zvm:gfx:kres:snd,ZONES=exec=4+2/code:story=6+1,OVERLAYS=home@exec:con@exec:gfx@exec:kres@exec:vm@exec,DATASEGS=zdyn@exec,PERMANENT=game_output.c,PLACE=zdyn.asm=zdyn:libgfx.lib(v9958_io.rel)=permanent:libgfx.lib(gfx_mode.rel)=con:libgfx.lib(v9958_gfx.rel)=con:libgfx.lib(gfx_console.rel)=con:libgfx.lib(gfx.rel)=con:libgfx.lib(gfx_palette.rel)=con:libgfx.lib(gfx_pointer_1.rel)=con:libgfx.lib(gfx_pointer_2.rel)=con:libgfx.lib(gfx_border.rel)=con:libgfx.lib(gfx_upload_xmem.rel)=vm:mapped_story.c=permanent:mapped_story_page.asm=permanent:libzvm.lib(zcore.rel)=permanent:libzvm.lib(zcold.rel)=vm:resources.c=kres:libkres.lib(kres_catalog.rel)=kres:libkres.lib(kres_xmem.rel)=kres:libkres.lib(kres_read.rel)=kres:libkres.lib(kres_state.rel)=kres:mapped_story_setup.c=vm:scene_cache.c=vm:consumer.c=vm:libkos.lib(seg.rel)=home,PRIVATE=resources.c:scene_cache.c,INCLUDES=src:gfx:build/assets:../build/assets:../tools/scene-hotspots:../libzvm/include:../libzvm/tests:$(KOS_SDK_ROOT)/include/kos))

.PHONY: all app bundle resources test clean FORCE
all: bundle
# The resource builder hashes inputs and writes only changed payloads/headers.
resources:
	$(PYTHON) ../tools/assets/asset.py build --sdk $(abspath $(KOS_SDK_ROOT))
../build/assets/resource_names.h: resources
build/assets/inputs.json build/assets/woh_bindings.h &: tools/prepare.py $(STORY) $(BINDINGS)
	$(PYTHON) tools/prepare.py --story $(STORY) --metadata $(BINDINGS) --output build/assets
$(woh_COBJS): Makefile $(wildcard src/*.h) gfx/gfx_border.h build/assets/woh_bindings.h ../build/assets/resource_names.h

build/lib/libzvm.lib: FORCE
	$(MAKE) -C ../libzvm library KOS_SDK_ROOT=$(abspath $(KOS_SDK_ROOT))
	mkdir -p $(@D)
	cp ../libzvm/build/lib/libzvm.lib $@
build/lib/libcon.lib: $(KOS_SDK_ROOT)/lib/libcon.lib
	mkdir -p $(@D)
	cp $< $@
build/lib/libapp.lib: $(KOS_SDK_ROOT)/lib/libapp.lib
	mkdir -p $(@D)
	cp $< $@
build/lib/libkres.lib: $(KOS_SDK_ROOT)/lib/libkres.lib
	mkdir -p $(@D)
	cp $< $@
build/lib/libsnd.lib: $(KOS_SDK_ROOT)/lib/libsnd.lib
	mkdir -p $(@D)
	cp $< $@
build/gfx_border.rel: gfx/gfx_border.c gfx/gfx_border.h Makefile
	mkdir -p $(@D)
	$(SDCC) -mz80 -c --nostdinc --Werror -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Igfx $< -o $@
build/lib/libgfx.lib: $(KOS_SDK_ROOT)/lib/libgfx.lib build/gfx_border.rel tools/extend_gfx.py
	$(PYTHON) tools/extend_gfx.py --sdk $(KOS_SDK_ROOT) --extra build/gfx_border.rel --output $@ --sdar $(SDAR)

app: build/WestOfHouse/WOH.APP

build/WestOfHouse/WOH.APP: $(woh_EXE) resources icon.txt
	$(PYTHON) tools/check_vm_residency.py build/target/user/woh/place/placement.json
	rm -rf build/app-resources
	$(KOS_SDK_ROOT)/tools/kres unpack build/WestOfHouse/WOH.KPR build/app-resources >/dev/null
	$(PYTHON) $(KOS_SDK_ROOT)/tools/apppack.py $(woh_EXE) $@ \
		--name "West of House" --version "1.0" --author "West of House" \
		--description "Interactive fiction adventure with illustrated scenes and music." \
		--icons icon.txt --resources build/app-resources
	rm -rf build/app-resources

bundle: $(woh_EXE) resources build/WestOfHouse/WOH.APP
	$(PYTHON) tools/check_vm_residency.py build/target/user/woh/place/placement.json
	mkdir -p build/WestOfHouse
	cp $(woh_EXE) build/WestOfHouse/woh.exe
	rm -f build/WestOfHouse/zork1.z3
	cd build/WestOfHouse && sha256sum WOH.APP woh.exe WOH.KPR > SHA256SUMS
	@printf '%s\n' 'Deploy: $(abspath build/WestOfHouse/WOH.APP)' '        $(abspath build/WestOfHouse/woh.exe)' '        $(abspath build/WestOfHouse/WOH.KPR)'

test: resources build/assets/woh_bindings.h
	mkdir -p build/host
	$(CC) -std=c99 -Wall -Wextra -Werror -I$(KOS_SDK_ROOT)/include/abi -Isrc tests/test_panel.c src/panel.c src/panel_edit.c src/menu.c tests/fixture.c -o build/host/test_panel
	build/host/test_panel
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host -I../libzvm/tests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Isrc -Igfx tests/test_render.c src/render.c src/panel.c src/panel_edit.c src/menu.c tests/fixture.c -o build/host/test_render
	build/host/test_render ../build/assets/runtime/scenes/room-180-state-1.img
	# Disabled: test_game and test_resources compiled OS SDK C sources directly.
	# $(CC) -std=c99 -Wall -Wextra -Werror -Wno-int-to-pointer-cast -no-pie -Itests/host -I../libzvm/tests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Isrc -Ibuild/assets -I../build/assets -I../libzvm/include -I../libzvm/src -I../libzvm/tests tests/test_game.c src/game.c src/game_output.c src/panel.c src/panel_edit.c src/mapped_story.c src/mapped_story_run.c src/mapped_story_setup.c tests/host/views.c $(wildcard ../libzvm/src/*.c) -o build/host/test_game
	# build/host/test_game "$(STORY)"
	# $(CC) -std=c99 -Wall -Wextra -Werror -Itests/host -I../libzvm/tests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Isrc -Ibuild/assets -I../build/assets -I../tools/scene-hotspots tests/test_resources.c src/resources.c src/resources_handles.c ... -o build/host/test_resources
	# build/host/test_resources build/WestOfHouse/WOH.KPR ../build/assets/runtime/scenes/room-180-state-1.img ../build/assets/runtime/ui/WoHTitle.img
	rm -rf build/host/archive
	$(KOS_SDK_ROOT)/tools/kres unpack build/WestOfHouse/WOH.KPR build/host/archive >/dev/null
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host -I../libzvm/tests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Isrc -Ibuild/assets -I../build/assets -I../tools/scene-hotspots tests/test_scene_cache.c src/menu.c ../tools/scene-hotspots/consumer.c -o build/host/test_scene_cache
	build/host/test_scene_cache build/host/archive/scenes.tbl ../build/assets/runtime/hotspots
	WOH_SDK_ROOT=$(abspath $(KOS_SDK_ROOT)) $(PYTHON) -m unittest discover -s tests -p 'test_*.py' -v

clean:
	rm -rf build ../build/assets

# Disabled: test-mapped-story compiled OS SDK reader_full.c directly.
# .PHONY: test-mapped-story
# test-mapped-story:
# 	mkdir -p build/host
# 	$(CC) -std=c99 -Wall -Wextra -Werror -Wno-int-to-pointer-cast -no-pie -Itests/host -I../libzvm/tests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Isrc -I../libzvm/include tests/test_mapped_story.c src/mapped_story.c src/mapped_story_run.c src/mapped_story_setup.c tests/host/views.c -o build/host/test_mapped_story
# 	build/host/test_mapped_story
