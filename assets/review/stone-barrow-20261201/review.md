# STONE-BARROW review

Status: approved by user instruction after artifact/source review. Packaging was not authorized.

## Selected scene

- Room 178, INITIAL; one image, because the room has no room-specific lighting state.
- The story describes a massive stone mound with a huge open east-facing stone door; the dark tomb interior cannot be seen.
- The image shows a broad stone barrow and open dark entrance, with the interior unreadable. It follows the forest palette and does not add visible tomb contents.
- YJK and YAE retain the mound and dark entrance silhouettes; YAE has lower color nuance.
- Exact generation prompt is preserved in `assets/source/stone-barrow-20261201/prompts/room-178-state-1.md`.

## Hotspots and checks

- `BARROW-DOOR`: central open entrance/stone slabs, `[82,59,93,76]`; examine and close suggestions. Source close handler says the door is too heavy.
- `BARROW`: mound, `[20,22,216,108]`; examine and through suggestions. Through barrow triggers the source endgame handler. Smaller door target wins the overlap.
- Return exit NE is not visually distinguishable and is marked unseen. WHT1 encoded and decoded; image hash, hotspot identity and geometry match JSON. Codec bounds and strings passed. Parser outcomes were not exercised.

## Files

- Original: `assets/source/stone-barrow-20261201/originals/room-178-state-1.png`
- RGB/YJK/YAE previews: `assets/review/stone-barrow-20261201/previews/`
- Hotspots and WHT1: `assets/source/stone-barrow-20261201/hotspots/`
- Review sheets: `assets/review/stone-barrow-20261201/contact-sheet-*.png`
