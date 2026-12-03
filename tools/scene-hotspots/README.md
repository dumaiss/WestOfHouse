# Hotspots

The editable source is each scene's `hotspots.json`. See the
[asset guide](../../assets/README.md) for selection, review and editing.

`codec.py` encodes WHT1, decodes independently and implements reference hit
selection. `consumer.c`/`consumer.h` provide the game's bounded C reader without
filesystem, graphics or VM dependencies. `test_hotspots.py` compares Python and C
against the selected game tables, malformed payloads and pixel hit tests.
`check_parser.py` submits the house-area menus through ordinary play using the
live host C VM; outputs are in `build/assets/parser`.

Rectangles use final RGB 256x159 coordinates, half-open edges, smallest area and
then authored order. Repeated windows may share a parser object while retaining
separate regions. Runtime keys are the story's room/state pair. Nothing assigns
state zero. Source object names, grounding and rationale remain offline.

```sh
python3 -m unittest discover -s tools/scene-hotspots -v
python3 tools/scene-hotspots/check_parser.py
```

## WHT1 binary format

All integers are little-endian. Bytes are serialized explicitly; C structure
padding is never on disk. A payload is at most 4,096 bytes; tables stay within the consumer bound. The extension `.wht` denotes one table, not a container.

| Offset | Type | Meaning |
| --- | --- | --- |
| 0 | 4 bytes | `WHT1` magic/version |
| 4 | u8 | Flags: bit 0 = unbound concept; all other bits zero |
| 5 | u8 | Hotspot count, 0–12 |
| 6 | u16 | Existing numeric room |
| 8 | u16 | Existing state; `65535` only when the unbound flag is set |
| 10 | u16 | Width, 256 |
| 12 | u16 | Height, 159 |
| 14 | u16 | Body length, excluding the 16-byte header |
| 16 | 32 bytes | SHA-256 of the exact annotated final RGB PNG |
| 48 | variable | Hotspot entries in authored order |

Each entry contains:

| Field | Encoding |
| --- | --- |
| Runtime hotspot ordinal | u8, sequential from 1, corresponding to JSON array order |
| x, y | u8 each |
| width | u16 (allows 256) |
| height | u8 |
| action count | u8, 1–3 |
| object label length | u8, 1–31 |
| object label | ASCII bytes, no terminator |
| each action | u8 label length (1–8), u8 command length (1–80), then label bytes and full command bytes |

All strings are printable ASCII; commands are lowercase words separated by
single spaces, with no terminators, control characters or embedded newlines.
The reader supplies NUL-terminated copies for the host UI. Object identifiers,
source references, confidence and visual rationale stay in JSON, since the
runtime needs only targets, rectangles, menu labels and ordinary commands.
