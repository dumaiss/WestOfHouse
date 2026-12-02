# IN-STREAM review

Status: approved by user instruction after artifact/source review. Packaging was not authorized.

## Selected scene

- Room 48, INITIAL; one image, because the room has no room-specific lighting state.
- Story: gently flowing stream; upstream too narrow; downstream hidden by twisting walls; narrow beach to land on.
- Art depicts a low water-level channel, constricted upstream gap, hidden bend, and right-side beach.
- RGB, YJK, and YAE previews preserve the stream/beach composition. YAE reduces color variation, but major forms remain readable.
- Source paths and exact prompt are preserved with per-image metadata.

## Hotspots and checks

- Land: beach at `[205,92,49,49]`, command `land`.
- Water: foreground channel at `[0,78,256,81]`, command `drink water`; the smaller beach hotspot wins overlaps.
- Downstream exits are marked unseen; upstream/west exits are blocked and have no hotspot. No invented visible exit.
- WHT1 encoded and decoded; image hash and hotspot geometry match JSON. Bounds and action strings pass codec checks. Parser outcomes were not exercised.

## Files

- Original: `assets/source/in-stream-20261130/originals/room-48-state-1.png`
- Exact prompt: `assets/source/in-stream-20261130/prompts/room-48-state-1.md`
- RGB/YJK/YAE previews: `assets/review/in-stream-20261130/previews/`
- Hotspots: `assets/source/in-stream-20261130/hotspots/`
- Review sheets: `assets/review/in-stream-20261130/contact-sheet-*.png`
