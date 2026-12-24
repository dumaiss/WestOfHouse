# The KonaOS dev kit this project builds with. This is the only version pin
# for the build; .devcontainer/Dockerfile names the same release's image.
# The dev container sets KOS_SDK_ROOT. Elsewhere, `python3 tools/sdk.py`
# downloads the published SDK into build/sdk/ and checks its SHA-256.
KOS_SDK_VERSION := 0.3.0
KOS_SDK_ABI := 4
KOS_SDK_SHA256 := 2241b0c4137166e4fc853d7b08fb71a730666398d7faf78a760ddcbc10ef4044
KOS_SDK_URL := https://github.com/dumaiss/KonaOS/releases/download/sdk-0.3.0/kos-sdk-0.3.0.tar.gz

KOS_SDK_ROOT ?= ../build/sdk/kos-sdk-$(KOS_SDK_VERSION)
KOS_SDK_FOUND := $(shell cat "$(KOS_SDK_ROOT)/VERSION" 2>/dev/null)
ifneq ($(KOS_SDK_FOUND),$(KOS_SDK_VERSION) abi $(KOS_SDK_ABI))
$(error West of House needs KonaOS SDK $(KOS_SDK_VERSION) ABI $(KOS_SDK_ABI), but $(KOS_SDK_ROOT) has "$(KOS_SDK_FOUND)". Open the project in its dev container, or run "python3 tools/sdk.py" from the repository root)
endif
ifeq ($(shell sed -n '/^S kos_seg_start Ref/p' "$(KOS_SDK_ROOT)/lib/crt0.rel"),)
$(error West of House requires the SDK crt0)
endif
