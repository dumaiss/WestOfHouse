# Build against the exported KonaOS SDK; no OS checkout is modified.
.DEFAULT_GOAL := all
KOS_SDK_ROOT ?= ../../ZephyrOS/build-mk2/sys/kos-sdk-0.2.0-mk2
KOS_BOARD ?= mk2
# The target library is the Z80 assembly core (src/z80); the C core
# (src/*.c) is the host build and the differential oracle.  The host
# variables below configure the C core: ZVM_ASM is the experimental text
# helper, ZVM_CACHE_ASM the cache fast path.
ZVM_PROFILE ?= 0
ZVM_ASM ?= 0
ZVM_CACHE_ASM ?= 1
ZVM_STACK_PROBE ?= 0
ZVM_STACK ?= 512
ifeq ($(ZVM_STACK_PROBE),1)
ifneq ($(ZVM_STACK),512)
$(error ZVM_STACK_PROBE requires ZVM_STACK=512)
endif
endif
DYN_CACHE_PAGES ?= 4
STATIC_CACHE_PAGES ?= 4
ZVM_CONFIG := $(ZVM_PROFILE):$(ZVM_ASM):$(ZVM_CACHE_ASM):$(ZVM_STACK_PROBE):$(ZVM_STACK):$(DYN_CACHE_PAGES):$(STATIC_CACHE_PAGES)
ZVM_RELEASE_CONFIG := 0:0:1:0:512:4:4
ZVM_VARIANT := $(if $(filter 1,$(ZVM_ASM)),$(if $(filter 1,$(ZVM_PROFILE)),profile-asm,asm),$(if $(filter 1,$(ZVM_PROFILE)),profile,c))
ifeq ($(ZVM_CONFIG),$(ZVM_RELEASE_CONFIG))
ZVM_BUILD := build/optimized
else
ZVM_BUILD := build/variants/cache-$(DYN_CACHE_PAGES)-$(STATIC_CACHE_PAGES)/$(ZVM_VARIANT)-s$(ZVM_STACK)$(if $(filter 1,$(ZVM_CACHE_ASM)),-fast,)$(if $(filter 1,$(ZVM_STACK_PROBE)),-stack,)
endif
KOS_BUILD := $(ZVM_BUILD)/target
KOS_LIB := $(KOS_SDK_ROOT)/lib
EXE_LIB_DIR := $(ZVM_BUILD)/lib
# The hot core invokes callbacks held in the bound context.
KOS_POINTER_MEMBERS_zvm := zcore.rel
include $(KOS_SDK_ROOT)/mk/kos.mk
ZVM_FLAGS := $(if $(filter 1,$(ZVM_PROFILE)),-DZVM_PROFILE=1,) $(if $(filter 1,$(ZVM_ASM)),-DZVM_ASM=1,)
ZVM_FLAGS += -DDYN_CACHE_PAGES=$(DYN_CACHE_PAGES) -DSTATIC_CACHE_PAGES=$(STATIC_CACHE_PAGES)
ZVM_FLAGS += $(if $(filter 1,$(ZVM_STACK_PROBE)),-DZVM_STACK_PROBE=1,)
ZVM_FLAGS += $(if $(filter 1,$(ZVM_CACHE_ASM)),-DZVM_CACHE_ASM=1,)
EXE_CFLAGS += $(ZVM_FLAGS)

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
# The target library: the assembly core.  The C core's ZVMTEST target
# program (tests/zvmtest.c) is not built: its play and bench modes need the
# C core's 512-byte page contract.
ifeq ($(ZVM_PROFILE),1)
$(error the target core has no ZVM_PROFILE=1 variant; profile with the simulator)
endif
ZVM_CORE := zcore zcold zcoldb zstate
ZVM_OBJS := $(addprefix $(KOS_BUILD)/libzvm/,$(addsuffix .rel,$(ZVM_CORE)))
ZVM_LIB := $(ZVM_BUILD)/lib/libzvm.lib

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
	  'make clean          Remove all build output (including old runs)'

test: $(ZVM_LIB) test-cache
	mkdir -p $(ZVM_BUILD)/host
	$(CC) $(ZVM_FLAGS) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Iinclude -Isrc tests/test_zvm.c src/decode.c $(addprefix src/,$(addsuffix .c,$(ZVM_SOURCES))) -o $(ZVM_BUILD)/host/test_zvm
	$(ZVM_BUILD)/host/test_zvm
test-cache:
	mkdir -p $(ZVM_BUILD)/host
	$(CC) $(ZVM_FLAGS) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -I$(KOS_SDK_ROOT)/include -Iinclude -Itests tests/test_story_cache.c tests/story_cache.c tests/story_cache_setup.c tests/story_cache_l2.c $(KOS_READER_FULL_SOURCE) -o $(ZVM_BUILD)/host/test_story_cache
	$(ZVM_BUILD)/host/test_story_cache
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
	mkdir -p $(ZVM_BUILD)/host
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -Iinclude -Isrc -c tests/reference_execute.c -o $(ZVM_BUILD)/host/reference_execute.o
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -Iinclude -Isrc tests/test_compact_story.c tests/reference_opcodes.c $(ZVM_BUILD)/host/reference_execute.o $(wildcard src/*.c) -o $(ZVM_BUILD)/host/test_compact_story
	$(ZVM_BUILD)/host/test_compact_story $(ZORK_STORY)
	$(CC) -std=c99 -Wall -Wextra -Werror -Itests/host/include -I$(KOS_SDK_ROOT)/include/abi -Iinclude -Isrc tests/test_zvm.c $(wildcard src/*.c) -o $(ZVM_BUILD)/host/test_compact_fixture
	$(ZVM_BUILD)/host/test_compact_fixture
	$(KOS_PYTHON) tests/test_compact_fetch.py
