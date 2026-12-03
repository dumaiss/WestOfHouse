# Build against the exported KonaOS SDK; no OS checkout is modified.
.DEFAULT_GOAL := all
KOS_SDK_ROOT ?= ../../ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2
KOS_BOARD ?= mk2
ifneq ($(KOS_BOARD),mk2)
$(error WestOfHouse requires KOS_BOARD=mk2)
endif
ifneq ($(shell cat "$(KOS_SDK_ROOT)/VERSION" 2>/dev/null),0.2.0 abi 1)
$(error WestOfHouse requires KonaOS SDK 0.2.0 ABI 1)
endif
ifeq ($(shell sed -n '/^S kos_seg_start Ref/p' "$(KOS_SDK_ROOT)/lib/crt0.rel"),)
$(error WestOfHouse requires the Mk2 SDK crt0)
endif
# Target assembly and host C fixtures have separate output directories.
KOS_BUILD := build/target
KOS_LIB := $(KOS_SDK_ROOT)/lib
EXE_LIB_DIR := build/lib
# The hot core invokes callbacks held in the bound context.
KOS_POINTER_MEMBERS_zvm := zcore.rel
include $(KOS_SDK_ROOT)/mk/kos.mk
# Fixed host cache geometry; the C oracle has no target build variants.
HOST_CFLAGS := -DDYN_CACHE_PAGES=4 -DSTATIC_CACHE_PAGES=4 -DZVM_CACHE_ASM=1

SDCC ?= sdcc
SDAR ?= sdar
SDASZ80 ?= sdasz80
CC ?= cc
# Host cache tests reuse the platform implementation; the exported SDK ships
# its target object only. Override this path with a KonaOS source checkout.
KOS_READER_FULL_SOURCE ?= ../../ZephyrOS/user/sdk/src/reader_full.c
# The story test-compact plays.
ZORK_STORY ?= ../vendor/infocom-zork1/COMPILED/zork1.z3
# The host C core's members (tests).
ZVM_SOURCES := zvm memory variables frames objects object_name compact text dictionary input services
# The production target library uses the assembly core.
ZVM_CORE := zcore zcold zcoldb zstate
ZVM_OBJS := $(addprefix $(KOS_BUILD)/libzvm/,$(addsuffix .rel,$(ZVM_CORE)))
ZVM_LIB := build/lib/libzvm.lib

$(KOS_BUILD)/libzvm/%.rel: src/z80/%.asm
	mkdir -p $(dir $@)
	$(SDASZ80) -o $@ $<
$(ZVM_LIB): $(ZVM_OBJS)
	mkdir -p $(dir $@)
	rm -f $@
	$(SDAR) -rcD $@ $(ZVM_OBJS)

# Makefile/SDK edits must not reuse objects built with previous settings.
$(ZVM_OBJS): Makefile $(KOS_RULES)
.PHONY: library all help test test-cache clean
all: library
library: $(ZVM_LIB)

help:
	@printf '%s\n' \
	  'make / make library  Build the target library (the assembly core)' \
	  'make test           Host C core fixtures and the story cache' \
	  'make test-compact   Compare streaming/reference C cores and check Z80 fetch' \
	  'make story          Build the generated state-reporting story' \
	  'make clean          Remove all library and host build output'

test: $(ZVM_LIB) test-cache
	mkdir -p build/host
	$(CC) $(HOST_CFLAGS) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Iinclude -Isrc tests/test_zvm.c src/decode.c $(addprefix src/,$(addsuffix .c,$(ZVM_SOURCES))) -o build/host/test_zvm
	build/host/test_zvm
test-cache:
	mkdir -p build/host
	$(CC) $(HOST_CFLAGS) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Iinclude -Itests tests/test_story_cache.c tests/story_cache.c tests/story_cache_setup.c tests/story_cache_l2.c $(KOS_READER_FULL_SOURCE) -o build/host/test_story_cache
	build/host/test_story_cache
clean:
	rm -rf build

# ZIL state reporting uses the existing ZILf/ZAPF binaries and SDK build rules.
.PHONY: story story-baseline test-state-reporting
story:
	$(KOS_PYTHON) ../tools/state-reporting/build_story.py
	mkdir -p build
	cp ../build/state-reporting/instrumented/ZORK1.Z3 build/ZORK1.Z3
	cp ../build/state-reporting/instrumented/ZORK1.WOH build/ZORK1.WOH
	cp ../build/state-reporting/instrumented/ZORK1.bindings.json build/ZORK1.bindings.json
	cd build && sha256sum ZORK1.Z3 ZORK1.WOH > STATE-SHA256SUMS
	@printf '%s\n' 'State-reporting delivery: build/ZORK1.Z3 + build/ZORK1.WOH'

story-baseline:
	$(KOS_PYTHON) ../tools/state-reporting/build_story.py --baseline

test-state-reporting:
	cd .. && $(KOS_PYTHON) -m unittest discover -s tools/state-reporting -v

# Compare the streaming engine with the reference at every bounded slice.
.PHONY: test-compact
test-compact:
	mkdir -p build/host
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -Iinclude -Isrc -c tests/reference_execute.c -o build/host/reference_execute.o
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -Iinclude -Isrc tests/test_compact_story.c tests/reference_opcodes.c build/host/reference_execute.o $(wildcard src/*.c) -o build/host/test_compact_story
	build/host/test_compact_story $(ZORK_STORY)
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -Iinclude -Isrc tests/test_zvm.c $(wildcard src/*.c) -o build/host/test_compact_fixture
	build/host/test_compact_fixture
	$(KOS_PYTHON) tests/test_compact_fetch.py
