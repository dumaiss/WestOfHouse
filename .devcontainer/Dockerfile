# The published KonaOS dev kit (keep the tag equal to KOS_SDK_VERSION in
# sdk.mk), plus what this project's host tests and asset tools need.
FROM ghcr.io/dumaiss/konaos-sdk:0.3.0
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       gcc libc6-dev git python3-jsonschema python3-yaml \
    && rm -rf /var/lib/apt/lists/*
